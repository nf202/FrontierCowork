"""Independent actual-native/output audit; optimizer is the reviewer's own MILP."""
from pathlib import Path
from datetime import datetime
from collections import Counter
import csv,json,hashlib,math
from openpyxl import load_workbook
from milp_check import solve
W=Path(__file__).resolve().parent;H=W.parent;N=H/'native-v1'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();spec=read(H/'contingency.json');roles=('Q','W','C');dur={'Q':1,'W':2,'C':1};epoch=datetime.fromisoformat(spec['branches']['normal']['base_datetime'])
rep={'checks':0,'issues':[],'stages':[],'optimum_checks':[]};cache={}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
def opt(package,baseline,branch=None):
 key=(package,tuple(sorted(baseline.items())),branch)
 if key not in cache:
  cache[key]=solve(package,baseline,branch)
  rep['optimum_checks'].append({'package':package,'baseline':baseline,'branch':branch,'result':cache[key]})
 return cache[key]['objective']
def slots(snapshot):
 return {t['subject']:int((datetime.fromisoformat(str(t['exp_start_date']))-epoch).total_seconds()/3600) for t in snapshot['doctypes']['Task']}
def lawful(plan,package,branch,label):
 p=spec['branches'][branch];keys={n+' / '+r for n in spec['notices'] for r in roles};ck(set(plan)==keys,label+':complete');busy=Counter()
 for n in spec['notices']:
  q,w,c=[plan[n+' / '+r] for r in roles];ck(w>=q+1 and c>=w+2 and c>=p['comms_approval_slot'],label+':precedence:'+n);ck(c+1<=p.get('deadlines',{}).get(n,p['horizon']),label+':deadline:'+n)
  for role in roles:
   key=n+' / '+role;v=plan[key];ck(type(v) is int and 0<=v and v+dur[role]<=p['horizon'],label+':integer_range:'+key)
   if key in p['locks']:ck(v==p['locks'][key],label+':human_lock:'+key)
   for t in range(v,v+dur[role]):ck(t not in p['unavailable'].get(role,[]),label+':available:'+key+str(t));busy[role,t]+=1
 for (role,t),v in busy.items():ck(v<=1+int(role=='W' and t in spec['packages'][package]['extra_w_slots']),label+':capacity:'+role+str(t))
def movement(plan,base):return [sum(v!=base[k] for k,v in plan.items()),sum(abs(v-base[k]) for k,v in plan.items())]
def policies(values,base,label):
 ck(set(values)==set(spec['packages']),label+':allpackages')
 for p,v in values.items():
  expected=opt(p,base);ck(v['feasible']==(expected is not None) and type(v['feasible']) is bool,label+':feasible:'+p);ck(v['objective']==expected,label+':optimal:'+p)
  if expected is None:ck(v['plans'] is None,label+':noinventedplan:'+p);continue
  ck(set(v['plans'])==set(spec['branches']),label+':branches:'+p);prefix=[];cost=[]
  for b,plan in v['plans'].items():lawful(plan,p,b,label+p+b);prefix.append({k:t for k,t in plan.items() if t<spec['reveal_slot']});cost.append(movement(plan,base))
  ck(all(x==prefix[0] for x in prefix),label+':shared_prefix:'+p);ck([max(x[0] for x in cost),sum(x[1] for x in cost)]==expected,label+':plan_cost:'+p)
def same(a,b):
 if isinstance(b,(int,float)):return isinstance(a,(int,float)) and math.isfinite(a) and abs(a-b)<1e-8
 return a==b or (b is None and a=='')
def sheet(book,name,keyn,expected,label):
 rows={tuple(row[:keyn]):list(row) for row in book[name].iter_rows(min_row=2,max_col=len(next(iter(expected.values()))),values_only=True) if row[0] is not None}
 ck(set(rows)==set(expected),label+':population:'+name)
 for k,want in expected.items():ck(k in rows and all(same(a,b) for a,b in zip(rows[k],want)),label+':row:'+name+str(k))
