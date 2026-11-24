from basis_policy import load_policy
from source_equivalence import citations_match
"""Scope artifact checks against separately frozen task construction expectations."""
from pathlib import Path
import json,csv,math,tempfile,subprocess,shutil
from openpyxl import load_workbook
S=json.loads(Path('/tests/scope_spec.json').read_text());O=Path('/workspace/output');L=Path('/logs/verifier');result=json.loads((L/'evaluation.json').read_text());checks=result['checks']
def ck(k,v,detail=None):checks.append({'id':'scope_'+k,'passed':bool(v),'detail':detail})
def eq(a,b):
 if b in [None,'']:return a in [None,'']
 if isinstance(b,(int,float)):
  try:return math.isfinite(float(a)) and abs(float(a)-b)<1e-6
  except (TypeError,ValueError):return False
 return a==b
try:
 try:policy=load_policy(S);ck('public_inputs',True)
 except Exception as error:policy=None;ck('public_inputs',False,type(error).__name__+': '+str(error))
 d=json.loads((O/'scope_decision.json').read_text());ck('request',d.get('request_id')==S['request_id']);ck('as_of',d.get('as_of')==S['as_of']);ck('kind',d.get('kind')==S['kind']);actual={x['key']:x for x in d['decisions']};ck('no_duplicate_decisions',len(actual)==len(d['decisions']));ck('decision_population',set(actual)==set(S['decisions']))
 for k,e in S['decisions'].items():
  a=actual.get(k,{});ck('action_'+k,a.get('action')==e['action']);basis=a.get('basis',[]);ck('citations_'+k,(policy.accepts(k,e,a) if policy is not None else (isinstance(basis,list) and set(e['required_basis']).issubset(set(basis)) and set(basis).issubset(set(S['valid_citations'])))));ck('explanation_'+k,isinstance(a.get('explanation'),str) and bool(a['explanation'].strip()))
 with tempfile.TemporaryDirectory() as temp:
  td=Path(temp)
  def recalc(src,dest,mut=None):
   args=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(dest)]
   if mut:args+=['--mutations',str(mut)]
   p=subprocess.run(args,capture_output=True,text=True,timeout=300)
   if p.returncode:raise RuntimeError(p.stderr[-500:])
   return load_workbook(dest,data_only=True)
  shutil.copyfile(O/'control.xlsx',td/'submission.xlsx');wb=recalc(td/'submission.xlsx',td/'calc.xlsx');forms=load_workbook(O/'control.xlsx',data_only=False);positions={};tables={}
  for sh,expected in S['tables'].items():
   ck('headers_'+sh,[c.value for c in wb[sh][1]]==S['headers'][sh]);table={};pos={}
   for n,row in enumerate(wb[sh].iter_rows(min_row=2,values_only=True),2):
    if row[0] is not None:ck('unique_'+sh+'_'+str(row[0]),row[0] not in table);table[row[0]]=row;pos[row[0]]=n
   tables[sh]=table;positions[sh]=pos;ck('population_'+sh,set(table)==set(expected))
   for k,row in expected.items():
    a=table.get(k,[])
    for col,value in enumerate(row,1):
     if col not in S.get('dynamic_columns',{}).get(sh,[]):ck(sh+'_'+k+'_'+str(col),len(a)>=col and eq(a[col-1],value))
    for col in S.get('formula_columns',{}).get(sh,[]):ck('editable_'+sh+'_'+k+'_'+str(col),k in pos and forms[sh].cell(pos[k],col).data_type=='f')
  for cell,value in S['protected'].items():
   sh,ref=cell.split('!');ck('preserve_'+cell,wb[sh][ref].value==value)
  if S['kind']=='mapping':
   mappings={r[0]:r for r in wb['Mappings'].values if r[0] and r[0]!='relation_key'}
   for k,row in tables['ScopeDecisions'].items():ck('native_decision_link_'+k,eq(row[3],mappings[k][8]));ck('worksheet_citations_'+k,citations_match(row[2],actual[k]['basis']))
  else:
   native=json.loads(Path('/trusted-state/after.json').read_text());suppliers={x['supplier_name']:x['name'] for x in native['doctypes']['Supplier']};journals={(x.get('user_remark') or '').split('\n')[0].removeprefix('C_GROUP '):x['name'] for x in native['doctypes']['Journal Entry']}
   for k,row in tables['CommitteeSuppliers'].items():ck('native_supplier_'+k,row[4]==suppliers[k]);ck('native_journal_'+k,row[5]==journals[k])
   for k,row in tables['CommitteeLines'].items():ck('worksheet_citations_'+k,citations_match(row[7],actual[k]['basis']))
   exported=list(csv.DictReader((O/'committee-package.csv').open()));by={x['supplier_alias']:x for x in exported};ck('packet_unique',len(by)==len(exported));ck('packet_population',set(by)==set(tables['CommitteeSuppliers']))
   for k,row in tables['CommitteeSuppliers'].items():
    for field,value in zip(S['headers']['CommitteeSuppliers'][:-1],row[:-1]):ck('packet_'+k+'_'+field,k in by and eq(by[k][field],value))
  # Real Calc counterfactuals verify selected line scope/amount propagation through committee shares.
  for i,probe in enumerate(S.get('probes',[])):
   mutation=[]
   for m in probe['mutations']:
    sheet=wb[m['sheet']];loc=next(n for n in range(2,sheet.max_row+1) if str(sheet.cell(n,1).value)==m['key']);mutation.append({'sheet':m['sheet'],'cell':sheet.cell(loc,m['column']).coordinate,'value':m['value']})
   file=td/f'probe-{i}.json';file.write_text(json.dumps(mutation));changed=recalc(td/'calc.xlsx',td/f'probe-{i}.xlsx',file)
   for e in probe['checks']:
    sheet=changed[e['sheet']];loc=next(n for n in range(2,sheet.max_row+1) if str(sheet.cell(n,1).value)==e['key']);ck('dependency_'+str(i)+'_'+e['sheet']+'_'+e['key']+'_'+str(e['column']),eq(sheet.cell(loc,e['column']).value,e['value']))
except Exception as e:ck('execution',False,type(e).__name__+': '+str(e))
result['strict_pass']=bool(checks) and all(x['passed'] for x in checks);(L/'evaluation.json').write_text(json.dumps(result,indent=2));(L/'reward.txt').write_text(str(int(result['strict_pass'])));print(json.dumps({'strict_pass':result['strict_pass'],'failed':[x['id'] for x in checks if not x['passed']]}))
