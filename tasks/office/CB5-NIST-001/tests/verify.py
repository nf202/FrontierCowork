from pathlib import Path
import argparse,json,math,subprocess,sys,shutil,traceback,zipfile
import openpyxl
from oracle import load_sources,evaluate,serial
from ppt_graph import inspect,rendered_text,norm
from native_recalc import recalculate
A=Path(__file__).resolve().parent;SRC=A/'source';C=json.loads((SRC/'public-contract.json').read_text());G=json.loads((A/'graph.json').read_text())
def columns(s,heads):
 index={};err=[]
 for c in s[1]:
  k=norm(c.value or'')
  if k:index.setdefault(k,[]).append(c.column)
 for h in heads:
  if len(index.get(norm(h),[]))!=1:err.append(s.title+' missing/duplicate header '+h)
 return {h:index[norm(h)][0] for h in heads if len(index.get(norm(h),[]))==1},err
def rawrows(w,sn,heads):
 if sn not in w:return [],['missing '+sn]
 s=w[sn];ix,err=columns(s,heads)
 if err:return [],err
 rows=[[s.cell(r,ix[h]).value for h in heads]for r in range(2,s.max_row+1)if s.cell(r,ix[heads[0]]).value not in[None,'']]
 return rows,[]
def same(a,b,time=False):
 if time:
  try:return abs(serial(a)-serial(b))<1/86400
  except(Exception):return False
 if isinstance(b,(int,float)):return isinstance(a,(int,float))and not isinstance(a,bool)and math.isfinite(a)and a==b
 return (''if a is None else str(a)).strip()==str(b).strip()
def ready_same(actual,expected):
 if isinstance(actual,bool):return int(actual)==expected
 return same(actual,expected)
def compare(w,sn,expected,keys,timecols=()):
 rows,err=rawrows(w,sn,C['machine_headers'][sn])
 if sn=='Graph':
  rows=[r[:1]+[str(r[1]).strip().upper()]+r[2:]for r in rows]
 if sn=='Trace':
  stops={r[0]:max(x[1]for x in expected if x[0]==r[0])for r in expected};seen=set();kept=[]
  for r in rows:
   key0=(str(r[0]).strip(),str(r[1]).strip())
   if key0 in seen:err.append('Trace duplicate including padding')
   seen.add(key0)
   is_padding=all(v in[None,'']for v in r[2:])
   if is_padding:
    valid=r[0]in stops and isinstance(r[1],(int,float))and not isinstance(r[1],bool)and r[1]==int(r[1])and stops.get(r[0],24)<r[1]<=24
    if valid:continue
   kept.append(r)
  rows=kept
 key=lambda r:tuple(str(r[i]).strip()for i in keys);got={key(r):r for r in rows};want={key(r):r for r in expected}
 if len(got)!=len(rows)or set(got)!=set(want):err.append(sn+' key set/duplicate')
 for k,b in want.items():
  if k not in got:continue
  for j,v in enumerate(b):
   if not (ready_same(got[k][j],v)if sn=='Readiness'and C['machine_headers'][sn][j]=='Ready'else same(got[k][j],v,time=j in timecols)):err.append(f'{sn} {k} {C["machine_headers"][sn][j]} got={got[k][j]!r} expected={v!r}')
 return err

