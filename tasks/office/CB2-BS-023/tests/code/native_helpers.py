"""Offline native workbook check with persisted before/after continuation probes."""
from pathlib import Path
import argparse, json, shutil, subprocess, os, zipfile, math, datetime
import openpyxl
from native_recalc import recalculate
from ooxml import patch_cells
HERE=Path(__file__).resolve().parent

def same(a,b):
    if b is None or b=='':return a is None or a==''
    if isinstance(b,(datetime.datetime,datetime.date)):
        from oracle import date
        return date(a)==date(b)
    if isinstance(a,(datetime.datetime,datetime.date)) and isinstance(b,(int,float)):
        from openpyxl.utils.datetime import to_excel
        return abs(to_excel(a)-b)<1e-8
    if isinstance(b,(int,float)) and not isinstance(b,bool):return isinstance(a,(int,float))and not isinstance(a,bool)and math.isfinite(a)and abs(a-b)<=max(1e-7,abs(b)*1e-9)
    return str(a)==str(b)

def native(before,after,logs):
    if os.environ.get('CB_NATIVE_LOCAL'):
        # Local CLI conversion does not provide UNO calculateAll. Invalidate only
        # formula caches in a disposable staging copy, never the submission.
        from lxml import etree as ET
        with zipfile.ZipFile(before)as z:parts={n:z.read(n)for n in z.namelist()}
        ns='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
        for name,blob in list(parts.items()):
            if name.startswith('xl/worksheets/')and name.endswith('.xml'):
                root=ET.fromstring(blob)
                for cell in root.iter(ns+'c'):
                    if cell.find(ns+'f')is not None:
                        for v in list(cell):
                            if v.tag in [ns+'v',ns+'is']:cell.remove(v)
                        cell.attrib.pop('t',None)
                parts[name]=ET.tostring(root)
        # Match server UNO calculateAll even when a legacy source used manual mode.
        root=ET.fromstring(parts['xl/workbook.xml']);calc=root.find(ns+'calcPr')
        if calc is None:calc=ET.SubElement(root,ns+'calcPr')
        calc.set('calcMode','auto');calc.set('fullCalcOnLoad','1');calc.set('forceFullCalc','1');parts['xl/workbook.xml']=ET.tostring(root)
        staged=before.parent/'staged.xlsx'
        with zipfile.ZipFile(staged,'w',zipfile.ZIP_DEFLATED)as z:
            for name,blob in parts.items():z.writestr(name,blob)
        dest=after.parent/'converted';dest.mkdir(parents=True,exist_ok=True)
        proc=subprocess.run([os.environ['CB_LO_BINARY'],'-env:UserInstallation='+str((dest/'profile').resolve().as_uri()),'--headless','--convert-to','xlsx','--outdir',str(dest),str(staged)],capture_output=True,text=True,timeout=120)
        logs.mkdir(parents=True,exist_ok=True);(logs/'stdout.txt').write_text(proc.stdout);(logs/'stderr.txt').write_text(proc.stderr)
        if proc.returncode or not(dest/staged.name).is_file():raise RuntimeError('Native conversion unavailable')
        shutil.copy2(dest/staged.name,after)
    else:recalculate(before,after,logs,timeout=120)

def inspect(w,spec):
    errors=[];sheet=w['Report'];headers=spec['headers'];n=spec['rows']
    if [sheet.cell(6,c).value for c in range(1,len(headers)+1)]!=headers:errors.append('report_headers')
    for name,last,cols in [('Report',6+n,len(headers)),(spec.get('source_sheet','Sheet1'),spec['source_rows'],spec['source_cols'])]+[(e['name'],e['rows'],e['cols'])for e in spec.get('extra_source_sheets',[])]:
        s=w[name]
        if (s.sheet_state!='visible'and name not in spec.get('allowed_hidden_source_sheets',[]))or s.protection.sheet:errors.append('not_visible_editable:'+name)
        if any(d.hidden or d.height==0 for r,d in s.row_dimensions.items()if r<=last):errors.append('hidden_rows:'+name)
        if any((d.hidden or d.width==0)and(d.min or openpyxl.utils.cell.column_index_from_string(k))<=max(cols,10) for k,d in s.column_dimensions.items()):errors.append('hidden_columns:'+name)
    if spec.get('oracle_module'):
        from importlib import import_module
        expected,metrics=import_module(spec['oracle_module']).calculate(w,spec)
    else:expected,metrics=calculate(w,spec)
    found={}
    for row in sheet.iter_rows(min_row=7,max_row=6+n,max_col=len(headers),values_only=True):
        key=str(row[0]);
        if key in found:errors.append('duplicate_result_key')
        found[key]=row
    if set(found)!=set(str(r[0])for r in expected):errors.append('result_key_set')
    for r in expected:
        actual=found.get(str(r[0]));
        if actual is None or not all(same(a,b)for a,b in zip(actual,r)):errors.append('result:'+str(r[0]))
    for addr,value in metrics.items():
        if not same(sheet[addr].value,value):errors.append('metric:'+addr)
    return errors

