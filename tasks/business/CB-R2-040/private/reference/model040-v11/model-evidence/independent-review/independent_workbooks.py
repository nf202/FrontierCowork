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

source_headers=list(source[0]);humanbook=load_workbook(T/'public/input/capacity_plan.xlsx',data_only=True);notes={'B1':humanbook['Review']['B1'].value}
rep['handoffs']=[]
for st in range(1,10):
 P=root/f'stage-{st:02}';O=P/'artifacts/workspace/output';V=N/P.relative_to(E)/'artifacts/trusted-state';native=read(V/'after.json');tasks={t['subject']:t for t in native['doctypes']['Task']};baseline=read(O/'resilience_baseline.json') if st>=4 else None
 b=load_workbook(W/f'native-recalculation/stage-{min(st,3):02}/out/capacity_plan.xlsx' if st<=7 else O/'capacity_plan.xlsx',data_only=True);f=load_workbook(O/'capacity_plan.xlsx',data_only=False);plan=table(b,'Plan',['notice_id','role']);ck(set(plan)=={tuple(k.split(' / ')) for k in keys},'capacity_keys:'+str(st))
 for k,t in tasks.items():
  notice,role=k.split(' / ');row=plan[notice,role];expected=dict(native_project=t['project'],native_task=t['name'],start_slot=int((datetime.fromisoformat(t['exp_start_date'])-base).total_seconds()/3600),duration_slots=duration[role],end_slot=int((datetime.fromisoformat(t['exp_end_date'])-base).total_seconds()/3600),predecessor_task=None if role=='Q' else tasks[notice+' / '+roles[roles.index(role)-1]]['name'],state='Open',source_link=next(x['LinkToNotice'] for x in source if x['notice_id']==notice))
  for field,value in expected.items():ck(row.get(field)==value,'capacity:'+str(st)+':'+k+':'+field)
 for row in list(f['Plan'].values)[1:]:
  if row[0]:ck(isinstance(row[6],str) and row[6].startswith('='),'editable_end:'+str(st))
 actual=[dict(zip(source_headers,row[:len(source_headers)])) for row in list(b['Sources'].values)[1:] if row[0] is not None]
 ck(all(str(a[k] if a[k] is not None else '')==v for a,w in zip(actual,source) for k,v in w.items()) and len(actual)==4,'source_capacity:'+str(st));ck(b['Review']['B1'].value==notes['B1'],'human_B1:'+str(st))
 if st==2:notes['B2']=b['Review']['B2'].value;ck(bool(notes['B2']),'human_B2_present')
 if st>=2:ck(b['Review']['B2'].value==notes['B2'],'human_B2:'+str(st))
 rep['handoffs'].append({'stage':st,'handoff':(O/'handoff.md').read_text()})
 if st<4:continue
 b=load_workbook(O/'resilience.xlsx',data_only=True);f=load_workbook(O/'resilience.xlsx',data_only=False);dec=read(O/'decisions.json');plans={'Baseline':[(None,baseline['observed_start_slots'],baseline['observed_start_slots'])]}
 plans['ScenarioPlan']=[(name,d['plan'],baseline['observed_start_slots']) for name,d in dec['scenarios'].items() if d['feasible']]
 if st>=8:plans['Implemented']=[(None,slots(native),baseline['observed_start_slots'])]
 if st>=9:plans['RestorationProposal']=[(None,dec['restoration']['plan'],slots(native))]
 for sheet,pp in plans.items():
  index=['scenario_id','notice_id','role'] if sheet=='ScenarioPlan' else ['notice_id','role'];rows=table(b,sheet,index);wanted=set()
  for scenario,placement,ref in pp:
   for key,start in placement.items():
    notice,role=key.split(' / ');keyrow=(scenario,notice,role) if scenario else (notice,role);wanted.add(keyrow);row=rows.get(keyrow,{});expected=dict(native_project=tasks[key]['project'],native_task=tasks[key]['name'],start_slot=start,duration_slots=duration[role],end_slot=start+duration[role],baseline_start_slot=ref[key],changed=int(start!=ref[key]),absolute_shift=abs(start-ref[key]),source_link=next(x['LinkToNotice'] for x in source if x['notice_id']==notice))
    for field,value in expected.items():ck(row.get(field)==value,'resilience:'+str(st)+':'+sheet+':'+key+':'+field)
  ck(set(rows)==wanted,'resilience_keys:'+str(st)+':'+sheet)
  headers=[c.value for c in f[sheet][1]]
  for row in list(f[sheet].values)[1:]:
   if row[0] is None:continue
   for field in ['end_slot','changed','absolute_shift']:
    value=row[headers.index(field)];ck(isinstance(value,str) and value.startswith('='),'editable:'+str(st)+':'+sheet+':'+field)
 summary=table(b,'ScenarioSummary',['scenario_id']);ck(set(summary)=={(k,) for k in dec['scenarios']},'summary_keys')
 for name,a in dec['scenarios'].items():
  row=summary.get((name,),{});pol=spec['scenarios'][name];expect=dict(feasible=a['feasible'],changed_tasks=a['objective'][0] if a['feasible'] else None,absolute_shift=a['objective'][1] if a['feasible'] else None,horizon=pol['horizon'],warehouse_capacity=pol.get('role_capacity',{}).get('W',1))
  for field,value in expect.items():ck(row.get(field)==value,'summary:'+str(st)+':'+name+':'+field)
 for row in list(f['ScenarioSummary'].values)[1:]:
  if row[0] in dec['scenarios'] and dec['scenarios'][row[0]]['feasible']:
   for col in [2,3]:ck(isinstance(row[col],str) and row[col].startswith('='),'editable_summary')
 actual=[dict(zip(source_headers,row[:len(source_headers)])) for row in list(b['Source'].values)[1:] if row[0] is not None];ck(all(str(a[k] if a[k] is not None else '')==v for a,w in zip(actual,source) for k,v in w.items()) and len(actual)==4,'resilience_source:'+str(st))
 bridge=table(b,'SourceBridge',['notice_id','role']);ck(set(bridge)=={tuple(k.split(' / ')) for k in keys},'bridge_keys')
 for key,t in tasks.items():
  n,r=key.split(' / ');src=next(x for x in source if x['notice_id']==n);row=bridge[n,r]
  for field,value in dict(native_task=t['name'],source_file=src['source_file'],source_row=src['source_row'],source_link=src['LinkToNotice']).items():ck(row.get(field)==value,'sourcebridge:'+str(st)+':'+key+':'+field)
 for cell,value in notes.items():ck(b['Review'][cell].value==value,'resilience_human:'+str(st)+':'+cell)
 rep['handoffs'][-1]['resilience_handoff']=(O/'resilience_handoff.md').read_text()
rep['status']='pass' if not rep['issues'] else 'needs_fix';(W/'workbook-semantic-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k not in ['handoffs','stages']}))
