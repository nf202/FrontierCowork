from pathlib import Path
import json,datetime as dt,hashlib
from collections import defaultdict
from decimal import Decimal,ROUND_HALF_UP,ROUND_FLOOR
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'retail006/independent-review-v4';T=R/'bench/business-real50-v2/construction/candidates/standard-v2-invoice006-v4/CB-R2-006';ref=json.loads((O/'portable-reference.json').read_text());author=json.loads((N/'invoice006-business-dependencies.json').read_text());checks=[];out={};docs={}
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
def date(r):return dt.datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M')
def facts(rows):
 accounts={};group=defaultdict(list)
 for r in rows:group[r['CustomerID']].append(r)
 for cid,rr in group.items():
  n=len(rr);amounts=[Decimal(r['Quantity'])*Decimal(r['UnitPrice']) for r in rr];pos=sum((a for a in amounts if a>=0),Decimal(0));neg=sum((a for a in amounts if a<0),Decimal(0));net=pos+neg;accounts[cid]={'n':n,'positive':str(pos),'negative':str(neg),'net':str(net),'analyst_hours':1+(n+39)//40,'qa_hours':1+int(neg<0),'priority':int((abs(neg)*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP)+(max(net,Decimal(0))*10).to_integral_value(rounding=ROUND_FLOOR))}
 candidates={}
 for r in rows:
  if Decimal(r['Quantity'])>=0:continue
  matches=[p for p in rows if Decimal(p['Quantity'])>0 and p['CustomerID']==r['CustomerID'] and p['StockCode']==r['StockCode'] and Decimal(p['UnitPrice'])==Decimal(r['UnitPrice']) and date(p)<=date(r)]
  candidates[r['source_row']]=[p['source_row'] for p in sorted(matches,key=lambda p:(date(p),int(p['source_row'])))]
 return accounts,candidates
zero={'n':0,'positive':'0','negative':'0','net':'0','analyst_hours':0,'qa_hours':0,'priority':0}
for stage in [1,3,8]:
 visible=ref['stages'][str(stage)]['received_invoice_ids'];docs={}
 for path in (T/'steps').glob('stage-*/workdir/invoices/*.json'):
  d=json.loads(path.read_text())
  if d['invoice_id'] in visible:docs[d['invoice_id']]=d['lines']
 rows=[r for rr in docs.values() for r in rr];a,c=facts(rows);derived=[]
 for key,rr in sorted(docs.items()):
  other=[r for r in rows if r['InvoiceNo']!=key];b,d=facts(other);changes={}
  for cid in sorted(a.keys()|b.keys()):
   aa=a.get(cid,zero);bb=b.get(cid,zero);difference={}
   for k in aa:
    equal=Decimal(aa[k])==Decimal(bb[k]) if isinstance(aa[k],str) else aa[k]==bb[k]
    if not equal:difference[k]={'before':aa[k],'after':bb[k]}
   if difference:changes[cid]=difference
  cand={k:{'before':c.get(k),'after':d.get(k),'negative_unit_removed':k not in d} for k in sorted(c.keys()|d.keys(),key=int) if c.get(k)!=d.get(k)}
  effort=any(any(k in v for k in ['analyst_hours','qa_hours','priority']) for v in changes.values());derived.append({'invoice_id':key,'removed_source_rows':len(rr),'changed_customer_decisions':changes,'changed_negative_candidates':cand,'effort_or_priority_changes':effort,'source_relation_changes':bool(cand)})
 intended=author['stages'][str(stage)]['unit_removal_counterfactuals'];mapped={x['invoice_id']:x for x in intended};ck('same-invoice-population:'+str(stage),set(mapped)==set(docs))
 for row in derived:
  old=mapped[row['invoice_id']];ck('source-relation-removal:'+str(stage)+':'+row['invoice_id'],row['changed_negative_candidates']==old['changed_negative_candidates']);ck('workload-priority-sensitivity:'+str(stage)+':'+row['invoice_id'],row['effort_or_priority_changes']==old['effort_or_priority_changes']);normalized={}
  for cid,changes in old['changed_customer_decisions'].items():
   norm={k:{'before':v['before'],'after':zero[k] if v['after'] is None else v['after']} for k,v in changes.items()}
   norm={k:v for k,v in norm.items() if Decimal(v['before'])!=Decimal(v['after'])}
   if norm:normalized[cid]=norm
  ck('same-field-change-sets-normalized-commissioned-zero-account:'+str(stage)+':'+row['invoice_id'],{k:set(v) for k,v in row['changed_customer_decisions'].items()}=={k:set(v) for k,v in normalized.items()})
 out[str(stage)]={'invoice_units':len(docs),'rows':len(rows),'units_altering_effort_or_priority':sum(x['effort_or_priority_changes'] for x in derived),'units_altering_candidate_relation_or_case_presence':sum(x['source_relation_changes'] for x in derived),'units_with_only_aggregate_effects':[x['invoice_id'] for x in derived if not x['source_relation_changes']],'counterfactuals':derived}
report={'status':'accepted_with_conditions' if all(c['passed'] for c in checks) else 'needs_fix','scope':'Offline source-unit removal sensitivity, independently recomputed from genuine raw-field projections. Not native perturbations, model evidence or effective-resource count.','check_count':len(checks),'checks':checks,'stages':out,'effective_resources_accepted':0,'interpretation':['For removing the sole invoice of a commissioned customer, this reference retains required zero-row account values; author offline report uses None to indicate missing grouping, not permissible deletion in the task.','16/18/20 relation-affecting units include removal of negative case itself; do not equate them all with difficult competing-positive comparisons.','An invoice affecting a priority/effort estimate may still leave selected optimal portfolio unchanged; this report does not prove final selection or native action changes.','Quantitative usage plus hashes is necessary provenance, not sufficient cross-resource depth.','54 units are1dataset/1family and0original invoice documents; accept final resource mechanism only after actual source exposure, intended decisions and native controls.']};(O/'business-dependency-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(checks),[(k,v['units_altering_effort_or_priority'],v['units_altering_candidate_relation_or_case_presence']) for k,v in out.items()],[c for c in checks if not c['passed']][:8])
