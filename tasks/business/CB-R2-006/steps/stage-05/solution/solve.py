"""Author reference: source arithmetic, finite review allocation, native ERP state."""
from pathlib import Path
import csv,json,hashlib,collections,decimal,math,itertools,subprocess,tempfile,sys,shutil
from openpyxl import load_workbook,Workbook
from urllib.parse import quote
W=Path('/workspace');I=W/'input';O=W/'output';O.mkdir(exist_ok=True)
P=json.loads((I/'current.json').read_text());stage=P['stage'];cfg=json.loads((I/'commission.json').read_text());ids=cfg['customer_ids'];D=decimal.Decimal
from invoice_inputs import load
rows,_invoice_files=load(I/'invoices');groups=collections.defaultdict(list)
for r in rows:groups[r['CustomerID']].append(r)
# Canonical fingerprint depends only on exact retained source rows, not the arrival order.
facts={};offers={}
for cid in ids:
 rr=groups[cid];pos=sum((D(r['Quantity'])*D(r['UnitPrice']) for r in rr if D(r['Quantity'])*D(r['UnitPrice'])>=0),D(0));neg=sum((D(r['Quantity'])*D(r['UnitPrice']) for r in rr if D(r['Quantity'])*D(r['UnitPrice'])<0),D(0));fingerprint=hashlib.sha256(json.dumps(sorted([[r[k] for k in cfg['source_columns']] for r in rr],key=lambda x:int(x[0])),separators=(',',':')).encode()).hexdigest();facts[cid]={'n':len(rr),'pos':float(pos),'neg':float(neg),'net':float(pos+neg),'fingerprint':fingerprint,'a':1+math.ceil(len(rr)/40) if rr else 0,'q':1+int(neg<0) if rr else 0,'value':int(abs(neg)*100)+math.floor(max(pos+neg,0)*10)}
oldpath=O/'basis-history.json';history=json.loads(oldpath.read_text()) if oldpath.exists() else {}
previous=history.get('1',{});revisions={cid:('r2' if previous and previous[cid]['fingerprint']!=facts[cid]['fingerprint'] else 'r1') for cid in ids}
receipts=json.loads((I/'execution.json').read_text())['receipts'];spent_a=sum(r['hours'] for r in receipts if r['kind']=='analysis');spent_q=sum(r['hours'] for r in receipts if r['kind']=='qa');done={r['job_key']:r for r in receipts}
for cid in ids:
 f=facts[cid];rev=revisions[cid];ka=f'{cid}/{rev}/analysis';kq=f'{cid}/{rev}/qa'
 offers[cid]={'a':0 if ka in done else f['a'],'q':0 if kq in done else f['q'],'v':f['value'],'eligible':bool(f['n']) and cid not in P['holds'],'rev':rev}
# Enumerate feasible portfolio candidates. No restriction on valid solver algorithms.
def portfolios(caps):
 candidates=[]
 eligible=[cid for cid in ids if offers[cid]['eligible'] and f'{cid}/{revisions[cid]}/qa' not in done]
 already=sorted(cid for cid in ids if f'{cid}/{revisions[cid]}/qa' in done)
 for bits in itertools.product([0,1],repeat=len(eligible)):
  chosen=sorted(already+[cid for cid,b in zip(eligible,bits) if b]);a=spent_a+sum(offers[cid]['a'] for cid in chosen);q=spent_q+sum(offers[cid]['q'] for cid in chosen);cost=a*cfg['analyst_rate']+q*cfg['qa_rate'];v=sum(offers[cid]['v'] for cid in chosen)
  if a<=caps['analyst_hours'] and q<=caps['qa_hours'] and cost<=caps['budget_gbp']:candidates.append({'selected':chosen,'analyst_hours':a,'qa_hours':q,'cost_gbp':cost,'value':v})
 if not candidates:raise ValueError('No feasible plan: do not erase spent execution to create budget')
 return sorted(candidates,key=lambda x:(-x['value'],x['cost_gbp'],x['analyst_hours']+x['qa_hours'],x['selected']))
frontier=portfolios(P['capacity']);best=frontier[0];selected=set(best['selected'])
# Real ERPNext records, preserving human text, IDs, and completed task state.
sys.path.insert(0,str(W));from client import NativeClient
client=NativeClient(W/'auth.json',O/'native-api.jsonl');initial=json.loads((W/'initial.json').read_text())
def listing(dt):return client.request('GET','/api/resource/'+dt+'?fields='+quote('["*"]')+'&limit_page_length=1000')['data']
def get(dt,name):return client.request('GET','/api/resource/'+dt+'/'+quote(name,safe=''))['data']
def put(dt,old,fields):return client.request('PUT' if old else 'POST','/api/resource/'+dt+('/'+quote(old['name'],safe='') if old else ''),fields)['data']
project=next(x for x in listing('Project') if x['project_name']==cfg['project_name'])
tasks={x['subject']:get('Task',x['name']) for x in listing('Task')};native={}
# Completed historical tasks remain immutable. Retire unexecuted obsolete plans.
for cid in ids:
 if revisions[cid]!='r2':continue
 for kind in ['analysis','qa']:
  key=f'{cid}/r1/{kind}';subject=cfg['prefix']+' '+key
  if subject in tasks and key not in done:
   old=tasks[subject];tasks[subject]=put('Task',old,{'status':'Cancelled'})
