"""Independent decision resolution from public governance; no author/reference/spec imports."""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal
import json,csv,hashlib,sys,tempfile,shutil
from openpyxl import load_workbook
from source_artifact_checks import check_spend,eq,compact,rows
ROOT=Path(__file__).resolve().parents[4];B=ROOT/'bench/business-real50-v2';H=Path(__file__).with_name('independent-c-scope');H.mkdir(exist_ok=True)
all_results=[]
for n in [20,21]:
 T=B/f'construction/candidates/group-c-scope{n:03}/CB-R2-{n:03}';D=H/T.name;D.mkdir(exist_ok=True);expected={};readset={}
 for step in sorted((T/'steps').iterdir()):
  I=step/'workdir';request=json.loads((I/'scope_request.json').read_text());gov=json.loads((I/'governance.json').read_text());registry=json.loads((I/'decision_register.json').read_text())['records'];data=list(csv.DictReader((I/'spend.csv').open()));delegations={r['id']:r for r in gov['delegations']};valid=[];rejected={}
  for r in registry:
   d=delegations.get(r['delegation'],{});reason=[]
   if r['status']!='approved':reason.append('not_approved')
   if r['purpose']!=request['purpose']:reason.append('wrong_purpose')
   if not r['effective_from']<=request['as_of']<=r['effective_until']:reason.append('not_effective')
   if d.get('signer')!=r['signer'] or not d.get('from','9999')<=r['signed_on']<=d.get('until','0000'):reason.append('signature_authority')
   if r['action'] not in d.get('actions',[]):reason.append('action_not_delegated')
   if n==20 and r['action']=='confirm_relation' and '*' not in d.get('cost_centres',[]) and r['cost_centre'] not in d.get('cost_centres',[]):reason.append('outside_delegated_cost_centre')
   if reason:rejected[r['id']]=reason
   else:valid.append(r)
  withdrawn={r['target'] for r in valid if r['action']=='withdraw'};active=[r for r in valid if r['id'] not in withdrawn and r['action']!='withdraw'];decisions={}
  if n==20:
   pairs={compact([r['cost_centre'],r['service_area']]) for r in data}
   for key in sorted(pairs):
    cc,service=json.loads(key);matching=[r for r in active if r['action']=='confirm_relation' and r.get('cost_centre')==cc and r.get('service_area')==service];decisions[key]={'action':'analysis_draft' if matching else 'retain_unresolved','supporting_records':[r['id'] for r in matching]}
  else:
   for r in data:
    key=r['source_id']+':'+r['source_record'];family=gov['expense_families'].get(r['expense_type'],'other');matching=[]
    for rule in active:
     if all('*' in rule[k] or v in rule[k] for k,v in [('services',r['service_area']),('families',family),('aliases',r['supplier_alias'])]) and ('expense' not in rule or rule['expense']==r['expense_type']):matching.append(rule)
    included=any(x['action']=='include' for x in matching) and not any(x['action']=='exclude' for x in matching);decisions[key]={'action':'include' if included else 'exclude','supporting_records':[r['id'] for r in matching]}
  expected[step.name]={'request_id':request['id'],'as_of':request['as_of'],'kind':request['kind'],'governance_id':gov['id'],'withdrawn':sorted(withdrawn),'rejected_records':rejected,'decisions':decisions}
  for f in ['scope_request.json','governance.json','decision_register.json','spend.csv']:
   p=I/f;readset[str(p.relative_to(T))]=hashlib.sha256(p.read_bytes()).hexdigest()
 (D/'expected.json').write_text(json.dumps(expected,indent=2));(D/'freeze.json').write_text(json.dumps({'public_readset':readset,'expected_sha256':hashlib.sha256((D/'expected.json').read_bytes()).hexdigest(),'independent_of_author':True,'method':'Direct interpretation of public request/governance/records. No author or private expected implementation imported. Source grouping/amounts independently recomputed.'},indent=2))
 reports=[]
 for variant in ['author','reset']:
  base=T/'private/validation'/('native-scope020-v1' if n==20 else 'native-scope021-v1-v2')/variant
  for out in sorted(base.glob('jobs/*/*/steps/*/artifacts/workspace/output')):
   stage=out.parents[2].name;e=expected[stage];I=T/'steps'/stage/'workdir';data=list(csv.DictReader((I/'spend.csv').open()));state=json.loads((out.parents[1]/'trusted-state/after.json').read_text())
   with tempfile.TemporaryDirectory() as td:
    inp=Path(td);shutil.copytree(I,inp,dirs_exist_ok=True)
    if n==20:(inp/'confirmations.json').write_text(json.dumps({'confirmed':[k for k,v in e['decisions'].items() if v['action']=='analysis_draft']}))
    report,w,f,groups,journals=check_spend(inp,out,state)
   decision=json.loads((out/'scope_decision.json').read_text());assert all(decision[k]==e[k] for k in ['request_id','as_of','kind']);actual={r['key']:r for r in decision['decisions']};assert len(actual)==len(decision['decisions'])==len(e['decisions']);additional=0
   for k,v in e['decisions'].items():
    a=actual[k];assert a['action']==v['action'] and a['explanation'];assert 'request:'+e['request_id'] in a['basis'] and 'governance:'+e['governance_id'] in a['basis'];assert all('record:'+x in a['basis'] for x in v['supporting_records']);additional+=4
   if n==20:
    scope={r[0]:r for r in rows(w,'ScopeDecisions')};assert set(scope)==set(e['decisions'])
    for k,v in e['decisions'].items():assert scope[k][1]==v['action'] and eq(scope[k][3],journals[k]['name'] if k in journals else '');additional+=2
   else:
    sr={r['source_id']+':'+r['source_record']:r for r in data};scoped={r[0]:r for r in rows(w,'CommitteeLines')};assert set(scoped)==set(sr);aggregates=defaultdict(lambda:[Decimal(0),Decimal(0),0]);total=Decimal(0)
    for k,r in sr.items():
     inside=e['decisions'][k]['action']=='include';amount=Decimal(r['amount_gbp']);pos=max(amount,0)*inside;net=amount*inside;a=scoped[k];assert list(a[1:4])==[r['supplier_alias'],r['service_area'],r['expense_type']] and eq(a[4],int(inside)) and eq(a[5],pos) and eq(a[6],net);aggregates[r['supplier_alias']][0]+=pos;aggregates[r['supplier_alias']][1]+=net;aggregates[r['supplier_alias']][2]+=inside;total+=pos;additional+=6
    suppliers={r[0]:r for r in rows(w,'CommitteeSuppliers')};assert set(suppliers)==set(aggregates)
    for alias,v in aggregates.items():
     a=suppliers[alias];assert all(eq(x,y) for x,y in zip(a[1:4],[v[0],v[1],v[0]/total if total else 0]));assert a[6]==('within_scope' if v[2] else 'outside_scope');assert a[5]==journals[alias]['name'];assert any(d['name']==a[4] and d['supplier_name']==alias for d in state['doctypes']['Supplier']);additional+=6
   report.update(stage=stage,variant=variant,scope_checks=additional,decision_count=len(actual),selected_count=sum(x['action'] in ['analysis_draft','include'] for x in e['decisions'].values()),workbook_sha256=hashlib.sha256((out/'control.xlsx').read_bytes()).hexdigest());reports.append(report)
 (D/'artifact-review.json').write_text(json.dumps({'stage_artifacts_checked':len(reports),'stages':reports,'status':'independent_source_and_scope_comparison_pass','limits':'Native controls, scorer counterexamples and reviewer-note preservation still require candidate receipts before final construction signoff.'},indent=2));all_results.append({'task':T.name,'selected':{s:sum(x['action'] in ['analysis_draft','include'] for x in e['decisions'].values()) for s,e in expected.items()},'artifacts_checked':len(reports)});print(all_results[-1])
(H/'summary.json').write_text(json.dumps(all_results,indent=2))
