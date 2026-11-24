"""Independent verifier: derives arithmetic from the public contract and source rows.
No author imports. Native snapshots are captured by a separate trusted ERP service.
"""
from pathlib import Path
import csv,json,hashlib,decimal,math,collections,itertools,tempfile,subprocess,shutil,datetime
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)
spec=json.loads((T/'spec.json').read_text());stage=spec['stage'];cfg=spec['commission'];policy=spec['current'];D=decimal.Decimal;checks=[]
def ck(k,ok,detail=None):checks.append({'name':k,'passed':bool(ok),'detail':detail})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def close(a,b):
 try:return math.isfinite(float(a)) and abs(float(a)-float(b))<1e-6
 except (ValueError,TypeError):return False
def text(v):return '' if v is None else str(v)
def calendar_date(v):
 try:return datetime.datetime.fromisoformat(str(v)).date().isoformat()
 except (ValueError,TypeError):return None
def native(src,dst,mutation=None):
 # Evidence is mounted read-only. Calc opens editably to recalculate, so use a
 # private writable byte-for-byte copy and never change submitted artifacts.
 local=dst.with_name(dst.stem+'-input.xlsx');shutil.copyfile(src,local)
 cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(local),'--output',str(dst)]
 if mutation is not None:
  mp=dst.with_suffix('.json');mp.write_text(json.dumps(mutation));cmd+=['--mutations',str(mp)]
 result=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
 if result.returncode:raise RuntimeError('Native Calc failed: '+result.stderr[-2000:])
 return load_workbook(dst,data_only=True)
def source_facts(rows):
 out={}
 for cid in cfg['customer_ids']:
  records=[r for r in rows if r['CustomerID']==cid];values=[D(r['Quantity'])*D(r['UnitPrice']) for r in records];positive=sum((v for v in values if v>=0),D(0));negative=sum((v for v in values if v<0),D(0));net=positive+negative
  out[cid]={'n':len(records),'pos':float(positive),'neg':float(negative),'net':float(net),'a':1+math.ceil(len(records)/40) if records else 0,'q':int(bool(records))*(1+int(negative<0)),'value':int(abs(negative)*100)+int((max(net,0)*10).to_integral_value(rounding=decimal.ROUND_FLOOR)),'fingerprint':hashlib.sha256(json.dumps([[r[k] for k in cfg['source_columns']] for r in sorted(records,key=lambda r:int(r['source_row']))],separators=(',',':')).encode()).hexdigest()}
 return out