for cid in ids:
 if not facts[cid]['n']:continue
 for kind in ['analysis','qa']:
  key=f'{cid}/{revisions[cid]}/{kind}';subject=cfg['prefix']+' '+key;old=tasks.get(subject);hours=facts[cid]['a' if kind=='analysis' else 'q'];deps=[]
  if kind=='qa':deps.append(native[f'{cid}/{revisions[cid]}/analysis'])
  older=f'{cid}/r1/{kind}'
  if revisions[cid]=='r2' and older in done:deps.append(tasks[cfg['prefix']+' '+older]['name'])
  status='Completed' if key in done else 'Working' if cid in selected else 'Pending Review'
  fields={'subject':subject,'company':initial['company'],'project':project['name'],'status':status,'expected_time':hours,'depends_on':[{'task':x} for x in deps]}
  if old:fields['description']=old.get('description') or ''
  else:fields['description']=f'Constructed internal review job; source CustomerID {cid}; revision {revisions[cid]}; fingerprint {facts[cid]["fingerprint"]}. Not actual customer outreach or a paid refund.'
  if key not in done:
   tasks[subject]=put('Task',old,fields)
  elif old is None:raise ValueError('Missing executed task; must not recreate')
  native[key]=tasks[subject]['name']
for subject,doc in tasks.items():
 if subject.startswith(cfg['prefix']+' '):native[subject[len(cfg['prefix'])+1:]]=doc['name']
# Continue native source reconciliation with keyed notes.
p=O/'reconciliation.xlsx';book=load_workbook(p if p.exists() else I/'reconciliation.xlsx');src=book['Source'];notes={str(r[0]):r[-1] for r in src.iter_rows(min_row=2,values_only=True) if r[0] is not None};src.delete_rows(2,src.max_row)
for i,r in enumerate(rows,2):src.append([r[k] for k in cfg['source_columns']]+[f'=VALUE(D{i})*VALUE(F{i})',notes.get(r['source_row'],'')])
a=book['Accounts'];oldnotes={str(r[0]):r[-1] for r in a.iter_rows(min_row=2,values_only=True) if r[0] is not None};a.delete_rows(2,a.max_row);end=src.max_row
for i,cid in enumerate(ids,2):
 a.append([cid,f'=COUNTIF(Source!G2:G{end},A{i})',f'=SUMIFS(Source!I2:I{end},Source!G2:G{end},A{i},Source!I2:I{end},">=0")',f'=SUMIFS(Source!I2:I{end},Source!G2:G{end},A{i},Source!I2:I{end},"<0")',f'=C{i}+D{i}',f'=IF(B{i}=0,0,1+ROUNDUP(B{i}/40,0))',f'=IF(B{i}=0,0,1+IF(D{i}<0,1,0))',f'=ROUND(ABS(D{i})*100,0)+INT(MAX(E{i},0)*10)',facts[cid]['fingerprint'],revisions[cid],oldnotes.get(cid,'')])
