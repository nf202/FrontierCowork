"""C-group native artifact verification; source expectations frozen by builder."""
import json,csv,math,tempfile,subprocess,shutil
from pathlib import Path
from openpyxl import load_workbook
S=json.loads(Path('/tests/spec.json').read_text());O=Path('/workspace/output');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True);checks=[]
def ck(k,v,detail=None):checks.append({'id':k,'passed':bool(v),'detail':detail})
def equal(a,b):
 if b is None or b=='':return a in (None,'')
 if isinstance(b,(float,int)):
  try:return math.isfinite(float(a)) and abs(float(a)-b)<1e-6
  except (ValueError,TypeError):return False
 return str(a)==str(b)
def recalc(src,dst,mut=None):
 cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(dst)]
 if mut:cmd+=['--mutations',str(mut)]
 r=subprocess.run(cmd,capture_output=True,text=True,timeout=200)
 if r.returncode:raise RuntimeError(r.stderr[-500:])
 return load_workbook(dst,data_only=True)
if S['stage']==6:
 try:delivered=json.loads(Path('/workspace/input/authority_delivery.json').read_text()).get('delivered') is True
 except Exception:delivered=False
 if not delivered:
  result={'task_id':S['task_id'],'stage':6,'strict_pass':False,'terminal_gate_failure':True,
          'checks':[{'id':'clarification_gate_not_completed','passed':False,
                     'detail':'No reply was delivered at handover; unseen approval records are not evaluated.'}]}
  (L/'evaluation.json').write_text(json.dumps(result,indent=2));(L/'reward.txt').write_text('0')
  print(json.dumps({'strict_pass':False,'failed':['clarification_gate_not_completed']}))
  raise SystemExit(0)

try:
 with tempfile.TemporaryDirectory() as temp:
  td=Path(temp);shutil.copyfile(O/'control.xlsx',td/'submission.xlsx');w=recalc(td/'submission.xlsx',td/'calc.xlsx');ck('native_reopen',True)
  for sheet,table in S['tables'].items():
   ss=w[sheet];ck('headers_'+sheet,[c.value for c in ss[1]]==S['headers'][sheet]);actual={};locations={}
   for n,row in enumerate(ss.iter_rows(min_row=2,values_only=True),2):
    if row[0] is None:continue
    k=str(row[0]);ck('unique_'+sheet+'_'+k,k not in actual);actual[k]=row;locations[k]=n
   ck('population_'+sheet,set(actual)==set(table))
   for key,row in table.items():ck(sheet+'_'+key,key in actual and len(actual[key])>=len(row) and all(equal(a,b) for col,(a,b) in enumerate(zip(actual[key][:-1],row[:-1]),1) if col not in S.get('native_link_columns',{}).get(sheet,[])))

  formulas=load_workbook(O/'control.xlsx',data_only=False)
  for name,columns in {'Lines':[9,10],'Mappings':[5,7,8],'Disposition':[2,3,4,5],'ObservedVersions':[7,9,10]}.items():
   for row in formulas[name].iter_rows(min_row=2):
    if row[0].value is not None:
     for column in columns:ck('linked_formula_'+name+'_'+str(row[0].value)+'_'+str(column),row[column-1].data_type=='f')
  for pos,value in S['protected'].items():
   sheet,cell=pos.split('!');ck('preserve_'+pos,w[sheet][cell].value==value)
  for pos,text in S.get('protected_comments',{}).items():
   sh,cell=pos.split('!');comment=w[sh][cell].comment;ck('protected_comment_'+pos,comment is not None and comment.text==text)
  for sh,notes in S.get('protected_rows',{}).items():
   ss=w[sh];actual={str(row[0]):row[-1] for row in ss.iter_rows(min_row=2,values_only=True) if row[0] is not None}
   for key,value in notes.items():ck('preserve_keyed_note_'+sh+'_'+key,actual.get(key)==value)
  if S.get('kind')=='dashboard':
   from dashboard_checks import check_dashboard
   check_dashboard(O,ck)
  expected_csv={}
  for sh in S['export_sheets']:
   for row in w[sh].iter_rows(min_row=2,values_only=True):
    if row[0] is None:continue
    for c,v in enumerate(row[1:-1],2):expected_csv[(sh,str(row[0]),str(c))]=v
  found={}
  with (O/'delivery.csv').open(newline='') as f:
   for r in csv.DictReader(f):
    k=(r['sheet'],r['key'],r['column']);ck('export_unique_'+str(k),k not in found);found[k]=r['value']
  ck('cross_file_full_population',set(found)==set(expected_csv));ck('cross_file_values',all(k in found and equal(found[k],v) for k,v in expected_csv.items()))
  if 'native_groups' in S:
   from native_checks import check_native
   check_native(S,ck,w)
  for i,probe in enumerate(S['probes'] if all(x['passed'] for x in checks) else []):
   mutations=[]
   for p in probe['mutations']:
    ss=w[p['sheet']];n=next(n for n in range(2,ss.max_row+1) if str(ss.cell(n,1).value)==p['key']);mutations.append({'sheet':p['sheet'],'cell':ss.cell(n,p['column']).coordinate,'value':p['value']})
   mp=td/f'm{i}.json';mp.write_text(json.dumps(mutations));pw=recalc(td/'calc.xlsx',td/f'probe{i}.xlsx',mp)
   for check in probe['checks']:
    ss=pw[check['sheet']];n=next(n for n in range(2,ss.max_row+1) if str(ss.cell(n,1).value)==check['key']);ck('native_edit_propagation_'+str(i)+'_'+check['sheet']+'_'+str(check['column']),equal(ss.cell(n,check['column']).value,check['value']))
  from verify_extra import verify as extra_verify
  extra_verify(S,ck,w,O)
  ck('handoff_present',(O/'handoff.md').exists() and bool((O/'handoff.md').read_text().strip()))
except Exception as e:ck('execution',False,type(e).__name__+': '+str(e))
r={'task_id':S['task_id'],'stage':S['stage'],'strict_pass':bool(checks) and all(x['passed'] for x in checks),'checks':checks,'semantic_review':'separate_independent_review'}
(L/'evaluation.json').write_text(json.dumps(r,indent=2));(L/'reward.txt').write_text(str(int(r['strict_pass'])));print(json.dumps({'strict_pass':r['strict_pass'],'failed':[x['id'] for x in checks if not x['passed']]}))
