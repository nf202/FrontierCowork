from pathlib import Path
import argparse,io,json,math,re,zipfile,posixpath,subprocess,tempfile,hashlib,traceback
from lxml import etree as E
import openpyxl
from openpyxl.utils.cell import range_boundaries
from oracle import expected,SCOPES,FIELDS,SUMMARY,OUTCOMES,REVIEW
from native_recalc import recalculate
R=Path(__file__).parent;NS={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main','c':'http://schemas.openxmlformats.org/drawingml/2006/chart','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def label(v):return ' '.join(str(v if v is not None else'').split()).casefold()
def number(a,b,tol=0):return type(a)in(int,float)and math.isfinite(a)and abs(a-float(b))<=tol
def unreported(v):return label(v)in['not reported','not available','unreported','n/a','-']
def parse(v):return float(str(v).replace(',','').strip())
def resolve(part,target):return posixpath.normpath(posixpath.join(posixpath.dirname(part),target))if not target.startswith('/')else target.lstrip('/')
def rels(z,part):
 p=posixpath.join(posixpath.dirname(part),'_rels',posixpath.basename(part)+'.rels')
 return {n.get('Id'):n for n in E.fromstring(z.read(p))}if p in z.namelist()else{}
def rows(w,sn,heads):
 data=list(w[sn].values);hs=[label(x)for x in data[0]];want=list(map(label,heads))
 if any(hs.count(h)!=1 for h in want):raise ValueError(sn+' unique meaningful public headers')
 pos=[hs.index(h)for h in want];out={}
 for raw in data[1:]:
  r=[raw[i]for i in pos]
  if r[0]is None:continue
  key=label(r[0])
  if key in out:raise ValueError(sn+' duplicate key')
  out[key]=r[1:]
 return out
def workbook(path,logs,rec):
 b=openpyxl.load_workbook(path);required=['Controls','Summary','Outcomes','Reviews','Data']
 if not set(required)<=set(b.sheetnames):rec('workbook_structure','baseline',['missing required sheet']);return
 if label(b['Controls']['B2'].value)!='all':rec('workbook_structure','baseline',['baseline scope must All'])
 else:rec('workbook_structure','baseline',[])
 for sc,scope in [('baseline','All'),('departments','Departments'),('other_bodies','Other')]:
  t=expected(R,scope);d=logs/sc;d.mkdir(exist_ok=True);w=openpyxl.load_workbook(path)
  if sc!='baseline':w['Controls']['B2']=scope
  w.save(d/'before.xlsx');recalculate(d/'before.xlsx',d/'after.xlsx',d/'native');v=openpyxl.load_workbook(d/'after.xlsx',data_only=True);errors=[]
  data=list(v['Data'].values);heads=['Year','Government body','Group']+[x[0]for x in FIELDS];hs=[label(x)for x in data[0]]
  if any(hs.count(label(h))!=1 for h in heads):errors.append('Data headers')
  else:
   pos=[hs.index(label(h))for h in heads];actual={}
   for raw in data[1:]:
    r=[raw[i]for i in pos]
    if r[0]is None and r[1]is None:continue
    key=(r[0],label(r[1]))
    if key in actual:errors.append('duplicate source row '+str(key))
    actual[key]=r
   want={(r[0],label(r[1])):r for r in t['raw_rows']}
   if set(actual)!=set(want):errors.append('complete82 annual source keys')
   for key,row in want.items():
    a=actual.get(key,[])
    for j,bv in enumerate(row):
     if j>=len(a):continue
     ok=number(a[j],bv)if type(bv)is int else (a[j] is None or unreported(a[j]))if bv=='-'else label(a[j])==label(bv)
     if not ok:errors.append('Data '+str(key)+' '+heads[j])
  rec('source_import',sc,errors)
  for cid,sn,heads,truth in [('summary','Summary',['Metric','Count'],t['summary']),('outcome_bases','Outcomes',['Outcome','Resolvable count','Resolvable share','Adjusted count','Adjusted share'],t['outcomes']),('review_cohorts','Reviews',['Outcome','IR 2024 count','IR 2024 share','ICO 2023 count','ICO 2023 share'],t['reviews'])]:
   err=[]
   try:
    a=rows(v,sn,heads);want={label(r[0]):r[1:]for r in truth}
    if set(a)!=set(want):err.append(sn+' complete unique metrics/categories')
    for k,r in want.items():
     ar=a.get(k,[])
     for j,bv in enumerate(r):
      ok=j<len(ar)and(unreported(ar[j])if isinstance(bv,str)else number(ar[j],bv,1e-6 if type(bv)is float else 0))
      if not ok:err.append(sn+' '+k+' column'+str(j+2))
   except(ValueError,KeyError,IndexError)as e:err.append(str(e))
   rec(cid,sc,err)
  if sc!='baseline':rec('native_continuation',sc,[]if not any(not c['passed']for c in rec.checks if c['scenario_id']==sc)else['one or more scope-dependent outputs failed'])
def embedded(z,part,ch,se):
 ex=ch.find('c:externalData',NS)
 if ex is None:raise ValueError('portable chart workbook required')
 r=rels(z,part).get(ex.get('{'+NS['r']+'}id'))
 if r is None or r.get('TargetMode')=='External':raise ValueError('embedded chart workbook required')
 b=z.read(resolve(part,r.get('Target')))
 with zipfile.ZipFile(io.BytesIO(b))as ez:
  if any('externallinks/'in p.lower()or'vbaproject'in p.lower()for p in ez.namelist()):raise ValueError('nonportable embedded workbook')
 w=openpyxl.load_workbook(io.BytesIO(b),data_only=True)
 def cells(ref):
  if not ref or'!'not in ref:raise ValueError('chart workbook reference missing')
  s,rg=ref.rsplit('!',1);s=s.strip();s=s[1:-1].replace("''","'")if s.startswith("'")and s.endswith("'")else s
  a,b,c,d=range_boundaries(rg)
  return [w[s].cell(r,k).value for r in range(b,d+1)for k in range(a,c+1)]
 return cells(se.findtext('c:val/c:numRef/c:f',namespaces=NS)),cells(se.findtext('c:cat/c:strRef/c:f',namespaces=NS)or se.findtext('c:cat/c:numRef/c:f',namespaces=NS))
def active_percent(fmt):return '%'in re.sub(r'"[^"]*"|\\.', '',fmt)
def cache(se,kind):
 root=se.find('c:'+kind,NS);refs=root.findall('.//c:pt',NS)if root is not None else[]
 vals={int(p.get('idx')):p.findtext('c:v',namespaces=NS)for p in refs}
 if len(vals)!=len(refs)or set(vals)!=set(range(len(vals))):raise ValueError('complete unique chart cache point indices')
 return [vals[i]for i in range(len(vals))]
def slides(path,logs,rec):
 truth=expected(R);expected_series={'resolvable 2024':('outcomes',2),'excluding procedural refusals 2024':('outcomes',4),'ir 2024':('reviews',2),'ico 2023':('reviews',4)}
 aliases={'all resolvable 2024':'resolvable 2024','resolvable excluding procedural refusals 2024':'excluding procedural refusals 2024','internal reviews 2024':'ir 2024','ico complaints 2023':'ico 2023'}
 errs={k:[]for k in['slide_structure','chart_data','chart_units','chart_labels','briefing_reconciliation']};seen=[];foundtables=[]
 with zipfile.ZipFile(path)as z:
  p=E.fromstring(z.read('ppt/presentation.xml'));pr=rels(z,'ppt/presentation.xml');ids=p.findall('p:sldIdLst/p:sldId',NS);sz=p.find('p:sldSz',NS);cw,chh=int(sz.get('cx')),int(sz.get('cy'))
  if len(ids)!=3:errs['slide_structure'].append('three slides required')
  for index,ident in enumerate(ids,1):
   part=resolve('ppt/presentation.xml',pr[ident.get('{'+NS['r']+'}id')].get('Target'));s=E.fromstring(z.read(part));sr=rels(z,part)
   text=' '.join(s.xpath('.//a:t/text()',namespaces=NS))
   if any(label(t)=='chart title'for t in s.xpath('.//a:t/text()',namespaces=NS)):errs['slide_structure'].append('unresolved Chart Title placeholder')
   for frame in s.findall('.//p:graphicFrame',NS):
    ref=frame.find('.//c:chart',NS);table=frame.find('.//a:tbl',NS)
    if ref is None and table is None:continue
    tr=frame.find('p:xfrm',NS);off=tr.find('a:off',NS)if tr is not None else None;ext=tr.find('a:ext',NS)if tr is not None else None
    if off is None or ext is None:errs['slide_structure'].append('native object geometry missing')
    else:
     x,y,ww,hh=[int(t.get(k))for t,k in[(off,'x'),(off,'y'),(ext,'cx'),(ext,'cy')]]
     if min(x,y)<0 or x+ww>cw+100 or y+hh>chh+100 or ww<cw*.3 or hh<chh*.3:errs['slide_structure'].append('required object outside canvas or below disclosed minimum size')
    if table is not None:foundtables.append([[' '.join(c.xpath('.//a:t/text()',namespaces=NS))for c in row.findall('a:tc',NS)]for row in table.findall('a:tr',NS)])
    if ref is None:continue
    cp=resolve(part,sr[ref.get('{'+NS['r']+'}id')].get('Target'));chart=E.fromstring(z.read(cp));bars=chart.findall('.//c:barChart',NS)
    for title in chart.findall('c:chart/c:title',NS):
     words=''.join(title.xpath('.//a:t/text()',namespaces=NS))or''.join(title.xpath('.//c:strCache/c:pt/c:v/text()',namespaces=NS))
     if label(words)=='chart title':errs['slide_structure'].append('unresolved native chart title placeholder')
    if len(bars)!=1:errs['chart_data'].append('native clustered bar/column chart required');continue
    bar=bars[0];group=bar.find('c:grouping',NS)
    if group is None or group.get('val')!='clustered':errs['chart_data'].append('clustered comparison required')
    legend=chart.find('.//c:legend',NS)
    if legend is None:errs['chart_labels'].append('native legend required')
    else:
     indices={se.find('c:idx',NS).get('val')for se in bar.findall('c:ser',NS)if se.find('c:idx',NS)is not None}
     for entry in legend.findall('c:legendEntry',NS):
      idx=entry.find('c:idx',NS);deleted=entry.find('c:delete',NS)
      if idx is not None and idx.get('val')in indices and deleted is not None and deleted.get('val')in['1','true']:errs['chart_labels'].append('required series legend entry is deleted')
    axes=chart.findall('.//c:valAx',NS)
    try:
     axis=axes[0];lo=float(axis.find('c:scaling/c:min',NS).get('val'));hi=float(axis.find('c:scaling/c:max',NS).get('val'));scale=1 if hi==1 else 100 if hi==100 else None
     if lo!=0 or scale is None:raise ValueError()
     fmt=axis.find('c:numFmt',NS);fmt=fmt.get('formatCode','')if fmt is not None else'';title=' '.join(axis.xpath('.//c:title//a:t/text()',namespaces=NS))
     if scale==1 and not active_percent(fmt):errs['chart_units'].append('fraction axis needs percentage number format')
     if scale==100 and(active_percent(fmt)or not('%'in fmt or'percent'in label(title))):errs['chart_units'].append('0..100 axis must declare literal percent units without multiplying by100')
    except(AttributeError,IndexError,ValueError):errs['chart_units'].append('explicit percent axis0..1 or0..100');scale=1
    groupseen=[]
    for se in bar.findall('c:ser',NS):
     name=label(se.findtext('c:tx/c:v',namespaces=NS)or se.findtext('c:tx/c:strRef/c:strCache/c:pt/c:v',namespaces=NS));name=aliases.get(name,name);seen.append(name)
     if name not in expected_series:errs['chart_data'].append('series cohort/base meaning '+name);continue
     kind,col=expected_series[name];groupseen.append(kind);want={label(r[0]):r[col]for r in truth[kind]}
     try:
      cats=cache(se,'cat');vals=list(map(float,cache(se,'val')));keys=list(map(label,cats));ev,ec=embedded(z,cp,chart,se)
      if len(keys)!=len(set(keys))or set(keys)!=set(want)or len(vals)!=len(keys):raise ValueError('complete unique categories')
      if list(map(label,ec))!=keys or len(ev)!=len(vals):raise ValueError('embedded category/value coverage')
      for i,k in enumerate(keys):
       if not number(vals[i]/scale,want[k],1e-6):errs['chart_data'].append(name+'/'+k+' cached rate')
       if not number(ev[i],vals[i],1e-8):errs['chart_data'].append(name+'/'+k+' embedded rate differs')
      dl=se.find('c:dLbls',NS)
      if dl is None:dl=bar.find('c:dLbls',NS)
      for i,k in enumerate(keys):
       point=next((x for x in dl.findall('c:dLbl',NS)if x.find('c:idx',NS)is not None and x.find('c:idx',NS).get('val')==str(i)),None)if dl is not None else None
       def node(tag):
        n=point.find('c:'+tag,NS)if point is not None else None
        return n if n is not None else dl.find('c:'+tag,NS)if dl is not None else None
       delete=node('delete');show=node('showVal');literal=''.join(point.xpath('.//c:tx//a:t/text()',namespaces=NS))if point is not None else''
       if delete is not None and delete.get('val')in['1','true']:errs['chart_labels'].append(name+'/'+k+' deleted data label');continue
       if literal:
        try:ok='%'in literal and abs(float(literal.replace('%','').strip())/100-want[k])<=.00051
        except ValueError:ok=False
        if not ok:errs['chart_labels'].append(name+'/'+k+' stale literal percentage label')
       else:
        fmt=node('numFmt');fmt=fmt.get('formatCode','')if fmt is not None else''
        if show is None or show.get('val')not in['1','true']or(scale==1 and not active_percent(fmt))or(scale==100 and(active_percent(fmt)or'%'not in fmt)):errs['chart_labels'].append(name+'/'+k+' visible percentage labels required')
     except(KeyError,ValueError,TypeError,AttributeError,zipfile.BadZipFile)as e:errs['chart_data'].append(name+' '+str(e))
    if len(groupseen)!=2 or len(set(groupseen))!=1:errs['chart_data'].append('pair only comparable outcome categories in each chart')
  if sorted(seen)!=sorted(expected_series):errs['chart_data'].append('exactly four unique public series across two charts')
  candidates=[t for t in foundtables if t and list(map(label,t[0]))==['metric','count']]
  if len(candidates)!=1:errs['briefing_reconciliation'].append('one native Metric|Count table')
  else:
   tab=candidates[0];a={label(r[0]):r[1]for r in tab[1:]if len(r)==2};want={label(k):v for k,v in truth['summary']}
   if len(tab)-1!=len(a)or set(a)!=set(want):errs['briefing_reconciliation'].append('complete unique13 baseline metrics')
   for k,v in want.items():
    try:ok=unreported(a.get(k))if isinstance(v,str)else number(parse(a.get(k)),v)
    except(ValueError,TypeError):ok=False
    if not ok:errs['briefing_reconciliation'].append(k+' count/cohort')
 for cid,e in errs.items():rec(cid,'baseline',e)
 # Rendering is evidence, not an unannounced aesthetic score. No submitted script runs.
 d=logs/'ppt-render';d.mkdir(exist_ok=True);sha=hashlib.sha256(path.read_bytes()).hexdigest()
 with tempfile.TemporaryDirectory(prefix='cb-foi-ppt-')as td:
  tmp=Path(td);f=tmp/path.name;f.write_bytes(path.read_bytes());cmd=['soffice','-env:UserInstallation='+(tmp/'profile').as_uri(),'--headless','--convert-to','pdf:impress_pdf_Export','--outdir',str(d),str(f)];run=subprocess.run(cmd,capture_output=True,text=True,timeout=120);(d/'execution.log').write_text(run.stdout+run.stderr)
  if run.returncode or not(d/(path.stem+'.pdf')).exists():raise RuntimeError('native PPT rendering failed')
 assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
def grade(output,logs):
 output,logs=Path(output),Path(logs);logs.mkdir(parents=True,exist_ok=True);checks=[]
 def rec(cid,sc,e):checks.append({'criterion_id':cid,'scenario_id':sc,'passed':not e,'detail':e[:50]})
 rec.checks=checks
 for scope in SCOPES:expected(R,scope)
 errors=[]
 for name in ['analysis.xlsx','briefing.pptx']:
  try:
   with zipfile.ZipFile(output/name)as z:
    if any('vbaproject'in n.lower()or'externallinks/'in n.lower()for n in z.namelist()):errors.append(name+' macros/external workbook links')
  except(FileNotFoundError,zipfile.BadZipFile):errors.append('missing/invalid '+name)
 rec('output_files','baseline',errors)
 if not errors:workbook(output/'analysis.xlsx',logs,rec);slides(output/'briefing.pptx',logs,rec)
 return checks
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',default='/workspace/output');p.add_argument('--logs',default='/logs/verifier');a=p.parse_args();logs=Path(a.logs);logs.mkdir(parents=True,exist_ok=True)
 try:c=grade(a.output,logs);result={'status':'scored','reward':int(all(x['passed']for x in c)),'checks':c}
 except(FileNotFoundError,ValueError,KeyError,TypeError,IndexError,zipfile.BadZipFile,E.XMLSyntaxError)as e:result={'status':'scored','reward':0,'checks':[{'criterion_id':'output_files','scenario_id':'baseline','passed':False,'detail':[str(e)]}]}
 except Exception as e:result={'status':'infrastructure_error','reward':None,'error':str(e)};(logs/'exception.log').write_text(traceback.format_exc())
 (logs/'machine_result.json').write_text(json.dumps(result,indent=2))
 if result['reward']is None:raise SystemExit(2)
 (logs/'reward.txt').write_text(str(result['reward']));print(json.dumps(result))