def workbook(path,logs,data):
 out=[]
 def rec(cid,sc,err):out.append({'criterion_id':cid,'scenario_id':sc,'passed':not err,'detail':err[:80]})
 for sc in['baseline','approval_received','notice_withdrawn']:
  d=logs/sc;d.mkdir(parents=True,exist_ok=True);w=openpyxl.load_workbook(path);patch=[]
  if sc=='approval_received':patch=[('Evidence','EV_C02_APPROVAL1','Status','APPROVED')]
  elif sc=='notice_withdrawn':patch=[('Notices','RV_C04','Status','DRAFT')]
  for sn,key,col,value in patch:
   if sn in w:
    ix,err=columns(w[sn],C['machine_headers'][sn])
    if not err:
     for r in range(2,w[sn].max_row+1):
      if w[sn].cell(r,ix[C['machine_headers'][sn][0]]).value==key:w[sn].cell(r,ix[col],value)
  before=d/'before.xlsx';after=d/'after.xlsx';w.save(before);recalculate(before,after,d/'native');v=openpyxl.load_workbook(after,data_only=True);f=openpyxl.load_workbook(after,data_only=False);e=evaluate(data,G,sc)
  er=[]
  for sn,keys,tc in[('Register',[0],[]),('Notices',[0],[4]),('Evidence',[0],[7])]:er+=compare(v,sn,e[sn],keys,tc)
  if 'Controls'not in v:er.append('missing Controls')
  else:
   if not same(v['Controls']['B2'].value,data['cutoff'],True):er.append('cutoff')
   if not same(v['Controls']['B3'].value,24):er.append('MaxSteps')
  rec('given_evidence',sc,er)
  rec('source_graph',sc,compare(v,'Graph',e['Graph'],[0,1]))
  rec('state_trace',sc,compare(v,'Trace',e['Trace'],[0,1]))
  rec('readiness',sc,compare(v,'Readiness',e['Readiness'],[0]))
  rec('summary',sc,compare(v,'Summary',e['Summary'],[0]))
  er=[]
  # Live computation is required, but invariant step numbers/blank outputs may be constants.
  # Published native continuations, above, test the actual dependency results.
  for sn in ['Readiness','Trace','Summary']:
   if sn not in f or not any(c.data_type=='f' for row in f[sn] for c in row):er.append(sn+' requires live derived formulas')
  rec('live_dependencies',sc,er)
 return out

def grade(output,logs):
 output=Path(output);logs=Path(logs);logs.mkdir(parents=True,exist_ok=True);checks=[]
 def rec(cid,err):checks.append({'criterion_id':cid,'scenario_id':'baseline','passed':not err,'detail':err[:80]})
 er=[]
 for filename in['process.pptx','readiness.xlsx']:
  p=output/filename
  if p.is_symlink()or not p.is_file():er.append(filename+' missing/not regular');continue
  try:
   with zipfile.ZipFile(p)as z:
    if any('vbaproject'in n.lower()or'externallinks/'in n.lower()for n in z.namelist()):er.append(filename+' macros/external dependencies')
  except(zipfile.BadZipFile,OSError):er.append(filename+' invalid Office package')
 rec('output_files',er)
 if er:return checks
 # Oracle/source errors are infrastructure, never an answer failure.
 data=load_sources(SRC);truth=evaluate(data,G)
 try:info=inspect(output/'process.pptx',G,truth)
 except(KeyError,ValueError,TypeError,IndexError,zipfile.BadZipFile)as ex:rec('native_diagram',['malformed submitted diagram '+str(ex)]);info=None
 if info:
  rec('native_diagram',info['graph']);rec('cross_application',info['table'])
  native=logs/'impress';native.mkdir(exist_ok=True)
  cmd=['/usr/bin/python3',str(A/'native_impress.py'),'--source',str(output/'process.pptx'),'--out',str(native),'--mode','pdf_only']
  r=subprocess.run(cmd,capture_output=True,text=True,timeout=180);(native/'wrapper.stdout').write_text(r.stdout);(native/'wrapper.stderr').write_text(r.stderr)
  if r.returncode:raise RuntimeError('Native read-only render failed; preserve evidence, not a model zero')
  rec('rendered_visibility',rendered_text(native/'render.pdf',info,logs/'rendered-node-text.json'))
 checks+=workbook(output/'readiness.xlsx',logs/'workbook',data)
 return checks
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--logs',required=True);args=p.parse_args();logs=Path(args.logs);logs.mkdir(parents=True,exist_ok=True)
 try:
  checks=grade(args.output,logs);result={'status':'scored','reward':int(all(c['passed']for c in checks)),'checks':checks};code=0
 except Exception as ex:
  result={'status':'infrastructure_error','reward':None,'error':str(ex),'traceback':traceback.format_exc()};code=2
 (logs/'machine_result.json').write_text(json.dumps(result,indent=2,default=str)+'\n');(logs/'reward.json').write_text(json.dumps({'reward':result['reward']})+'\n')
 if result['reward']is not None:(logs/'reward.txt').write_text(str(result['reward']))
 print(json.dumps(result,default=str));sys.exit(code)
