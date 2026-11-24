"""Additional public arithmetic/dependency checks, retaining original010 results."""
from pathlib import Path
import json,math,subprocess,tempfile,re
from openpyxl import load_workbook

V=Path('/logs/verifier');V.mkdir(parents=True,exist_ok=True)
base=json.loads((V/'evaluation.json').read_text())
spec=json.loads(Path('/tests/comparison_spec.json').read_text());checks=base['checks']
months='jan feb mar apr may jun jul aug sep oct nov dec'.split()
headers='month cellular_n cellular_yes cellular_rate telephone_n telephone_yes telephone_rate weight manual_excluded eligible normalized_weight review_note'.split()
summary_headers='channel all_n all_yes all_pooled support_n support_yes support_pooled standardized standardized_minus_all_pooled'.split()
def ck(name,value):checks.append({'name':'comparison:'+name,'passed':bool(value)})
def eq(a,b):
    if b is None:return a in (None,'')
    return isinstance(a,(int,float)) and not isinstance(a,bool) and math.isfinite(a) and abs(a-b)<1e-7
def bymonth(book):
    rows=[list(r[:12]) for r in book['ComparisonInputs'].iter_rows(min_row=2,values_only=True) if r[0] is not None]
    ck('unique_months',len(rows)==12 and len({r[0] for r in rows})==12 and {r[0] for r in rows}==set(months))
    return {r[0]:r for r in rows}
def verify(book,counts,weights,excluded,minimum,prefix):
    data=bymonth(book);eligible=[m for m in months if counts[m,'cellular'][0]>=minimum and counts[m,'telephone'][0]>=minimum and weights[m]>0 and m not in excluded]
    denom=sum(weights[m] for m in eligible)
    for m in months:
        r=data[m]
        for c,ncol,ycol,ratecol in [('cellular',1,2,3),('telephone',4,5,6)]:
            n,y=counts[m,c]
            for col,value in [(ncol,n),(ycol,y),(ratecol,y/n if n else None)]:ck(prefix+f':{m}:{col}',eq(r[col],value))
        ck(prefix+':eligible:'+m,eq(r[9],int(m in eligible)))
        ck(prefix+':normalized:'+m,eq(r[10],weights[m]/denom if m in eligible else 0 if denom else None))
    expected={}
    for row,c in [(7,'cellular'),(8,'telephone')]:
        alln=sum(counts[m,c][0] for m in months);ally=sum(counts[m,c][1] for m in months)
        sn=sum(counts[m,c][0] for m in eligible);sy=sum(counts[m,c][1] for m in eligible)
        pooled=ally/alln if alln else None;support=sy/sn if sn else None
        std=sum(weights[m]/denom*counts[m,c][1]/counts[m,c][0] for m in eligible) if denom else None
        expected[c]=[alln,ally,pooled,sn,sy,support,std,std-pooled if std is not None and pooled is not None else None]
        ck(prefix+':channel:'+c,book['Comparison'].cell(row,1).value==c)
        for col,value in enumerate(expected[c],2):ck(prefix+f':result:{c}:{col}',eq(book['Comparison'].cell(row,col).value,value))
    for col in [4,7,8,9]:
        a,b=expected['cellular'][col-2],expected['telephone'][col-2]
        ck(prefix+':difference:'+str(col),eq(book['Comparison'].cell(10,col).value,a-b if a is not None and b is not None else None))

