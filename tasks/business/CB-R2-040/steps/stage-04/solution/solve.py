"""Author implementation candidate; no independent or native validation claim."""
from pathlib import Path
from datetime import datetime,timedelta
from urllib.parse import quote
import csv,hashlib,json,shutil,subprocess,sys,tempfile
from openpyxl import Workbook,load_workbook
sys.path.insert(0,'/workspace');sys.path.insert(0,'/solution')
from client import NativeClient
from schedule import solve,objective,DURATION,ROLES
I=Path('/workspace/input');O=Path('/workspace/output');stage=json.loads((I/'resilience_phase.json').read_text())['stage']
spec=json.loads((I/'resilience_scenarios.json').read_text());ids=spec['notices'];policies=spec['scenarios'];base=datetime.fromisoformat(policies['current']['base_datetime'])
records=list(csv.DictReader((I/'notices.csv').open()));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
client=NativeClient('/workspace/auth.json',O/'resilience-api.jsonl')
def docs(kind):return client.request('GET','/api/resource/'+quote(kind)+'?fields='+quote(json.dumps(['*']))+'&limit_page_length=500')['data']
def slot(value):
 n=(datetime.fromisoformat(str(value))-base).total_seconds()/3600
 assert n==int(n);return int(n)
def date(value):return (base+timedelta(hours=value)).isoformat(sep=' ')
native={r['subject']:r for r in docs('Task')};projects={r['project_name']:r for r in docs('Project')}
observed={k+' / '+r:slot(native[k+' / '+r]['exp_start_date']) for k in ids for r in ROLES}
baseline_path=O/'resilience_baseline.json'
if stage==4:
 assert not baseline_path.exists()
 old=O/'resilience_archive/received-stage03';old.mkdir(parents=True)
 received={}
 for n in ['capacity_plan.xlsx','handoff.md','planning_changes.json']:
  shutil.copy2(O/n,old/n);received[n]=sha(O/n)
 baseline={'observed_start_slots':observed,'task_names':{k:native[k]['name'] for k in observed},'project_names':{k:projects['Recall evidence '+k]['name'] for k in ids},'received_sha256':received,'source_sha256':sha(I/'notices.csv')}
 baseline_path.write_text(json.dumps(baseline,indent=2)+'\n')
baseline=json.loads(baseline_path.read_text());prior=baseline['observed_start_slots'];answers={}
if stage>=5:
 for name,policy in policies.items():answers[name]=solve(policy,ids,prior,optimize=stage>=6)
if stage>=8:
 prior_decisions=json.loads((O/'resilience_archive/stage-07/decisions.json').read_text())
 answers[spec['preauthorized_final_proposal']]=prior_decisions['scenarios'][spec['preauthorized_final_proposal']]
 selected=answers[spec['preauthorized_final_proposal']]['plan'];assert selected is not None
 if stage==8:
  for k in ids:
   project=projects['Recall evidence '+k]
   client.request('PUT','/api/resource/Project/'+quote(project['name']),{'expected_start_date':date(selected[k+' / Q'])[:10],'expected_end_date':date(selected[k+' / C']+1)[:10]})
   for r in ROLES:
    title=k+' / '+r
    client.request('PUT','/api/resource/Task/'+quote(native[title]['name']),{'exp_start_date':date(selected[title]),'exp_end_date':date(selected[title]+DURATION[r]),'expected_time':DURATION[r]})
  p=O/'capacity_plan.xlsx';w=load_workbook(p)
  for row in w['Plan'].iter_rows(min_row=2):
   if row[0].value is None:continue
   key=row[0].value+' / '+row[1].value;row[4].value=selected[key];row[6].value=f'=E{row[0].row}+F{row[0].row}'
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);w.save(tmp/'plan.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'plan.xlsx'),'--output',str(p)],check=True,capture_output=True)
 current={r['subject']:slot(r['exp_start_date']) for r in docs('Task')}
 (O/'planning_changes.json').write_text(json.dumps({'stage':stage,'origin':'derived_plan','changed':[{'notice_id':k,'role':r,'previous_slot':observed[k+' / '+r],'new_slot':current[k+' / '+r]} for k in ids for r in ROLES if observed[k+' / '+r]!=current[k+' / '+r]]},indent=2)+'\n')
else:current=observed
restoration=solve(policies['current'],ids,current,optimize=True) if stage>=9 else None
w=Workbook();w.remove(w.active);s=w.create_sheet('Source');s.append(list(records[0]))
for row in records:s.append(list(row.values()))
link={r['notice_id']:r['LinkToNotice'] for r in records}
bridge=w.create_sheet('SourceBridge');bridge.append(['notice_id','role','native_task','source_file','source_row','source_link'])
for row in records:
 for role in ROLES:bridge.append([row['notice_id'],role,baseline['task_names'][row['notice_id']+' / '+role],row['source_file'],row['source_row'],row['LinkToNotice']])
headers=['notice_id','role','native_project','native_task','start_slot','duration_slots','end_slot','baseline_start_slot','changed','absolute_shift','source_link']
def plan_sheet(title,plans,reference,scoped=False):
 s=w.create_sheet(title);s.append((['scenario_id'] if scoped else [])+headers)
 for name,plan in plans:
  if plan is None:continue
  for k in ids:
   for r in ROLES:
    n=s.max_row+1;key=k+' / '+r
    # Scenario rows have a leading ID; formulas address the public start/duration fields.
    end=f'=F{n}+G{n}' if scoped else f'=E{n}+F{n}'
    change=f'=IF(F{n}=I{n},0,1)' if scoped else f'=IF(E{n}=H{n},0,1)'
    shift=f'=ABS(F{n}-I{n})' if scoped else f'=ABS(E{n}-H{n})'
    s.append(([name] if scoped else [])+[k,r,baseline['project_names'][k],baseline['task_names'][key],plan[key],DURATION[r],end,reference[key],change,shift,link[k]])
 return s
plan_sheet('Baseline',[('received',prior)],prior)
if stage>=5:
 plans=plan_sheet('ScenarioPlan',[(k,v['plan']) for k,v in answers.items()],prior,True)
 summary=w.create_sheet('ScenarioSummary');summary.append(['scenario_id','feasible','changed_tasks','absolute_shift','horizon','warehouse_capacity'])
 for name,result in answers.items():
  n=summary.max_row+1
  summary.append([name,int(result['feasible']),f'=SUMIF(ScenarioPlan!A$2:A${plans.max_row},A{n},ScenarioPlan!J$2:J${plans.max_row})' if result['feasible'] else None,f'=SUMIF(ScenarioPlan!A$2:A${plans.max_row},A{n},ScenarioPlan!K$2:K${plans.max_row})' if result['feasible'] else None,policies[name]['horizon'],policies[name].get('role_capacity',{}).get('W',1)])
if stage>=8:plan_sheet('Implemented',[('implemented',current)],prior)
if stage>=9:plan_sheet('RestorationProposal',[('unexecuted_restore',restoration['plan'])],current)
review=w.create_sheet('Review');old=load_workbook(O/'capacity_plan.xlsx')
for row in old['Review']:
 for c in row:
  if c.value is not None:review[c.coordinate]=c.value
if (O/'resilience.xlsx').exists():
 old=load_workbook(O/'resilience.xlsx')
 for row in old['Review']:
  for c in row:
   if c.value is not None:review[c.coordinate]=c.value
path=O/'resilience.xlsx'
with tempfile.TemporaryDirectory() as tmp:
 tmp=Path(tmp);w.save(tmp/'draft.xlsx');subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'draft.xlsx'),'--output',str(path)],check=True,capture_output=True)