def grade(output,logs):
    spec=json.loads((HERE/'spec.json').read_text());p=Path(output)/'report.xlsx';logs=Path(logs);logs.mkdir(parents=True,exist_ok=True)
    if not p.exists():return {'status':'scored','machine_passed':False,'final_reward':0,'errors':['missing report.xlsx'],'states':[]}
    try:
        with zipfile.ZipFile(p)as z:
            if sum(i.file_size for i in z.infolist())>80_000_000:raise ValueError('oversized package')
            if any('vbaproject' in n.lower()or'externallinks/'in n.lower()for n in z.namelist()):raise ValueError('unsupported active content')
        w=openpyxl.load_workbook(p)
        if not all(s in w for s in [spec.get('source_sheet','Sheet1'),'Report']):raise ValueError('required sheets absent')
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile)as exc:return {'status':'scored','machine_passed':False,'final_reward':0,'errors':[str(exc)],'states':[]}
    states=[];errors=[]
    for state in [{'name':'initial','patches':{}}]+spec['probes']:
        d=logs/'native-states'/state['name'];d.mkdir(parents=True,exist_ok=True);before=d/'before.xlsx';after=d/'after.xlsx'
        patch_cells(p,before,state['patches']);native(before,after,d/'execution')
        try:
            val=openpyxl.load_workbook(after,data_only=True);bad=[]
            if state['name']=='initial':
                source=openpyxl.load_workbook(HERE/'source.xlsx',data_only=True)[spec.get('source_sheet','Sheet1')]
                for row in source.iter_rows(max_row=spec['source_rows'],max_col=spec['source_cols']):
                    for c in row:
                        if c.coordinate not in spec.get('allowed_source_edits',{}).get(spec.get('source_sheet','Sheet1'),[]) and not same(val[spec.get('source_sheet','Sheet1')][c.coordinate].value,c.value):bad.append('source_changed:'+c.coordinate)
                original_book=openpyxl.load_workbook(HERE/'source.xlsx',data_only=True)
                for extra in spec.get('extra_source_sheets',[]):
                    for row in original_book[extra['name']].iter_rows(max_row=extra['rows'],max_col=extra['cols']):
                        for c in row:
                            if c.coordinate not in spec.get('allowed_source_edits',{}).get(extra['name'],[]) and not same(val[extra['name']][c.coordinate].value,c.value):bad.append('source_changed:'+extra['name']+'!'+c.coordinate)
                if spec.get('preserve_original_formulas'):
                    original_formulas=openpyxl.load_workbook(HERE/'source.xlsx',data_only=False)
                    submitted_formulas=openpyxl.load_workbook(p,data_only=False)
                    for original_sheet in original_formulas:
                        for row in original_sheet:
                            for c in row:
                                if c.data_type=='f' and submitted_formulas[original_sheet.title][c.coordinate].data_type!='f':bad.append('original_formula_removed:'+original_sheet.title+'!'+c.coordinate)
                for addr,value in spec.get('controls',{}).items():
                    if not same(val['Report'][addr].value,value):bad.append('initial_control:'+addr)
            if spec.get('oracle_module')=='council_oracle':
                from council_oracle import dashboard
                for addr,expected in dashboard(val).items():
                    if not same(val['Table_6'][addr].value,expected):bad.append('dashboard:'+addr)
                for addr in ['B14','B15','B16']:
                    label=str(val['Table_6'][addr].value)
                    if '2023-24' not in label or '2024-25' in label:bad.append('historical_label:'+addr)
            bad+=inspect(val,spec)
        except (ValueError,TypeError,KeyError,ArithmeticError)as exc:bad=['submission:'+str(exc)]
        states.append({'name':state['name'],'passed':not bad,'errors':bad[:20]});errors+=bad
        if bad:break
    return {'status':'scored','machine_passed':not errors,'final_reward':int(not errors),'errors':errors[:30],'states':states,'scope':'Source preservation and native calculated register/metrics under declared continuation probes; no semantic, aesthetic or difficulty claim.'}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);ap.add_argument('--logs',required=True);a=ap.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
    try:result=grade(a.output,logs)
    except (RuntimeError,OSError,subprocess.TimeoutExpired)as exc:
        result={'status':'infrastructure_error','final_reward':None,'error':str(exc)};(logs/'machine_result.json').write_text(json.dumps(result,indent=2));raise SystemExit(2)
    (logs/'machine_result.json').write_text(json.dumps(result,indent=2));(logs/'reward.txt').write_text(str(result['final_reward']));print(json.dumps(result))
