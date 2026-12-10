"""Feasibility predicates over trusted ERP state; accepts all valid schedules."""
import csv,json,datetime,math,subprocess,tempfile,shutil
from pathlib import Path
from collections import Counter
from openpyxl import load_workbook
T=Path('/tests');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True);policy=json.loads((T/'policy.json').read_text());rows=list(csv.DictReader((T/'notices.csv').open()));checks=[]
def ck(name,passed,detail=None):checks.append({'id':name,'passed':bool(passed),'detail':detail})
def eq(x,y):
 if x in [None,''] and y in [None,'']:return True
 return x==y
try:
 snapshot=json.loads(Path('/trusted-state/after.json').read_text());initial=snapshot['initial'];base=datetime.datetime.fromisoformat(policy['base_datetime']);ids=[r['notice_id'] for r in rows];duration={'Q':1,'W':2,'C':1};tasks=snapshot['doctypes'].get('Task',[]);projects=snapshot['doctypes'].get('Project',[]);bytitle={d['subject']:d for d in tasks};byproject={d['project_name']:d for d in projects};expected={k+' / '+r for k in ids for r in duration};ck('exact_task_identity',len(tasks)==12 and set(bytitle)==expected);ck('exact_projects',len(projects)==4 and set(byproject)=={'Recall evidence '+k for k in ids});ck('no_submitted_actions',not snapshot.get('unexpected_submitted'));schedule={};occupied={r:Counter() for r in duration}
 def slot(value):
  n=(datetime.datetime.fromisoformat(str(value))-base).total_seconds()/3600
  assert n==int(n),'nonintegral work slot';return int(n)
 for ordinal,k in enumerate(ids):
  project=byproject['Recall evidence '+k];ck('project_open_'+k,project.get('status')=='Open');ck('project_identity_'+k,project['name']==initial['records']['project_'+str(ordinal)]['name']);ck('project_seed_note_'+k,policy['project_note'] in (project.get('notes') or ''))
  for r,d in duration.items():
   name=k+' / '+r;task=bytitle[name];start=slot(task['exp_start_date']);end=slot(task['exp_end_date']);schedule[name]=start;ck('task_identity_'+name,task['name']==initial['records']['task_'+str(ordinal)+'_'+r]['name']);ck('native_fields_'+name,task['project']==project['name'] and task.get('status')=='Open' and float(task.get('expected_time',0))==d and end-start==d and 0<=start<end<=policy['horizon']);ck('task_seed_note_'+name,policy['seed_note'] in (task.get('description') or ''));occupied[r].update(range(start,end));parent=None if r=='Q' else bytitle[k+' / '+('Q' if r=='W' else 'W')]['name'];deps=[x['task'] for x in task.get('depends_on',[])];ck('native_dependency_'+name,deps==([parent] if parent else []))
  ck('project_date_range_'+k,str(project.get('expected_start_date'))==(base+datetime.timedelta(hours=schedule[k+' / Q'])).date().isoformat() and str(project.get('expected_end_date'))==(base+datetime.timedelta(hours=schedule[k+' / C']+1)).date().isoformat());ck('precedence_'+k,schedule[k+' / W']>=schedule[k+' / Q']+1 and schedule[k+' / C']>=schedule[k+' / W']+2);ck('approval_'+k,schedule[k+' / C']>=policy['comms_approval_slot']);ck('deadline_'+k,schedule[k+' / C']+1<=policy['deadlines'].get(k,policy['horizon']))
 for r,count in occupied.items():ck('capacity_'+r,all(v<=1 for v in count.values()));ck('availability_'+r,not set(count)&set(policy['unavailable'].get(r,[])))
 for name,start in policy.get('locks',{}).items():ck('human_lock_'+name,schedule[name]==start and policy['human_note'] in (bytitle[name].get('description') or ''))
 source=Path('/workspace/output/capacity_plan.xlsx')
 with tempfile.TemporaryDirectory() as temp:
  copied=Path(temp)/'submitted.xlsx';shutil.copy2(source,copied);source=copied;native=Path(temp)/'native.xlsx';p=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(source),'--output',str(native)],capture_output=True,text=True,timeout=180);ck('native_calc_open',p.returncode==0);w=load_workbook(native,data_only=True)
  headers=['notice_id','role','native_project','native_task','start_slot','duration_slots','end_slot','predecessor_task','state','source_link'];ck('plan_headers',[w['Plan'].cell(1,i).value for i in range(1,11)]==headers);values=[r for r in w['Plan'].iter_rows(min_row=2,values_only=True) if r[0] is not None];actual={(r[0],r[1]):r for r in values};ck('workbook_unique',len(values)==12 and len(actual)==12)
  for k in ids:
   for role,d in duration.items():
    r=actual[k,role];name=k+' / '+role;prev=None if role=='Q' else bytitle[k+' / '+('Q' if role=='W' else 'W')]['name'];wanted=[k,role,byproject['Recall evidence '+k]['name'],bytitle[name]['name'],schedule[name],d,schedule[name]+d,prev,'Open',next(x['LinkToNotice'] for x in rows if x['notice_id']==k)];ck('workbook_native_match_'+name,all(eq(a,b) for a,b in zip(r,wanted)))
  source_values=list(w['Sources'].values);ck('source_headers',list(source_values[0])==list(rows[0]));ck('source_facts',len(source_values)==5 and all(all(eq(a,b) for a,b in zip(got,list(want.values()))) for got,want in zip(source_values[1:],rows)));ck('review_note',w['Review']['B1'].value==policy['review_note'])
  if policy['stage']>=2:ck('human_workbook_note',w['Review']['B2'].value==policy['human_note'])
  mutations=[{'sheet':'Plan','cell':f'E{i}','value':w['Plan'].cell(i,5).value+1} for i in range(2,14)];mp=Path(temp)/'mutations.json';mp.write_text(json.dumps(mutations));dest=Path(temp)/'probe.xlsx';p=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(native),'--output',str(dest),'--mutations',str(mp)],capture_output=True,text=True,timeout=180);ck('formula_probe_native',p.returncode==0);pw=load_workbook(dest,data_only=True);ck('editable_plan_all_rows',all(pw['Plan'].cell(i,7).value==pw['Plan'].cell(i,5).value+pw['Plan'].cell(i,6).value for i in range(2,14)))
  ck('handoff_present',bool(Path('/workspace/output/handoff.md').read_text().strip()))
  try:
   from change_records import check_change_records
   change=json.loads(Path('/workspace/output/planning_changes.json').read_text())
   prior_path=Path('/trusted-state/before.json') if policy['stage']==1 else Path('/trusted-state/stage-'+str(policy['stage']-1)+'.json')
   ck('change_record_checkpoint_available',prior_path.is_file())
   if prior_path.is_file():
    previous=json.loads(prior_path.read_text());checks.extend(check_change_records(change,policy,schedule,previous))
  except Exception as exc:ck('change_record_shape',False,type(exc).__name__+': '+str(exc)[:300])
except Exception as e:ck('execution',False,type(e).__name__+': '+str(e)[:600])
r={'task_id':'CB-R2-040','stage':policy['stage'],'strict_pass':all(c['passed'] for c in checks) and bool(checks),'checks':checks,'semantic_handoff_and_minimal_change_review':'independent_required; no global optimality claimed'};(L/'evaluation.json').write_text(json.dumps(r,indent=2));(L/'reward.txt').write_text(str(int(r['strict_pass'])));print(json.dumps({'stage':r['stage'],'strict_pass':r['strict_pass'],'failed':[x['id'] for x in checks if not x['passed']][:15]}))
