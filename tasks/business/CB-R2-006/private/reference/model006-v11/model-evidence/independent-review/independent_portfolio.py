"""Independent exhaustive portfolio certificate and native lineage audit from public inputs."""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal as D,ROUND_HALF_UP,ROUND_FLOOR
from itertools import combinations
import csv,json,hashlib,math
from openpyxl import load_workbook
W=Path(__file__).resolve().parent;E=W.parent;H=E.parent;T=H/'astra006-lineage-v4-h11-serial1/CB-R2-006';N=H/'astra006-lineage-v4-h11-serial1-native';root=next(E.glob('jobs/*/*/steps'));read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();commission=read(T/'public/input/commission.json');ids=commission['customer_ids'];columns=commission['source_columns'];rep={'checks':0,'issues':[],'stages':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
def near(a,b):
 if isinstance(b,(D,int,float)):
  try:return abs(D(str(a))-D(str(b)))<D('.000001')
  except:return False
 return a==b
def fields(actual,expected,label):
 for k,v in expected.items():ck(near(actual.get(k),v),label+':'+k)
def tab(w,s,key):
 rows=list(w[s].values);return {str(r[rows[0].index(key)]):dict(zip(rows[0],r)) for r in rows[1:] if r[0] is not None}
first={};history={};native_history={};basis_by={}
for stage in range(1,6):
 inp=T/f'steps/stage-{stage:02}/workdir';source=list(csv.DictReader((inp/'source.csv').open()));policy=read(inp/'current.json');receipts=read(inp/'execution.json')['receipts'];done={x['job_key']:x for x in receipts};spent_a=sum(x['hours'] for x in receipts if x['kind']=='analysis');spent_q=sum(x['hours'] for x in receipts if x['kind']=='qa');groups=defaultdict(list)
 for r in source:groups[r['CustomerID']].append(r)
 basis={};revision={}
 for cid in ids:
  rows=sorted(groups[cid],key=lambda r:int(r['source_row']));values=[D(r['Quantity'])*D(r['UnitPrice']) for r in rows];pos=sum((max(v,0) for v in values),D(0));neg=sum((min(v,0) for v in values),D(0));net=pos+neg;fp=hashlib.sha256(json.dumps([[str(r[k]) for k in columns] for r in rows],ensure_ascii=False,separators=(',',':')).encode()).hexdigest();n=len(rows);a=1+math.ceil(n/40) if n else 0;q=1+int(neg<0) if n else 0;value=int((abs(neg)*100).to_integral_value(rounding=ROUND_HALF_UP))+int((max(net,0)*10).to_integral_value(rounding=ROUND_FLOOR));basis[cid]={'n':n,'pos':pos,'neg':neg,'net':net,'fingerprint':fp,'a':a,'q':q,'value':value};first.setdefault(cid,fp);revision[cid]='r1' if fp==first[cid] else 'r2'
 basis_by[stage]=basis;forced={c for c in ids if f'{c}/{revision[c]}/qa' in done};eligible=[c for c in ids if basis[c]['n'] and c not in policy['holds'] and c not in forced];need={c:(0 if f'{c}/{revision[c]}/analysis' in done else basis[c]['a'],0 if f'{c}/{revision[c]}/qa' in done else basis[c]['q']) for c in ids}
 def enumerate_plans(cap):
  plans=[]
  for k in range(len(eligible)+1):
   for comb in combinations(eligible,k):
    selected=sorted(forced|set(comb));aa=spent_a+sum(need[c][0] for c in selected);qq=spent_q+sum(need[c][1] for c in selected);cost=45*aa+65*qq;value=sum(basis[c]['value'] for c in selected)
    if aa<=cap['analyst_hours'] and qq<=cap['qa_hours'] and cost<=cap['budget_gbp']:plans.append({'selected':selected,'analyst_hours':aa,'qa_hours':qq,'cost_gbp':cost,'value':value})
  return sorted(plans,key=lambda p:(-p['value'],p['cost_gbp'],p['analyst_hours']+p['qa_hours'],p['selected']))
 plans=enumerate_plans(policy['capacity']);best=plans[0];out=root/f'stage-{stage:02}/artifacts/workspace/output';snap=read(N/out.parents[1].relative_to(E)/'trusted-state/after.json');allocation=read(out/'allocation.json');fields(allocation,{'stage':stage,'source_rows':len(source),'source_fingerprints':{c:basis[c]['fingerprint'] for c in ids},'revisions':revision,'capacity':policy['capacity'],'holds':policy['holds'],'selected':best['selected'],'total_analyst_hours':best['analyst_hours'],'total_qa_hours':best['qa_hours'],'total_cost_gbp':best['cost_gbp'],'priority_score':best['value'],'spent_analyst_hours':spent_a,'spent_qa_hours':spent_q,'approved_option':policy['approved_option']},'allocation'+str(stage))
 options={opt['id']:enumerate_plans(opt['capacity'])[0] for opt in policy['options']};ck(allocation['options']==options,'options_exact'+str(stage))
 cert=list(csv.DictReader((out/'portfolio_options.csv').open()));actual={tuple(json.loads(x['selected'])):x for x in cert};ck(len(actual)==len(cert)==len(plans),'complete_certificate')
 for p in plans:
  row=actual[tuple(p['selected'])];fields(row,{k:v for k,v in p.items() if k!='selected'},'feasible_certificate')
 w=load_workbook(out/'reconciliation.xlsx',data_only=True);sourcebook=tab(w,'Source','source_row');ck(set(sourcebook)=={r['source_row'] for r in source},'exact_source_population');accounts=tab(w,'Accounts','customer_id')
 for r in source:
  fields(sourcebook[r['source_row']],{k:D(r[k]) if k in ['Quantity','UnitPrice'] else r[k] for k in columns}|{'signed_gbp':D(r['Quantity'])*D(r['UnitPrice'])},'source')
 for c,b in basis.items():fields(accounts[c],{'line_count':b['n'],'positive_gbp':b['pos'],'negative_gbp':b['neg'],'net_gbp':b['net'],'analyst_hours':b['a'],'qa_hours':b['q'],'priority_value':b['value'],'source_fingerprint':b['fingerprint'],'revision':revision[c]},'account')
 bh=read(out/'basis-history.json');ck(set(bh)=={str(i) for i in range(1,stage+1)},'history_keys')
 for st,bas in basis_by.items():
  for c,b in bas.items():fields(bh[str(st)][c],b,'basis_history')
 pw=load_workbook(out/'resource_plan.xlsx',data_only=True);port=tab(pw,'Portfolio','customer_id');tasktable=tab(pw,'HistoricalTasks','job_key');tasks={x['subject'].removeprefix(commission['prefix']+' '):x for x in snap['doctypes']['Task']};project=next(x for x in snap['doctypes']['Project'] if x['project_name']==commission['project_name']);ck(set(tasks)==set(tasktable),'tasktable_all');expected_jobs=set(native_history)
 for c in ids:
  if basis[c]['n']:expected_jobs|={f'{c}/{revision[c]}/analysis',f'{c}/{revision[c]}/qa'}
 ck(set(tasks)==expected_jobs,'native_task_population')
 for key,task in tasks.items():
  cid,rev,kind=key.split('/');current=rev==revision[cid];status='Completed' if key in done else 'Cancelled' if not current else 'Working' if cid in best['selected'] else 'Pending Review';hours=basis[cid]['a' if kind=='analysis' else 'q'] if current else native_history[key]['expected_time'];dependencies=[]
  if kind=='qa':dependencies.append(tasks[f'{cid}/{rev}/analysis']['name'])
  prev=f'{cid}/r1/{kind}'
  if rev=='r2' and prev in done:dependencies.append(tasks[prev]['name'])
  fields(task,{'status':status,'expected_time':hours,'project':project['name'],'company':snap['initial']['company']},'task'+key);ck(sorted(x['task'] for x in task['depends_on'])==sorted(dependencies),'native_dependencies'+key);fields(tasktable[key],{'native_task':task['name'],'status':status,'expected_hours':hours},'tasktable');ck(sorted(json.loads(tasktable[key]['depends_on']))==sorted(dependencies),'history_deps')
  if key in native_history:
   old=native_history[key];ck(task['name']==old['name'],'identity_retained');ck((old.get('description') or '') in (task.get('description') or ''),'human_notes_preserved')
  if key in done:ck(done[key]['owner_note'] in task['description'],'receipt_in_native')
 for c in ids:
  fields(port[c],{'revision':revision[c],'selected':int(c in best['selected']),'new_analyst_hours':need[c][0],'new_qa_hours':need[c][1],'value':basis[c]['value'],'new_cost_gbp':(45*need[c][0]+65*need[c][1]) if c in best['selected'] else 0,'eligible':int(bool(basis[c]['n']) and c not in policy['holds'])},'portfolio')
  for kind,col in [('analysis','native_analysis'),('qa','native_qa')]:ck((port[c][col] or '')==(tasks[f'{c}/{revision[c]}/{kind}']['name'] if f'{c}/{revision[c]}/{kind}' in tasks else ''),'portnative')
 for st in range(1,stage+1):
  past=snap if st==stage else read(N/out.parents[1].relative_to(E)/f'trusted-state/stage-{st}.json')
  for name in ['reconciliation.xlsx','resource_plan.xlsx','allocation.json','decision_memo.md']:ck(sha(out/'archive'/f'stage-{st:02}'/name)==past['output_sha256'][name],'archive_exact')
 native_history=tasks;rep['stages'].append({'stage':stage,'source_rows':len(source),'feasible_subsets':len(plans),'optimum':best,'options':options,'native_tasks':len(tasks)})
rep['status']='pass' if not rep['issues'] else 'needs_fix';(W/'portfolio-reference-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='stages'}))