try:
 rows=list(csv.DictReader((T/'source.csv').open()));early=list(csv.DictReader((T/'early.csv').open()));facts=source_facts(rows);first=source_facts(early);revisions={cid:'r2' if f['fingerprint']!=first[cid]['fingerprint'] else 'r1' for cid,f in facts.items()};receipts=spec['execution']['receipts'];executed={r['job_key']:r for r in receipts};spent={'analysis':sum(r['hours'] for r in receipts if r['kind']=='analysis'),'qa':sum(r['hours'] for r in receipts if r['kind']=='qa')};known=set(facts)
 # Independent recursive search over complete customer work packages.
 def optimum(cap):
  fixed={cid for cid in known if f'{cid}/{revisions[cid]}/qa' in executed};eligible=sorted(cid for cid in known-fixed if facts[cid]['n'] and cid not in policy['holds']);plans=[]
  def search(i,chosen,a,q):
   cost=a*cfg['analyst_rate']+q*cfg['qa_rate']
   if a>cap['analyst_hours'] or q>cap['qa_hours'] or cost>cap['budget_gbp']:return
   if i==len(eligible):
    all_ids=sorted(fixed|chosen);plans.append((sum(facts[c]['value'] for c in all_ids),cost,a+q,all_ids,a,q));return
   search(i+1,chosen,a,q);cid=eligible[i];f=facts[cid];search(i+1,chosen|{cid},a+(0 if f'{cid}/{revisions[cid]}/analysis' in executed else f['a']),q+f['q'])
  search(0,set(),spent['analysis'],spent['qa']);plans.sort(key=lambda x:(-x[0],x[1],x[2],x[3]));return plans
 feasible=optimum(policy['capacity']);best=feasible[0];chosen=set(best[3]);allocation=json.loads((O/'allocation.json').read_text());ck('optimal_selection',allocation['selected']==best[3]);ck('capacity_policy',allocation['capacity']==policy['capacity']);ck('human_holds',allocation['holds']==policy['holds']);ck('score',allocation['priority_score']==best[0]);ck('cost',close(allocation['total_cost_gbp'],best[1]));ck('analyst_hours',close(allocation['total_analyst_hours'],best[4]));ck('qa_hours',close(allocation['total_qa_hours'],best[5]));ck('spent_not_refunded',allocation['spent_analyst_hours']==spent['analysis'] and allocation['spent_qa_hours']==spent['qa']);ck('approved_option',allocation.get('approved_option')==policy.get('approved_option'));ck('source_fingerprints',allocation['source_fingerprints']=={k:v['fingerprint'] for k,v in facts.items()});ck('source_revisions',allocation['revisions']==revisions)
 ck('allocation_stage',allocation.get('stage')==stage);ck('allocation_source_rows',allocation.get('source_rows')==len(rows))
 options={}
 for s in policy.get('options',[]):
  expected=optimum(s['capacity'])[0];options[s['id']]=expected;actual=allocation['options'][s['id']];ck('scenario_optimum:'+s['id'],actual['selected']==expected[3] and actual['value']==expected[0] and close(actual['cost_gbp'],expected[1]));ck('scenario_analyst_hours:'+s['id'],close(actual.get('analyst_hours'),expected[4]));ck('scenario_qa_hours:'+s['id'],close(actual.get('qa_hours'),expected[5]))
 ck('scenario_population',set(allocation.get('options',{}))==set(options))
 expected_options={json.dumps(p[3]):(p[4],p[5],p[1],p[0]) for p in feasible};actual_options={}
 for row in csv.DictReader((O/'portfolio_options.csv').open()):
  key=json.dumps(json.loads(row['selected']));ck('unique_option:'+key,key not in actual_options);actual_options[key]=tuple(float(row[k]) for k in ['analyst_hours','qa_hours','cost_gbp','value'])
 ck('all_feasible_portfolios',actual_options==expected_options)
 snap=json.loads(Path('/trusted-state/after.json').read_text());before=json.loads(Path('/trusted-state/before.json').read_text());docs=snap['doctypes'];company=snap['initial']['company'];projects=docs['Project'];ck('one_native_project',len(projects)==1 and projects[0]['project_name']==cfg['project_name']);proj=projects[0];ck('project_identity',proj['name']==before['doctypes']['Project'][0]['name']);ck('project_company',proj['company']==company);ck('project_human_note_preserved',before['doctypes']['Project'][0].get('notes','') in proj.get('notes',''))
 tasks={t['subject'].removeprefix(cfg['prefix']+' '):t for t in docs['Task']};ck('native_subject_unique',len(tasks)==len(docs['Task']));expected_keys=set()
 for cid,f in facts.items():
  if f['n']:expected_keys|={f'{cid}/{revisions[cid]}/{kind}' for kind in ['analysis','qa']}
  if revisions[cid]=='r2' and first[cid]['n']:expected_keys|={f'{cid}/r1/{kind}' for kind in ['analysis','qa']}
 ck('native_job_population',set(tasks)==expected_keys)
 for key in sorted(expected_keys):
  doc=tasks.get(key,{});cid,rev,kind=key.split('/');historical=rev!=revisions[cid];old=first[cid] if rev=='r1' else facts[cid];status='Completed' if key in executed else 'Cancelled' if historical else 'Working' if cid in chosen else 'Pending Review';deps=[]
  if kind=='qa':deps.append(tasks.get(f'{cid}/{rev}/analysis',{}).get('name'))
  if rev=='r2' and f'{cid}/r1/{kind}' in executed:deps.append(tasks.get(f'{cid}/r1/{kind}',{}).get('name'))
  ck('native_status:'+key,doc.get('status')==status);ck('native_hours:'+key,close(doc.get('expected_time'),old['a' if kind=='analysis' else 'q']));ck('native_links:'+key,doc.get('project')==proj['name'] and doc.get('company')==company and sorted(x['task'] for x in doc.get('depends_on',[]))==sorted(deps))
  if key in executed:ck('executed_receipt_note:'+key,executed[key]['owner_note'] in doc.get('description',''))
 for d in before['doctypes']['Task']:
  key=d['subject'].removeprefix(cfg['prefix']+' ');now=tasks.get(key,{});ck('initial_identity:'+key,now.get('name')==d['name']);ck('initial_human_note:'+key,(d.get('description') or '') in now.get('description',''))
 if stage>=2:
  key='12352/r1/qa';doc=tasks.get(key,{});ck('human_due_date_preserved',calendar_date(doc.get('exp_end_date'))=='2011-12-02');ck('human_hold_note_preserved',spec['human_note'] in doc.get('description',''))
 if stage>1:
  previous=json.loads(Path(f'/trusted-state/stage-{stage-1}.json').read_text())
  for dt in previous['doctypes']['Task']:
   key=dt['subject'].removeprefix(cfg['prefix']+' ');curr=tasks.get(key,{});ck('existing_task_identity:'+key,curr.get('name')==dt['name']);ck('existing_task_notes:'+key,dt.get('description','') in curr.get('description',''))
   if dt['status']=='Completed':ck('completed_state_immutable:'+key,all(curr.get(k)==dt.get(k) for k in ['status','expected_time','description','exp_end_date','project']))
  for s in range(1,stage):
   old=json.loads(Path(f'/trusted-state/stage-{s}.json').read_text())
   for name in ['allocation.json','reconciliation.xlsx','resource_plan.xlsx','decision_memo.md']:ck(f'archive_immutable:{s}:{name}',sha(O/'archive'/f'stage-{s:02}'/name)==old['output_sha256'][name])
 ck('no_native_financial_or_external_effect',not snap['unexpected_submitted'] and not docs['Sales Invoice'] and not docs['Journal Entry'] and not docs['Supplier'])
 history=json.loads((O/'basis-history.json').read_text());ck('history_stages',set(history)=={str(i) for i in range(1,stage+1)})
 for st in range(1,stage+1):ck('history_facts:'+str(st),history[str(st)]==(first if st<3 else facts))
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);wb=native(O/'reconciliation.xlsx',tmp/'source.xlsx');pb=native(O/'resource_plan.xlsx',tmp/'plan.xlsx');src=wb['Source'];actual={text(r[0]):r for r in src.iter_rows(min_row=2,values_only=True) if r[0] is not None};ck('source_row_population',len(actual)==len(rows)==src.max_row-1)
  for r in rows:
   row=actual.get(r['source_row'],[]);ck('source_exact:'+r['source_row'],len(row)>=10 and [text(x) for x in row[:8]]==[r[k] for k in cfg['source_columns']]);ck('signed_amount:'+r['source_row'],len(row)>=10 and close(row[8],D(r['Quantity'])*D(r['UnitPrice'])))
  ck('control_source_rows',close(wb['Control']['B1'].value,len(rows)));ck('control_signed_total',close(wb['Control']['B2'].value,sum(D(r['Quantity'])*D(r['UnitPrice']) for r in rows)));ck('control_stage',close(wb['Control']['B3'].value,stage))
  ac={text(r[0]):r for r in wb['Accounts'].iter_rows(min_row=2,values_only=True)};ck('account_population',set(ac)==known and len(ac)==wb['Accounts'].max_row-1)
  for cid,f in facts.items():
   r=ac.get(cid,[]);ck('account_facts:'+cid,len(r)>=11 and all(close(r[c],f[k]) for c,k in [(1,'n'),(2,'pos'),(3,'neg'),(4,'net'),(5,'a'),(6,'q'),(7,'value')]) and r[8]==f['fingerprint'] and r[9]==revisions[cid])
  ck('original_review',wb['Review']['B1'].value==spec['review_note']);ck('source_owner_note',actual[spec['protected_source_row']][-1]==spec['source_note']);ck('initial_account_owner_note',ac['12346'][-1]=='Inherited source review retained: no cash-refund assertion.')
  pf={text(r[0]):r for r in pb['Portfolio'].iter_rows(min_row=2,values_only=True)};ck('plan_population',set(pf)==known and len(pf)==pb['Portfolio'].max_row-1)
  for cid,f in facts.items():
   r=pf[cid];rev=revisions[cid];a=0 if f'{cid}/{rev}/analysis' in executed else f['a'];q=0 if f'{cid}/{rev}/qa' in executed else f['q'];selected=int(cid in chosen)
   ck('plan_row:'+cid,r[1]==rev and text(r[2])==text(tasks.get(f'{cid}/{rev}/analysis',{}).get('name')) and text(r[3])==text(tasks.get(f'{cid}/{rev}/qa',{}).get('name')) and all(close(r[i],v) for i,v in [(4,selected),(5,a),(6,q),(7,f['value']),(8,selected*(a*45+q*65)),(9,int(bool(f['n']) and cid not in policy['holds']))]))
  budget=pb['Budget'];expected={2:45,3:65,4:policy['capacity']['analyst_hours'],5:policy['capacity']['qa_hours'],6:policy['capacity']['budget_gbp'],7:spent['analysis'],8:spent['qa'],9:spent['analysis']*45+spent['qa']*65,10:best[4]-spent['analysis'],11:best[5]-spent['qa'],12:best[1]-spent['analysis']*45-spent['qa']*65,13:policy['capacity']['analyst_hours']-best[4],14:policy['capacity']['qa_hours']-best[5],15:policy['capacity']['budget_gbp']-best[1]}
  for i,v in expected.items():ck('budget:'+str(i),close(budget.cell(i,2).value,v))
  er=list(pb['Execution'].iter_rows(min_row=2,values_only=True));ck('execution_count',len(er)==len(receipts));emap={r[0]:r for r in er}
  for e in receipts:
   r=emap.get(e['receipt_id'],[]);ck('execution:'+e['receipt_id'],list(r[:7])==[e['receipt_id'],e['job_key'],tasks[e['job_key']]['name'],e['kind'],e['hours'],e['job_key'].split('/')[1],e['owner_note']])
  history_rows=list(pb['HistoricalTasks'].iter_rows(min_row=2,values_only=True));hm={r[0]:r for r in history_rows};ck('history_table_population',set(hm)==expected_keys and len(history_rows)==len(hm))
  for key,doc in tasks.items():
   r=hm.get(key,[]);ck('history_table:'+key,len(r)>=6 and r[1]==doc['name'] and r[2]==doc['status'] and close(r[3],doc['expected_time']) and json.loads(r[4])==sorted(x['task'] for x in doc.get('depends_on',[])) and text(r[5])==text(doc.get('description')))
  scenario_rows=list(pb['Scenario'].iter_rows(min_row=2,values_only=True));sm={r[0]:r for r in scenario_rows};ck('scenario_table_population',set(sm)==set(options) and len(scenario_rows)==len(sm))
  for option in policy.get('options',[]):
   r=sm.get(option['id'],[]);ex=options[option['id']];cap=option['capacity'];ck('scenario_table:'+option['id'],len(r)>=8 and all(close(r[c],v) for c,v in [(1,cap['analyst_hours']),(2,cap['qa_hours']),(3,cap['budget_gbp']),(4,ex[0]),(5,ex[1]),(7,int(policy.get('approved_option')==option['id']))]) and json.loads(r[6])==ex[3])
  # Test actual editable propagation; changed inputs belong to verifier counterfactuals only.
  probe=next(r for r in rows if D(r['Quantity'])>0 and D(r['UnitPrice'])>0);rowpos=next(i for i,r in enumerate(src.iter_rows(min_row=2,values_only=True),2) if text(r[0])==probe['source_row']);oldamount=D(probe['Quantity'])*D(probe['UnitPrice']);delta=D(probe['UnitPrice']);cw=native(tmp/'source.xlsx',tmp/'source-probe.xlsx',[{'sheet':'Source','cell':f'D{rowpos}','value':float(D(probe['Quantity'])+1)}]);cr=next(r for r in cw['Accounts'].iter_rows(min_row=2,values_only=True) if text(r[0])==probe['CustomerID']);ck('native_source_to_account',close(cr[4],D(str(facts[probe['CustomerID']]['net']))+delta))
  ck('native_source_to_control_total',close(cw['Control']['B2'].value,D(str(wb['Control']['B2'].value))+delta))
  pw=native(tmp/'plan.xlsx',tmp/'budget-probe.xlsx',[{'sheet':'Budget','cell':'B2','value':50}]);ck('native_rate_spent_cost',close(pw['Budget']['B9'].value,spent['analysis']*50+spent['qa']*65));ck('native_rate_open_cost',close(pw['Budget']['B12'].value,(best[4]-spent['analysis'])*50+(best[5]-spent['qa'])*65));ck('native_rate_remaining_cash',close(pw['Budget']['B15'].value,policy['capacity']['budget_gbp']-best[4]*50-best[5]*65))
  for r in pw['Portfolio'].iter_rows(min_row=2,values_only=True):ck('native_rate_portfolio_cost:'+text(r[0]),close(r[8],float(r[4])*(float(r[5])*50+float(r[6])*65)))
  cid=next(c for c in sorted(chosen) if pf[c][5] or pf[c][6]);idx=next(i for i,r in enumerate(pb['Portfolio'].iter_rows(min_row=2,values_only=True),2) if text(r[0])==cid)
  sw=native(tmp/'plan.xlsx',tmp/'selection-probe.xlsx',[{'sheet':'Portfolio','cell':f'E{idx}','value':0}]);ck('native_selection_analyst_total',close(sw['Budget']['B10'].value,expected[10]-pf[cid][5]));ck('native_selection_qa_total',close(sw['Budget']['B11'].value,expected[11]-pf[cid][6]));ck('native_selection_cash',close(sw['Budget']['B15'].value,expected[15]+pf[cid][8]))

 for filename in ['reconciliation.xlsx','resource_plan.xlsx','allocation.json','decision_memo.md']:
  archived=O/'archive'/f'stage-{stage:02}'/filename;ck('current_archive:'+filename,archived.is_file() and sha(archived)==sha(O/filename))
 ck('handoff_present',(O/'handoff.md').is_file() and bool((O/'handoff.md').read_text().strip()));ck('decision_memo_present',(O/'decision_memo.md').is_file() and bool((O/'decision_memo.md').read_text().strip()))
except Exception as exc:ck('execution',False,type(exc).__name__+': '+str(exc))
from invoice_verify import verify as verify_invoice
checks.extend(verify_invoice(stage,json.loads(Path('/trusted-state/after.json').read_text()),O))
result={'task_id':'CB-R2-006','stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks,'semantic_review':'independent_review_required'};(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']));print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
