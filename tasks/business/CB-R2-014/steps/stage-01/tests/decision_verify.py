"""Independent arithmetic for planning ledger; no author implementation imports."""
import json,math,collections
from pathlib import Path

def equivalent_history(actual, expected):
 if isinstance(actual,list):
  normalized={}
  for entry in actual:
   if not isinstance(entry,dict) or not isinstance(entry.get('version'),str):return False
   version=entry['version']
   if version in normalized:return False
   normalized[version]=entry
  actual=normalized
 return isinstance(actual,dict) and actual==expected

def verify(w,hb,spec,ck):
 exp=spec['decision_expected'];s=w['DecisionLedger'];got={str(r[0]):r for r in s.iter_rows(min_row=2,values_only=True) if r[0] is not None};ck('decision_keys',len(got)==s.max_row-1 and set(got)==set(exp));total=0
 for key,e in exp.items():
  r=got.get(key,());ok=len(r)>=8
  if ok:ok=all(math.isclose(float(r[c]),float(e[name]),abs_tol=1e-6,rel_tol=1e-9) for c,name in [(1,'source_measure'),(2,'proposed_resource'),(4,'committed_resource')]) and r[3]==e['manual_state'] and r[5]==e['status'] and (r[6] or '')==e['parent_key'] and (r[7] or '')==e['owner_note']
  ck('decision:'+key,ok);total+=e['committed_resource'] if e['status'] in ['active','locked'] else 0
 p=hb['OperatingPlan'];plan={str(r[0]):r for r in p.iter_rows(min_row=2,values_only=True) if r[0] is not None};ck('operating_plan_keys',len(plan)==p.max_row-1 and set(plan)==set(exp))
 for key,e in exp.items():
  r=plan.get(key,());ck('operating_plan:'+key,len(r)>=4 and math.isclose(float(r[1]),e['committed_resource'],abs_tol=1e-6) and r[2]==e['status'] and math.isclose(float(r[3]),e['committed_resource'] if e['status'] in ['active','locked'] else 0,abs_tol=1e-6))
 ck('operating_total',math.isclose(hb['PlanTotals']['B1'].value,total,abs_tol=1e-6));ck('operating_holds',hb['PlanTotals']['B2'].value==sum(e['status'] in ['hold','needs_child_authorization'] for e in exp.values()));ck('operating_retired',hb['PlanTotals']['B3'].value==sum(e['status']=='retired' for e in exp.values()))
 ck('decision_version_history',equivalent_history(json.loads(Path('/workspace/output/decision-history.json').read_text()),spec['decision_expected_history']))

def expected_for_rows(spec,rows):
 mode=spec['schema']['mode'];pol=spec['policy'];dp=spec['decision_expected_history'][pol['version']]['policy'];measure={};parent={}
 if mode=='contribution':
  for cid in dp['customer_ids']:measure['account/'+cid]=sum((x[4]+x[5])*(int('2011-01'<=x[1]<='2011-11') if pol['scope']=='comparable' else 1) for x in rows if x[2]==cid)
 elif mode=='versions':
  for x in rows:
   key=x[1]+'/'+('known_history' if pol['scope']=='pooled' and x[2]!='NaN' else x[2]);measure[key]=measure.get(key,0)+x[3];parent[key]=x[1]+'/known_history' if pol['scope']=='separate' and x[2]!='NaN' else ''
 elif mode=='sentinel':measure={'contradiction':sum((x[3]==-1 and x[4]>0) or (x[3]>=0 and x[4]==0) for x in rows),'no_previous':sum(x[3]==-1 for x in rows),'known_elapsed':sum(x[3]>=0 for x in rows)}
 elif mode=='strata':measure={f'{c}/{r}':sum(x[1:3]==[c,r] for x in rows) for c in [1,2] for r in [1,2,3]}
 result={}
 for key,original in spec['decision_expected'].items():
  e=dict(original)
  if key not in measure:result[key]=e;continue
  m=measure[key];proposed=min(max(m,0)*dp['rate'],dp['cap']) if mode=='contribution' else dp['small_hours'] if mode=='strata' and m<pol['threshold'] else dp['other_hours'] if mode=='strata' else min(math.ceil(m/dp['records_per_hour']),dp['cap']);lock=dp.get('locks',{}).get(key);hold=key in dp.get('holds',[]);review=mode=='versions' and pol['scope']=='separate' and parent.get(key) and key not in dp.get('authorized_children',[]);e.update(source_measure=m,proposed_resource=proposed,committed_resource=0 if hold or review else lock if lock is not None else proposed);result[key]=e
 return result

def verify_probe(w,spec,rows,ck):
 exp=expected_for_rows(spec,rows);got={str(r[0]):r for r in w['DecisionLedger'].iter_rows(min_row=2,values_only=True) if r[0] is not None}
 for key,e in exp.items():
  r=got.get(key,());ck('decision_native_dependency:'+key,len(r)>=8 and all(math.isclose(float(r[c]),e[name],abs_tol=1e-6,rel_tol=1e-9) for c,name in [(1,'source_measure'),(2,'proposed_resource'),(4,'committed_resource')]))
