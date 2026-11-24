"""Evaluate proposals, optimality, preserved history and actual ERP execution."""
from pathlib import Path
from datetime import datetime
import csv,hashlib,json,math,subprocess,tempfile,shutil
from openpyxl import load_workbook
from reference import ROLES,DURATION,legal,optimum,cost
T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
stage=read(T/'phase.json')['stage'];checks=[]
def ck(name,value,detail=None):checks.append({'name':name,'passed':bool(value),'detail':detail})
def eq(a,b):
 if b is None:return a in [None,'']
 if type(b) in [int,float]:
  try:return math.isfinite(float(a)) and abs(float(a)-b)<1e-8
  except (TypeError,ValueError):return False
 return a==b
def recalc(source,target,mutations=None):
 copied=target.with_name(target.stem+'-input.xlsx');shutil.copy2(source,copied)
 cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(copied),'--output',str(target)]
 if mutations is not None:
  path=target.with_suffix('.json');path.write_text(json.dumps(mutations));cmd+=['--mutations',str(path)]
 subprocess.run(cmd,check=True,capture_output=True,timeout=180);return load_workbook(target,data_only=True)
HEAD=['notice_id','role','native_project','native_task','start_slot','duration_slots','end_slot','baseline_start_slot','changed','absolute_shift','source_link']
def table(w,sh,headers,keycols):
 s=w[sh];ck(sh+':headers',[s.cell(1,i+1).value for i in range(len(headers))]==headers);out={}
 for row in s.iter_rows(min_row=2,max_col=len(headers),values_only=True):
  if row[0] is None:continue
  key=tuple(row[:keycols]);ck(sh+':unique:'+str(key),key not in out);out[key]=dict(zip(headers,row))
 return out