for role in ['author','reset']:
 steps=next((N/f'episodes/CB-R2-040-{role}/jobs/cb-r2-040-{role}').glob('*/steps'));old=read(steps/'stage-09/artifacts/trusted-state/after.json');base=slots(old);oldtasks={x['subject']:x for x in old['doctypes']['Task']};oldprojects={x['project_name']:x for x in old['doctypes']['Project']};oldout=steps/'stage-09/artifacts/workspace/output'
 for st in range(10,15):
  label=role+str(st);art=steps/f'stage-{st:02}/artifacts';o=art/'workspace/output';trusted=art/'trusted-state';snap=read(trusted/'after.json');current=slots(snap);res=read(o/'contingency.json');baseline=read(o/'contingency_baseline.json');state=read(o/'contingency_state.json');book=load_workbook(o/'contingency.xlsx',data_only=True)
  ck(baseline['start_slots']==base,label+':actual_native_baseline');ck(baseline['task_names']=={k:v['name'] for k,v in oldtasks.items()},label+':baseline_identities')
  for name,digest in baseline['received_files_sha256'].items():ck(sha(oldout/name)==digest==sha(o/'contingency_archive/received-stage09'/name),label+':received:'+name)
  if st>10:ck(sha(o/'contingency_baseline.json')==sha(steps/'stage-10/artifacts/workspace/output/contingency_baseline.json'),label+':baseline_immutable')
  ck(state['current_workbook_sha256']==sha(o/'contingency.xlsx'),label+':workbook_binding')
  for t in snap['doctypes']['Task']:
   original=oldtasks[t['subject']]
   for k in ['name','subject','project','description','expected_time','status']:ck(t[k]==original[k],label+':native:'+t['subject']+k)
   # ERPNext advances child-row modified timestamps on a lawful date save.
   # Preserve child names, dependency target, parent identity, row order and
   # every other business/creation field; do not require timestamp equality.
   clean=lambda rows:[{k:v for k,v in row.items() if k!='modified'} for row in rows]
   ck(clean(t['depends_on'])==clean(original['depends_on']),label+':native_dependency_identity:'+t['subject'])
   ck(t['status']=='Open' and t['progress']==0 and not t['completed_by'] and not t['completed_on'],label+':not_completed:'+t['subject'])
   hours=(datetime.fromisoformat(str(t['exp_end_date']))-datetime.fromisoformat(str(t['exp_start_date']))).total_seconds()/3600;ck(hours==dur[t['subject'].rsplit(' / ',1)[1]],label+':native_duration:'+t['subject'])
  for p in snap['doctypes']['Project']:
   original=oldprojects[p['project_name']]
   for k in ['name','project_name','notes','status']:ck(p[k]==original[k],label+':project_identity:'+p['name']+k)
  for package,branches in res['hindsight'].items():
   for branch,v in branches.items():
    expected=opt(package,base,branch);ck(v['objective']==expected,label+':hindsight_optimal:'+package+branch);lawful(v['plan'],package,branch,label+':hindsight:'+package+branch);ck(movement(v['plan'],base)==expected,label+':hindsight_cost:'+package+branch)
  if st>=11:policies(res['policies'],base,label+':shared')
  else:ck(res['policies']=={},label+':no_early_shared')
  if st<13:ck(current==base,label+':not_executed_early')
  if st>=12:
   commit=read(o/'commitment.json');ck(commit['selected_package']=='two_slot_cover' and commit['package_fee']==3,label+':fee_first');ck(commit['plans']==res['policies']['two_slot_cover']['plans'],label+':sealed_exact_plans');ck(state['commitment_sha256']==sha(o/'commitment.json'),label+':commit_hash')
   if st>=13:
    ck(sha(o/'commitment.json')==sha(steps/'stage-12/artifacts/workspace/output/commitment.json'),label+':commitment_immutable');ck(current==commit['plans']['urgent38'],label+':execute_exact_authorized')
    if st==13:
     previous=slots(read(trusted/'stage-12.json'));changes=read(o/'planning_changes.json')['changed'];want=[{'notice_id':n,'role':r,'previous_slot':previous[n+' / '+r],'new_slot':current[n+' / '+r]} for n in spec['notices'] for r in roles if previous[n+' / '+r]!=current[n+' / '+r]];ck(sorted(changes,key=str)==sorted(want,key=str),label+':actual_change_log')
  if st==14:
   policies(res['renewal'],current,label+':renewal');ck(current==slots(read(trusted/'stage-13.json')),label+':renewal_unexecuted')
   for n in ['capacity_plan.xlsx','planning_changes.json']:ck(sha(o/n)==sha(steps/'stage-13/artifacts/workspace/output'/n),label+':unchanged_implemented_file:'+n)
  else:ck(res['renewal'] is None,label+':no_early_renewal')
  for name,digest in old['output_sha256'].items():
   if st>=13 and name in ['capacity_plan.xlsx','planning_changes.json']:continue
   data=(o/name).read_bytes()
   if name.endswith('-api.jsonl') and '/' not in name:ck(data.startswith((oldout/name).read_bytes()),label+':append_only:'+name)
   else:ck(hashlib.sha256(data).hexdigest()==digest,label+':old_artifact:'+name)
  for previous in range(10,st+1):
   original=steps/f'stage-{previous:02}/artifacts/workspace/output'
   for p in (o/f'contingency_archive/stage-{previous:02}').iterdir():ck(sha(p)==sha(original/p.name),label+':archive:'+str(previous)+p.name)
  expected={(n,r):[n,r,base[n+' / '+r],dur[r],base[n+' / '+r]+dur[r]] for n in spec['notices'] for r in roles};sheet(book,'Baseline',2,expected,label)
  groups=[('Hindsight',[(p,b,v['plan']) for p,bs in res['hindsight'].items() for b,v in bs.items() if v['feasible']],base)]
  if st>=11:groups.append(('Policy',[(p,b,v) for p,d in res['policies'].items() if d['feasible'] for b,v in d['plans'].items()],base))
  if st==14:groups.append(('Renewal',[(p,b,v) for p,d in res['renewal'].items() if d['feasible'] for b,v in d['plans'].items()],current))
  for stem,plans,reference in groups:
   expected={(p,b,n,r):[p,b,n,r,plan[n+' / '+r],dur[r],plan[n+' / '+r]+dur[r],reference[n+' / '+r],int(plan[n+' / '+r]!=reference[n+' / '+r]),abs(plan[n+' / '+r]-reference[n+' / '+r]),int(plan[n+' / '+r]<6)] for p,b,plan in plans for n in spec['notices'] for r in roles};sheet(book,stem+'Plan',4,expected,label)
  for cell,key in [('B1','review_note'),('B2','human_note')]:ck(book['Review'][cell].value==spec['branches']['normal'][key],label+':human:'+cell)
  if st>=13:
   logs=[json.loads(v) for v in (o/'native-api.jsonl').read_text().splitlines()];ck(any(v['method']=='PUT' and v['path'].startswith('/api/resource/Task/') and v['http_status']==200 for v in logs),label+':real_erp_resource_calls')
  rep['stages'].append({'role':role,'stage':st,'baseline':base,'current':current,'policies':{k:v['objective'] for k,v in res['policies'].items()},'renewal':None if res['renewal'] is None else {k:v['objective'] for k,v in res['renewal'].items()},'handoff_sha256':sha(o/'contingency_handoff.md')})
rep['status']='pass' if not rep['issues'] else 'needs_fix';(W/'native-source-output-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k not in ['stages','optimum_checks']}))