try:
    path=Path('/workspace/output/channels.xlsx');w=load_workbook(path);v=load_workbook(path,data_only=True)
    ck('sheets',{'ComparisonPolicy','ComparisonInputs','Comparison'}<=set(w.sheetnames))
    ck('input_headers',[v['ComparisonInputs'].cell(1,i).value for i in range(1,13)]==headers)
    ck('result_headers',[v['Comparison'].cell(6,i).value for i in range(1,10)]==summary_headers)
    ck('policy_headers',[v['ComparisonPolicy'].cell(1,i).value for i in range(1,4)]==['key','value','note'])
    ck('policy_row_keys',v['ComparisonPolicy']['A2'].value=='minimum_n' and v['ComparisonPolicy']['A3'].value=='profile_id')
    policy=spec['policy'];ck('policy_minimum',v['ComparisonPolicy']['B2'].value==policy['minimum_n']);ck('policy_profile',v['ComparisonPolicy']['B3'].value==policy['profile_id'])
    data=bymonth(v);counts={}
    old=json.loads(Path('/tests/spec.json').read_text())
    for m in months:
        for c in ['cellular','telephone']:
            rows=[r for r in old['rows'] if r[1]==c and r[2]==m];counts[m,c]=(len(rows),sum(r[3]=='yes' for r in rows))
        ck('current_weight:'+m,eq(data[m][7],policy['weights'][m]));ck('current_exclusion:'+m,eq(data[m][8],int(m in policy['excluded'])))
    for key,value in spec.get('human_notes',{}).items():
        if key=='may':ck('human_month_note',data['may'][11]==value)
        else:ck('human_page_note',v['Comparison'][key].value==value)
    verify(v,counts,policy['weights'],set(policy['excluded']),policy['minimum_n'],'baseline')
    for r in w['ComparisonInputs'].iter_rows(min_row=2):
        if r[0].value in months:ck('derived_input_formulas:'+r[0].value,all(r[i].data_type=='f' for i in [1,2,3,4,5,6,9,10]))
    ck('summary_formulas',all(w['Comparison'].cell(r,c).data_type=='f' for r in [7,8] for c in range(2,10)))
    ck('difference_formulas',all(w['Comparison'].cell(10,c).data_type=='f' for c in [4,7,8,9]))
    charts=w['Comparison']._charts;ck('editable_chart',len(charts)==1)
    if len(charts)==1:
        chart=charts[0];ck('rate_axis',chart.y_axis.scaling.min==0 and chart.y_axis.scaling.max==1);ck('legend',chart.legend is not None)
        refs=[s.val.numRef.f if s.val and s.val.numRef else '' for s in chart.series]
        # The public contract specifies metrics, not their series order.
        matches=[re.fullmatch(r"(?:'Comparison'|Comparison)!\$?([DGH])\$?7:\$?\1\$?8",r) for r in refs]
        columns=[m.group(1) if m else None for m in matches]
        ck('three_metric_ranges',len(columns)==3 and set(columns)=={'D','G','H'})
        # Known required header references must stay paired with their values.
        # Free prose/helper labels still need independent semantic visual review;
        # they are not constrained to an undisclosed literal answer vocabulary.
        known={'all_pooled':'D','support_pooled':'G','standardized':'H'}
        consistent=True
        for series,col in zip(chart.series,columns):
            tx=series.tx
            if tx and tx.strRef:
                m=re.fullmatch(r"(?:'Comparison'|Comparison)!\$?([DGH])\$?6",tx.strRef.f or '')
                if m:consistent=consistent and m.group(1)==col
            elif tx and tx.v in known:
                consistent=consistent and known[tx.v]==col
        ck('known_metric_label_value_pairing',consistent)
        for s in chart.series:
            ref=s.cat.numRef.f if s.cat and s.cat.numRef else s.cat.strRef.f if s.cat and s.cat.strRef else ''
            ck('channel_categories','Comparison' in ref and bool(re.search(r'\$?A\$?7:\$?A\$?8$',ref)))
    # Change upstream Summary observations and live weighting decisions, then
    # independently compute expected pooled/common/standardized quantities.
    for mode in ['changed','empty-support']:
        probe=load_workbook(path);changed={};weights={m:i+1 for i,m in enumerate(months)};excluded={'feb','nov'};minimum=10 if mode=='changed' else 1000000
        for row in probe['Summary'].iter_rows(min_row=2):
            m,c=row[0].value,row[1].value
            if (m,c) not in counts:continue
            n,y=counts[m,c];n+=37+months.index(m);y+=7;row[2].value=n;row[3].value=y;changed[m,c]=(n,y)
        for row in probe['ComparisonInputs'].iter_rows(min_row=2):
            m=row[0].value
            if m in months:row[7].value=weights[m];row[8].value=int(m in excluded)
        probe['ComparisonPolicy']['B2']=minimum
        with tempfile.TemporaryDirectory(prefix='010-standardize-') as tmp:
            tmp=Path(tmp);probe.save(tmp/'probe.xlsx')
            r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'probe.xlsx'),'--output',str(tmp/'recalc.xlsx')],capture_output=True,text=True,timeout=180)
            ck(mode+':native_recalc',r.returncode==0 and (tmp/'recalc.xlsx').exists())
            if (tmp/'recalc.xlsx').exists():verify(load_workbook(tmp/'recalc.xlsx',data_only=True),changed,weights,excluded,minimum,mode)
    # Independent visual reviewer receives a render from the submitted native
    # workbook. No exact wording or pixel template is used as an answer key.
    with tempfile.TemporaryDirectory(prefix='010-comparison-render-') as tmp:
        tmp=Path(tmp);book=load_workbook(path)
        for s in book:
            s.sheet_state='visible' if s.title=='Comparison' else 'hidden'
            if s.title!='Comparison':s.print_area=''
        book.active=book.sheetnames.index('Comparison');book.save(tmp/'native-comparison.xlsx')
        r=subprocess.run(['libreoffice','-env:UserInstallation=file://'+str(tmp/'profile'),'--headless','--convert-to','pdf','--outdir',str(V),str(tmp/'native-comparison.xlsx')],capture_output=True,text=True,timeout=120)
        ck('native_render',r.returncode==0 and (V/'native-comparison.pdf').exists())
        if (V/'native-comparison.pdf').exists():
            info=subprocess.run(['pdfinfo',str(V/'native-comparison.pdf')],capture_output=True,text=True,timeout=15)
            ck('one_comparison_page',bool(re.search(r'^Pages:\s+1\s*$',info.stdout,re.M)))
            subprocess.run(['pdftoppm','-scale-to','1800','-png','-singlefile',str(V/'native-comparison.pdf'),str(V/'native-comparison')],capture_output=True,check=True,timeout=30)
    from channel010_png import validate_png
    ck('comparison_png_decodes',validate_png('/workspace/output/comparison.png')['raster_decoded'])
    with tempfile.TemporaryDirectory(prefix='010-pdf-check-') as tmp:
        r=subprocess.run(['pdftoppm','-scale-to','800','-png','-singlefile','/workspace/output/comparison.pdf',str(Path(tmp)/'page')],capture_output=True,timeout=30)
        ck('comparison_pdf_decodes',r.returncode==0 and (Path(tmp)/'page.png').exists())
except Exception as e:checks.append({'name':'comparison:evaluation_completed','passed':False,'detail':type(e).__name__+': '+str(e)})
base.update(stage=spec['stage'],reward=int(all(x['passed'] for x in checks)),checks=checks)
base['comparison_visual_review']='Fresh native comparison render provided; semantics/layout/export correspondence require independent review.'
(V/'evaluation.json').write_text(json.dumps(base,ensure_ascii=False,indent=2)+'\n');(V/'reward.txt').write_text(str(base['reward']))
print(json.dumps({'stage':spec['stage'],'reward':base['reward'],'checks':len(checks),'failed':[x for x in checks if not x['passed']]}))