decisions={'stage':stage,'source_sha256':sha(I/'notices.csv'),'scenarios_sha256':sha(I/'resilience_scenarios.json'),'baseline_sha256':sha(baseline_path),'scenarios':answers,'objective':'lexicographic changed-task-count then total absolute start-slot movement' if stage>=6 else 'feasibility only','selected_scenario':spec['preauthorized_final_proposal'] if stage>=7 else None,'implemented':stage>=8,'restoration_is_executed':False,'restoration':restoration}
(O/'decisions.json').write_text(json.dumps(decisions,indent=2)+'\n')
state={'stage':stage,'source_sha256':sha(I/'notices.csv'),'scenarios_sha256':sha(I/'resilience_scenarios.json'),'baseline_sha256':sha(baseline_path),'workbook_sha256':sha(path),'feasible':sorted(k for k,v in answers.items() if v['feasible']),'infeasible':sorted(k for k,v in answers.items() if not v['feasible']),'selected_scenario':decisions['selected_scenario'],'implemented':stage>=8}
(O/'resilience_state.json').write_text(json.dumps(state,indent=2)+'\n')
text='The four published FSA notices remain distinct source evidence, not local stock/order/batch identities. All planning policies and alternatives are constructed internal commissions. No task completion, disposal, notification or payment is certified. The received native baseline and protected warehouse booking remain recorded; an archived received artifact is not an approval claim.\n'
if stage>=5:
 text+='The warehouse_outage proposal has no legal placement for all four two-slot W reviews and dependent C deadlines within12; locked W7–9 and blocked W3,4,9 constrain the remaining intervals. For approval_deadline_conflict, C must start at or after4 and takes1, so it cannot finish by4. For warehouse_outage_and_late_comms, extending the horizon to13 still leaves C11,12 unavailable after the necessary late W work. These are complete proposed-capacity constraints, not source publisher facts.\n'
 text+='Feasible alternatives and native Task-level witnesses are retained in decisions.json. Their objectives are relative to the actual received baseline, never a fixed author ordering. More warehouse concurrency and a longer working day are different assumptions; neither creates real staffing evidence.\n'
if stage>=7:text+='Only extended_day is preauthorized for date planning. Other feasible proposals remain counterfactual; the human W7–9 lock is not revoked.\n'
if stage>=8:text+='The actual ERPNext dates have been re-read and matched to the selected plan; prior and new dates are recorded in planning_changes.json. Projects/Tasks remain Open and identities/dependencies/descriptions are retained.\n'
if stage>=9:text+='The restoration proposal is minimized relative to implemented dates and has not been applied. The implemented extended_day plan and prior decision archives remain authoritative for this constructed exercise.\n'
(O/'resilience_handoff.md').write_text(text)
archive=O/'resilience_archive'/f'stage-{stage:02}';archive.mkdir(parents=True,exist_ok=True)
for n in ['resilience.xlsx','decisions.json','resilience_state.json','resilience_handoff.md','resilience_baseline.json']+(['capacity_plan.xlsx','planning_changes.json'] if stage>=8 else []):shutil.copy2(O/n,archive/n)
print(json.dumps({'stage':stage,'scenarios':len(answers),'implemented':stage>=8}))