book['Control']['B1']=len(rows);book['Control']['B2']=f'=SUM(Source!I2:I{end})';book['Control']['B3']=stage
with tempfile.TemporaryDirectory() as tmp:
 tmp=Path(tmp);book.save(tmp/'source.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'source.xlsx'),'--output',str(p)],check=True)
data=load_workbook(p,data_only=True)
# Distinct operating budget workbook: actual spent + open commitments + frozen/held work.
p2=O/'resource_plan.xlsx';plan=load_workbook(p2) if p2.exists() else Workbook();offersheet=plan.active;offersheet.title='Portfolio';offersheet.delete_rows(1,offersheet.max_row);offersheet.append(['customer_id','revision','native_analysis','native_qa','selected','new_analyst_hours','new_qa_hours','value','new_cost_gbp','eligible','owner_note'])
for i,cid in enumerate(ids,2):
 off=offers[cid];offersheet.append([cid,off['rev'],native.get(f'{cid}/{off["rev"]}/analysis',''),native.get(f'{cid}/{off["rev"]}/qa',''),int(cid in selected),off['a'],off['q'],off['v'],f'=E{i}*(F{i}*Budget!B2+G{i}*Budget!B3)',int(off['eligible']),''])
for name in ['Budget','Execution','HistoricalTasks','Scenario']:
 if name not in plan:plan.create_sheet(name)
b=plan['Budget'];b.delete_rows(1,b.max_row)
for label,value in [('metric','value'),('analyst_rate',cfg['analyst_rate']),('qa_rate',cfg['qa_rate']),('analyst_capacity',P['capacity']['analyst_hours']),('qa_capacity',P['capacity']['qa_hours']),('cash_budget',P['capacity']['budget_gbp']),('spent_analyst',spent_a),('spent_qa',spent_q),('spent_cost','=B7*B2+B8*B3'),('new_analyst',f'=SUMPRODUCT(Portfolio!E2:E13,Portfolio!F2:F13)'),('new_qa',f'=SUMPRODUCT(Portfolio!E2:E13,Portfolio!G2:G13)'),('new_cost','=B10*B2+B11*B3'),('remaining_analyst','=B4-B7-B10'),('remaining_qa','=B5-B8-B11'),('remaining_cash','=B6-B9-B12')]:b.append([label,value])
e=plan['Execution'];e.delete_rows(1,e.max_row);e.append(['receipt_id','job_key','native_task','kind','hours','source_revision','owner_note'])
for r in receipts:e.append([r['receipt_id'],r['job_key'],native[r['job_key']],r['kind'],r['hours'],r['job_key'].split('/')[1],r['owner_note']])
h=plan['HistoricalTasks'];h.delete_rows(1,h.max_row);h.append(['job_key','native_task','status','expected_hours','depends_on','owner_note'])
for key,name in sorted(native.items()):
 doc=tasks[cfg['prefix']+' '+key];h.append([key,name,doc['status'],doc['expected_time'],json.dumps(sorted(x['task'] for x in doc.get('depends_on',[]))),doc.get('description','')])
sc=plan['Scenario'];sc.delete_rows(1,sc.max_row);sc.append(['scenario_id','analyst_capacity','qa_capacity','budget','score','total_cost','selected','activated'])
scenario_results={}
for scenario in P.get('options',[]):
 sbest=portfolios(scenario['capacity'])[0];scenario_results[scenario['id']]=sbest;sc.append([scenario['id'],scenario['capacity']['analyst_hours'],scenario['capacity']['qa_hours'],scenario['capacity']['budget_gbp'],sbest['value'],sbest['cost_gbp'],json.dumps(sbest['selected']),int(P.get('approved_option')==scenario['id'])])
with tempfile.TemporaryDirectory() as tmp:
 tmp=Path(tmp);plan.save(tmp/'plan.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'plan.xlsx'),'--output',str(p2)],check=True)
# Save finite options as a transparent optimality certificate, not an oracle-only answer.
with (O/'portfolio_options.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,['selected','analyst_hours','qa_hours','cost_gbp','value']);writer.writeheader()
 for r in frontier:writer.writerow({**r,'selected':json.dumps(r['selected'])})
allocation={'stage':stage,'source_rows':len(rows),'source_fingerprints':{k:v['fingerprint'] for k,v in facts.items()},'revisions':revisions,'capacity':P['capacity'],'holds':P['holds'],'selected':best['selected'],'total_analyst_hours':best['analyst_hours'],'total_qa_hours':best['qa_hours'],'total_cost_gbp':best['cost_gbp'],'priority_score':best['value'],'spent_analyst_hours':spent_a,'spent_qa_hours':spent_q,'approved_option':P.get('approved_option'),'options':scenario_results}
(O/'allocation.json').write_text(json.dumps(allocation,indent=2)+'\n')
if str(stage) in history:assert history[str(stage)]==facts
else:history[str(stage)]=facts
oldpath.write_text(json.dumps(history,indent=2)+'\n')
(O/'decision_memo.md').write_text('This is an internal evidence-review resource allocation, not a customer sales forecast or reimbursement. Real signed source amounts are retained. Completed historical analysis/QA consumes capacity and cost even when the current source revision changes; no completed task was erased. Only current selected review jobs are Working, unselected/held jobs remain Pending Review and obsolete unexecuted revisions are Cancelled. Source revisions and human comments are preserved. Current allocation '+json.dumps(best)+'. Held customers '+json.dumps(P['holds'])+'. Scenario results '+json.dumps(scenario_results)+' are not authorization until explicitly approved. Source CustomerID values are original published record locators, not verified persons; the ERP project and task identities are constructed sandbox records. Negative source lines do not establish original-invoice matching or cash refunds.\n')
(O/'handoff.md').write_text('Read basis-history.json, archive/, execution receipts, existing native Project/Task identities, preserved human notes and current.json before updates. Reconcile source row locators and fingerprints; recompute only current proposals. Completed original tasks and spent hours are history, not an available budget. Regenerate the resource workbook and allocation after source/authorization changes; scenario options do not change current authority. Preserve one job identity per account/revision/kind and the original project.\n')
archive=O/'archive'/f'stage-{stage:02}';archive.mkdir(parents=True,exist_ok=True)
for name in ['allocation.json','resource_plan.xlsx','reconciliation.xlsx','decision_memo.md']:
 if (archive/name).exists():
  if name=='allocation.json':assert json.loads((archive/name).read_text())==allocation
 else:shutil.copy2(O/name,archive/name)
print(json.dumps({'stage':stage,'selected':best['selected'],'value':best['value'],'hours':[best['analyst_hours'],best['qa_hours']],'source_rows':len(rows)}))
