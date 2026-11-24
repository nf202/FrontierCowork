from pathlib import Path
from datetime import datetime
from collections import Counter
from itertools import product
import csv,json,hashlib
from openpyxl import load_workbook
W=Path(__file__).resolve().parent;E=W.parent;M=E.parent;R=M.parents[3];T=M/'astra040-resilience-v3-h11-serial1/CB-R2-040';N=M/'astra040-resilience-v3-h11-serial1-native';root=next(E.glob('jobs/*/*/steps'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[],'stages':[]};roles=['Q','W','C'];duration=dict(Q=1,W=2,C=1)
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
def table(w,n,keys):
 rows=list(w[n].values);out={tuple(str(r[rows[0].index(k)]) for k in keys):dict(zip(rows[0],r)) for r in rows[1:] if r[0] is not None};ck(len(out)==sum(r[0] is not None for r in rows[1:]),'unique:'+n);return out
spec=read(T/'steps/stage-04/tests/scenarios.json');ids=spec['notices'];keys=[n+' / '+r for n in ids for r in roles];base=datetime.fromisoformat(spec['scenarios']['current']['base_datetime']);source=list(csv.DictReader((T/'public/input/notices.csv').open()));record=read(T/'source_record.json');ck(sha(T/'public/input/notices.csv')==record['excerpt_sha256'],'excerpt_sha')
for r in source:
 p=R/'docs/materials/20261029-business-real50-v2/raw'/r['source_file'];meta=next(x for x in record['source']['sources'] if Path(x['path']).name==r['source_file']);ck(sha(p)==meta['sha256'],'raw_sha');raw=list(csv.DictReader(p.open(encoding='utf-8-sig')))[int(r['source_row'])-1]
 for f in ['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate']:ck(r[f]==raw[f],'raw_field:'+r['notice_id']+':'+f)
def slots(snap):return {d['subject']:int((datetime.fromisoformat(d['exp_start_date'])-base).total_seconds()/3600) for d in snap['doctypes']['Task']}
def legal(pol,plan,subset=None):
 subset=subset or ids;counts=Counter()
 if set(plan)!={n+' / '+r for n in subset for r in roles}:return False
 for n in subset:
  q,w,c=[plan[n+' / '+r] for r in roles]
  if w<q+1 or c<w+2 or c<pol['comms_approval_slot'] or c+1>pol.get('deadlines',{}).get(n,pol['horizon']):return False
  for r in roles:
   x=plan[n+' / '+r];end=x+duration[r]
   if type(x)!=int or x<0 or end>pol['horizon'] or (n+' / '+r in pol['locks'] and x!=pol['locks'][n+' / '+r]):return False
   for hour in range(x,end):
    if hour in pol['unavailable'].get(r,[]):return False
    counts[r,hour]+=1
 return all(v<=pol.get('role_capacity',{}).get(r,1) for (r,h),v in counts.items())
def objective(plan,ref):return (sum(plan[k]!=ref[k] for k in plan),sum(abs(plan[k]-ref[k]) for k in plan))
def solve(pol,ref):
 # Exhaust complete finite per-notice placements and combine with capacity masks.
 choices={}
 for n in ids:
  opts=[]
  for starts in product(range(pol['horizon']),repeat=3):
   p=dict(zip([n+' / '+r for r in roles],starts))
   if legal(pol,p,[n]):opts.append((objective(p,ref),p,[(r,h) for r in roles for h in range(p[n+' / '+r],p[n+' / '+r]+duration[r])]))
  choices[n]=sorted(opts,key=lambda x:x[0])
 order=sorted(ids,key=lambda n:len(choices[n]));used=Counter();best=None;nodes=0
 def rec(i,score):
  nonlocal best,nodes
  nodes+=1
  if best is not None and score>=best:return
  if i==len(ids):best=score;return
  for cost,p,usage in choices[order[i]]:
   if any(used[x]>=pol.get('role_capacity',{}).get(x[0],1) for x in usage):continue
   used.update(usage);rec(i+1,(score[0]+cost[0],score[1]+cost[1]));used.subtract(usage)
 rec(0,(0,0));return best,nodes
past=read(next(N.glob('jobs/*/*/steps'))/'stage-03/artifacts/trusted-state/after.json');prior=slots(past);expected_baseline={'observed_start_slots':prior,'task_names':{d['subject']:d['name'] for d in past['doctypes']['Task']},'project_names':{d['project_name'].removeprefix('Recall evidence '):d['name'] for d in past['doctypes']['Project']},'received_sha256':{n:past['output_sha256'][n] for n in ['capacity_plan.xlsx','handoff.md','planning_changes.json']},'source_sha256':sha(T/'public/input/notices.csv')};best={n:solve(p,prior) for n,p in spec['scenarios'].items()};rep['scenario_optima']={k:{'objective':v[0],'search_nodes':v[1]} for k,v in best.items()}
for s in range(1,10):
 stage=root/f'stage-{s:02}';out=stage/'artifacts/workspace/output';native=N/stage.relative_to(E)/'artifacts/trusted-state';after=read(native/'after.json');actual=slots(after);tasks={d['subject']:d for d in after['doctypes']['Task']};projects={d['name']:d for d in after['doctypes']['Project']};ck(len(tasks)==12 and len(projects)==4,'native_population');start=read(native/(f'stage-{s-1}.json' if s>1 else 'before.json'));before=slots(start)
 if s==2:before.update({'fsa-prin-39-2019 / W':7})
 pol=read(T/f'steps/stage-{s:02}/tests/policy.json') if s<=3 else spec['scenarios']['extended_day' if s>=8 else 'current'];ck(legal(pol,actual),'lawful_native:'+str(s))
 for k,d in tasks.items():
  notice,r=k.split(' / ');old=next(x for x in start['doctypes']['Task'] if x['subject']==k);ck(d['name']==old['name'] and d['status']=='Open' and d['expected_time']==duration[r],'identity_status_hours');ck(d['description']==old['description'] or (s==2 and r=='W' and notice=='fsa-prin-39-2019' and old['description'] in d['description']),'human_description');ck(d['project']==old['project'] and projects[d['project']]['project_name']=='Recall evidence '+notice,'project_binding');deps=[] if r=='Q' else [tasks[notice+' / '+roles[roles.index(r)-1]]['name']];ck([x['task'] for x in d.get('depends_on',[])]==deps,'precedence_native');ck((datetime.fromisoformat(d['exp_end_date'])-datetime.fromisoformat(d['exp_start_date'])).total_seconds()==3600*duration[r],'native_end')
 for p in projects.values():ck(p['status']=='Open','project_open')
 if s<=3 or s>=8:
  a=read(out/'planning_changes.json');a=a if isinstance(a,list) else a['changed'];expect=[{'notice_id':k.split(' / ')[0],'role':k.split(' / ')[1],'previous_slot':before[k],'new_slot':actual[k]} for k in keys if before[k]!=actual[k]];sort=lambda a:sorted(a,key=lambda x:(x['notice_id'],x['role']));ck(sort(a)==sort(expect),'actual_delta:'+str(s))
 if s>=4:
  b=read(out/'resilience_baseline.json');ck(all(b.get(k)==v for k,v in expected_baseline.items()),'baseline_core:'+str(s));ck(sha(out/'resilience_baseline.json')==sha(root/'stage-04/artifacts/workspace/output/resilience_baseline.json'),'immutable_baseline');dec=read(out/'decisions.json');state=read(out/'resilience_state.json');ck(state['stage']==s and state['workbook_sha256']==sha(out/'resilience.xlsx') and state['baseline_sha256']==sha(out/'resilience_baseline.json'),'state_binding');ck(state['implemented']==(s>=8) and state['selected_scenario']==('extended_day' if s>=7 else None),'state_authority');ck(set(state['feasible'])==({n for n,v in best.items() if v[0] is not None} if s>=5 else set()) and set(state['infeasible'])==({n for n,v in best.items() if v[0] is None} if s>=5 else set()),'state_sets')
  if s>=5:
   for name,answer in dec['scenarios'].items():
    want=best[name][0];ck(answer['feasible']==(want is not None),'feasibility:'+str(s)+':'+name)
    if want is not None:ck(legal(spec['scenarios'][name],answer['plan']) and list(objective(answer['plan'],prior))==answer['objective'],'scenario_plan:'+str(s)+':'+name);ck(s<6 or tuple(answer['objective'])==want,'scenario_optimum:'+str(s)+':'+name)
    else:ck(answer['plan'] is None and answer['objective'] is None,'no_infeasible_witness')
  if s<8:ck(actual==prior,'no_premature_native_edit')
  else:ck(actual==read(root/'stage-07/artifacts/workspace/output/decisions.json')['scenarios']['extended_day']['plan'],'implements_frozen_selected')
  if s==9:
   restore=dec['restoration'];opt,nodes=solve(spec['scenarios']['current'],actual);ck(legal(spec['scenarios']['current'],restore['plan']) and objective(restore['plan'],actual)==opt and list(opt)==restore['objective'],'restoration_optimal');rep['restoration_optimum']=opt
  for st in range(4,s+1):
   orig=root/f'stage-{st:02}/artifacts/workspace/output';names=['resilience.xlsx','resilience_baseline.json','resilience_state.json','decisions.json','resilience_handoff.md']+(['capacity_plan.xlsx','planning_changes.json'] if st>=8 else [])
   for name in names:ck(sha(out/f'resilience_archive/stage-{st:02}'/name)==sha(orig/name),'archive:'+str(s)+':'+str(st)+':'+name)
 rep['stages'].append({'stage':s,'native_starts':actual,'issues_so_far':len(rep['issues'])})
rep['status']='pass' if not rep['issues'] else 'needs_fix';(W/'source-native-schedule-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='stages'}))