try:
 spec=read(T/'scenarios.json');policies=spec['scenarios'];ids=spec['notices'];selected=spec['preauthorized_final_proposal'];base=datetime.fromisoformat(policies['current']['base_datetime']);records=list(csv.DictReader((T/'notices.csv').open()));byid={r['notice_id']:r for r in records}
 ck('source_policy_binding',sha(T/'notices.csv')==spec['source_input_sha256'])
 snap=read(V/'after.json');past=read(V/'stage-3.json');ck('task_identity',snap['task_id']==past['task_id']=='CB-R2-040');ck('no_submitted',not snap.get('unexpected_submitted'))
 def native(snapshot):
  ts=snapshot['doctypes']['Task'];ps=snapshot['doctypes']['Project'];tasks={d['subject']:d for d in ts};projects={d['project_name']:d for d in ps}
  assert len(ts)==len(tasks)==12 and set(tasks)=={k+' / '+r for k in ids for r in ROLES}
  assert len(ps)==len(projects)==4 and set(projects)=={'Recall evidence '+k for k in ids}
  slots={}
  for key,task in tasks.items():
   n=(datetime.fromisoformat(str(task['exp_start_date']))-base).total_seconds()/3600;assert n==int(n);slots[key]=int(n)
  return tasks,projects,slots
 tasks,projects,current=native(snap);oldtasks,oldprojects,prior=native(past)
 baseline=read(O/'resilience_baseline.json')
 expected_baseline={'observed_start_slots':prior,'task_names':{k:d['name'] for k,d in oldtasks.items()},'project_names':{k:oldprojects['Recall evidence '+k]['name'] for k in ids},'received_sha256':{n:past['output_sha256'][n] for n in ['capacity_plan.xlsx','handoff.md','planning_changes.json']},'source_sha256':sha(T/'notices.csv')}
 ck('baseline_from_actual_prior',isinstance(baseline,dict) and all(baseline.get(k)==v for k,v in expected_baseline.items()))
 for n,digest in expected_baseline['received_sha256'].items():ck('received:'+n,sha(O/'resilience_archive/received-stage03'/n)==digest)
 if stage>4:ck('baseline_immutable',sha(O/'resilience_baseline.json')==read(V/'stage-4.json')['output_sha256']['resilience_baseline.json'])
 for k in ids:
  pd=projects['Recall evidence '+k];oldpd=oldprojects['Recall evidence '+k]
  for field in ['name','project_name','status','notes']:ck('project_preserve:'+k+':'+field,pd.get(field)==oldpd.get(field))
  ck('project_open:'+k,pd['status']=='Open')
  for r in ROLES:
   key=k+' / '+r;d=tasks[key];old=oldtasks[key]
   for field in ['name','subject','project','status','description','expected_time']:ck('task_preserve:'+key+':'+field,d.get(field)==old.get(field))
   ck('dependency_preserve:'+key,[(x.get('name'),x.get('task')) for x in d.get('depends_on',[])]==[(x.get('name'),x.get('task')) for x in old.get('depends_on',[])])
   ck('task_open:'+key,d['status']=='Open')
   delta=(datetime.fromisoformat(str(d['exp_end_date']))-datetime.fromisoformat(str(d['exp_start_date']))).total_seconds()/3600
   ck('native_duration:'+key,delta==DURATION[r] and float(d['expected_time'])==DURATION[r])
 if stage<8:
  ck('no_early_execution',current==prior)
  for n,digest in expected_baseline['received_sha256'].items():ck('preserved_current:'+n,sha(O/n)==digest)
  for name,pd in projects.items():
   for field in ['expected_start_date','expected_end_date']:ck('project_no_early_execution:'+name+field,pd.get(field)==oldprojects[name].get(field))
 decisions=read(O/'decisions.json');answers=decisions['scenarios'];ck('scenario_population',set(answers)==(set(policies) if stage>=5 else set()))
 for key,want in {'stage':stage,'source_sha256':sha(T/'notices.csv'),'scenarios_sha256':sha(T/'scenarios.json'),'baseline_sha256':sha(O/'resilience_baseline.json'),'selected_scenario':selected if stage>=7 else None,'implemented':stage>=8,'restoration_is_executed':False}.items():ck('decisions:'+key,decisions.get(key)==want)
 optimums={name:optimum(policy,ids,prior) for name,policy in policies.items()} if stage>=5 else {}
 for name,answer in answers.items():
  best=optimums[name];ck('feasible:'+name,type(answer['feasible']) is bool and answer['feasible']==(best is not None))
  if best is None:ck('infeasible_no_plan:'+name,answer['plan'] is None and answer['objective'] is None)
  else:
   plan=answer['plan'];ck('lawful:'+name,legal(policies[name],ids,plan));actual=cost(plan,prior);ck('objective_actual:'+name,answer['objective']==list(actual))
   if stage>=6:ck('optimal:'+name,actual==best,{'actual':actual,'best':best})
 if stage>=8:
  approved=read(O/'resilience_archive/stage-07/decisions.json')['scenarios'][selected]['plan'];ck('approved_plan_retained',answers[selected]['plan']==approved);ck('native_implemented_selected',current==approved and legal(policies[selected],ids,current))
  for k in ids:
   pd=projects['Recall evidence '+k]
   from datetime import timedelta
   ck('project_dates:'+k,str(pd['expected_start_date'])==(base+timedelta(hours=current[k+' / Q'])).date().isoformat() and str(pd['expected_end_date'])==(base+timedelta(hours=current[k+' / C']+1)).date().isoformat())
  previous=native(read(V/f'stage-{stage-1}.json'))[2];change=read(O/'planning_changes.json');reported=change if isinstance(change,list) else change.get('changed') if isinstance(change,dict) else None;expected=[{'notice_id':k,'role':r,'previous_slot':previous[k+' / '+r],'new_slot':current[k+' / '+r]} for k in ids for r in ROLES if previous[k+' / '+r]!=current[k+' / '+r]]
  fields=['notice_id','role','previous_slot','new_slot']
  shape=isinstance(reported,list) and all(isinstance(d,dict) and all(k in d for k in fields) and isinstance(d['notice_id'],str) and isinstance(d['role'],str) and all(type(d[k]) in [int,float] and math.isfinite(d[k]) and d[k]==int(d[k]) for k in ['previous_slot','new_slot']) for d in reported)
  normalized=[{k:d[k] for k in fields} for d in reported] if shape else None
  keys=[(d['notice_id'],d['role']) for d in reported] if shape else []
  stage_consistent=not isinstance(change,dict) or 'stage' not in change or (type(change['stage']) is int and change['stage']==stage)
  ck('complete_actual_delta',shape and len(keys)==len(set(keys)) and stage_consistent and sorted(normalized,key=lambda d:(d['notice_id'],d['role']))==sorted(expected,key=lambda d:(d['notice_id'],d['role'])))
 if stage>=9:
  restore=decisions['restoration'];best=optimum(policies['current'],ids,current);ck('restore_feasible',restore['feasible'] is True and legal(policies['current'],ids,restore['plan']));ck('restore_optimal',cost(restore['plan'],current)==best and restore['objective']==list(best))
 else:ck('no_early_restoration',decisions.get('restoration') is None)
 state=read(O/'resilience_state.json');expected_state={'stage':stage,'source_sha256':sha(T/'notices.csv'),'scenarios_sha256':sha(T/'scenarios.json'),'baseline_sha256':sha(O/'resilience_baseline.json'),'workbook_sha256':sha(O/'resilience.xlsx'),'feasible':sorted(k for k,v in optimums.items() if v is not None),'infeasible':sorted(k for k,v in optimums.items() if v is None),'selected_scenario':selected if stage>=7 else None,'implemented':stage>=8}
 state_ok=isinstance(state,dict)
 for key,wanted in expected_state.items():
  value=state.get(key) if isinstance(state,dict) else None
  if key in ['feasible','infeasible']:
   same=isinstance(value,list) and all(isinstance(v,str) for v in value) and len(value)==len(set(value)) and set(value)==set(wanted)
  else:same=type(value) is type(wanted) and value==wanted
  state_ok=state_ok and same
 ck('state',state_ok)
 for s in range(4,stage+1):
  snapshot=read(V/f'stage-{s}.json')
  for name in ['resilience.xlsx','decisions.json','resilience_state.json','resilience_handoff.md','resilience_baseline.json']+(['capacity_plan.xlsx','planning_changes.json'] if s>=8 else []):ck('archive:'+str(s)+':'+name,sha(O/f'resilience_archive/stage-{s:02}'/name)==snapshot['output_sha256'][name])
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);w=recalc(O/'resilience.xlsx',td/'base.xlsx');source=list(w['Source'].values);ck('source_headers',list(source[0])[:len(records[0])]==list(records[0]));ck('source_rows',len(source)==5 and all(list(row)[:len(r)]==list(r.values()) for row,r in zip(source[1:],records)))
  bridge=table(w,'SourceBridge',['notice_id','role','native_task','source_file','source_row','source_link'],2);ck('bridge_population',set(bridge)=={(k,r) for k in ids for r in ROLES})
  for (k,r),d in bridge.items():ck('bridge:'+k+r,d=={'notice_id':k,'role':r,'native_task':tasks[k+' / '+r]['name'],'source_file':byid[k]['source_file'],'source_row':byid[k]['source_row'],'source_link':byid[k]['LinkToNotice']})
  views={'Baseline':([(None,prior)],prior,False)}
  if stage>=5:views['ScenarioPlan']=([(k,v['plan']) for k,v in answers.items() if v['feasible']],prior,True)
  if stage>=8:views['Implemented']=([(None,current)],prior,False)
  if stage>=9:views['RestorationProposal']=([(None,decisions['restoration']['plan'])],current,False)
  for sh,(plans,reference,scoped) in views.items():
   rows=table(w,sh,(['scenario_id'] if scoped else [])+HEAD,3 if scoped else 2);expected={}
   for scenario,plan in plans:
    for k in ids:
     for r in ROLES:
      key=((scenario,) if scoped else ())+(k,r);name=k+' / '+r;start=plan[name];old=reference[name]
      expected[key]=dict(zip((['scenario_id'] if scoped else [])+HEAD,([scenario] if scoped else [])+[k,r,projects['Recall evidence '+k]['name'],tasks[name]['name'],start,DURATION[r],start+DURATION[r],old,int(start!=old),abs(start-old),byid[k]['LinkToNotice']]))
   ck('plan_population:'+sh,set(rows)==set(expected))
   for key,want in expected.items():ck('plan:'+sh+str(key),all(eq(rows.get(key,{}).get(f),v) for f,v in want.items()))
  def derived(book,label,check_expected=True):
   for sh,(_,_,scoped) in views.items():
    offset=1 if scoped else 0
    for row in book[sh].iter_rows(min_row=2):
     if row[0].value is None:continue
     values=[c.value for c in row];start,duration,end,old,changed,shift=values[4+offset:10+offset]
     ck(label+':formulas:'+sh+str(row[0].row),eq(end,start+duration) and eq(changed,int(start!=old)) and eq(shift,abs(start-old)))
   if stage>=5:
    summary=table(book,'ScenarioSummary',['scenario_id','feasible','changed_tasks','absolute_shift','horizon','warehouse_capacity'],1);ck(label+':summary_population',set(summary)=={(n,) for n in policies})
    planrows=table(book,'ScenarioPlan',['scenario_id']+HEAD,3)
    for name,ans in answers.items():
     row=summary.get((name,),{});parts=[d for key,d in planrows.items() if key[0]==name];actuals=[sum(d['changed'] for d in parts),sum(d['absolute_shift'] for d in parts)] if ans['feasible'] else [None,None]
     ck(label+':summary:'+name,eq(row.get('changed_tasks'),actuals[0]) and eq(row.get('absolute_shift'),actuals[1]) and row.get('feasible')==int(ans['feasible']) and row.get('horizon')==policies[name]['horizon'] and row.get('warehouse_capacity')==policies[name].get('role_capacity',{}).get('W',1))
  derived(w,'base')
  for kind in ['start_equal','start_shift','duration_shift']:
   mutations=[]
   for sh,(_,_,scoped) in views.items():
    offset=int(scoped)
    for row in w[sh].iter_rows(min_row=2):
     if row[0].value is None:continue
     i=row[0].row
     col=5+offset if kind!='duration_shift' else 6+offset
     value=w[sh].cell(i,8+offset).value+(1 if kind=='start_shift' else 0) if kind!='duration_shift' else w[sh].cell(i,6+offset).value+1
     mutations.append({'sheet':sh,'cell':w[sh].cell(i,col).coordinate,'value':value})
   probe=recalc(td/'base.xlsx',td/(kind+'.xlsx'),mutations);derived(probe,kind)
  for cell,key in [('B1','review_note'),('B2','human_note')]:ck('human_note:'+cell,w['Review'][cell].value==policies['current'][key])
  capacity=recalc(O/'capacity_plan.xlsx',td/'capacity.xlsx');rows=table(capacity,'Plan',['notice_id','role','native_project','native_task','start_slot','duration_slots','end_slot','predecessor_task','state','source_link'],2);ck('capacity_population',set(rows)=={(k,r) for k in ids for r in ROLES})
  for (k,r),row in rows.items():
   key=k+' / '+r;prev=None if r=='Q' else tasks[k+' / '+('Q' if r=='W' else 'W')]['name'];want=[k,r,projects['Recall evidence '+k]['name'],tasks[key]['name'],current[key],DURATION[r],current[key]+DURATION[r],prev,'Open',byid[k]['LinkToNotice']]
   ck('capacity_native:'+key,all(eq(row[h],v) for h,v in zip(row,want)))
  for cell,key in [('B1','review_note'),('B2','human_note')]:ck('capacity_human:'+cell,capacity['Review'][cell].value==policies['current'][key])
  for label,column in [('start',5),('duration',6)]:
   mutations=[{'sheet':'Plan','cell':capacity['Plan'].cell(i,column).coordinate,'value':capacity['Plan'].cell(i,column).value+1} for i in range(2,capacity['Plan'].max_row+1) if capacity['Plan'].cell(i,1).value is not None]
   probe=recalc(td/'capacity.xlsx',td/('capacity-'+label+'.xlsx'),mutations)
   for row in probe['Plan'].iter_rows(min_row=2):
    if row[0].value is not None:ck('capacity_formula:'+label+str(row[0].row),eq(row[6].value,row[4].value+row[5].value))
  capsource=list(capacity['Sources'].values);ck('capacity_source',len(capsource)==5 and list(capsource[0])==list(records[0]) and all(list(a)==list(b.values()) for a,b in zip(capsource[1:],records)))
 ck('handoff_present',bool((O/'resilience_handoff.md').read_text().strip()))
except Exception as e:ck('execution',False,type(e).__name__+': '+str(e)[:800])
result={'task_id':'CB-R2-040','stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),'checks':checks,'semantic_review':'non_author_required'}
(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']));print(json.dumps({'stage':stage,'reward':result['reward'],'checks':len(checks),'failed':[c for c in checks if not c['passed']][:15]}))
