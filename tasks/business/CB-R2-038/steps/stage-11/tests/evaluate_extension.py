"""Trusted lifecycle assertions. Native snapshots, preserved history and editable artifacts."""
import json,csv,subprocess,tempfile
from pathlib import Path
from openpyxl import load_workbook
T=Path('/tests');spec=json.loads((T/'stage.json').read_text());s=spec['stage'];D=spec['operations'];source_rows={r['notice_id']:r for r in csv.DictReader((T/'expected.csv').open())};O=Path('/workspace/output');L=Path('/logs/verifier');result=json.loads((L/'evaluation.json').read_text());checks=result['checks'];state=json.loads(Path('/trusted-state/after.json').read_text())
def ck(name,ok):checks.append({'name':'ops:'+name,'passed':bool(ok)})
def same(a,b):
 if a in [None,''] and b in [None,'']:return True
 try:return abs(float(a)-float(b))<1e-8
 except (ValueError,TypeError):return str(a)==str(b)
def same_date(a,b):
 # Calendar-day deadlines accept ISO dates or an equivalent midnight value.
 # No coercion applies to IDs, money, hours or the other workbook columns.
 from datetime import date,datetime,time
 def normalize(value):
  if isinstance(value,datetime):
   return value.date() if value.tzinfo is None and value.time()==time() else None
  if isinstance(value,date):return value
  if not isinstance(value,str):return None
  try:
   if len(value)==10:return date.fromisoformat(value)
   if len(value)>10 and value[10] in [' ','T']:
    parsed=datetime.fromisoformat(value)
    return parsed.date() if parsed.tzinfo is None and parsed.time()==time() else None
  except ValueError:pass
  return None
 first,second=normalize(a),normalize(b)
 return first is not None and first==second
if s>=2:
 try:
  tasks=[r for r in state['doctypes']['Task'] if not r['subject'].startswith('B38 archive ')];by={r['subject']:r for r in tasks};expected=D['expected_tasks'];tm={};pm={r['project_name']:r for r in state['doctypes']['Project']};td=state['doctypes']['ToDo'];prior=json.loads(Path(f'/trusted-state/stage-{s-1}.json').read_text())
  ordinary=['B38 operations reconcile_directory','B38 operations handoff_directory'] if s>=6 else []
  ck('exact_task_population',len(tasks)==len(expected)+len(ordinary) and set(by)=={'B38 review '+k for k in expected}|set(ordinary))
  for key,e in expected.items():
   r=by.get('B38 review '+key,{});tm[key]=r;project=pm.get('Recall dossier '+e['family'],{});ck(key+':native_project',bool(r) and r.get('project')==project.get('name'));ck(key+':status',r.get('status')==e['status']);ck(key+':hours',same(r.get('expected_time'),e['hours']));ck(key+':due',str(r.get('exp_end_date',''))[:10]==e['deadline']);ck(key+':start_date',str(r.get('exp_start_date',''))[:10]==e['deadline']);ck(key+':source_link',source_rows[e['notice']]['LinkToNotice'] in (r.get('description') or ''));ck(key+':no_self_dependency',r.get('name') not in {x['task'] for x in r.get('depends_on',[])})
   deps={by.get('B38 review '+p,{}).get('name') for p in e['parents']}
   if e['phase']=='handoff' and s>=6:deps.add(by.get(ordinary[-1],{}).get('name'))
   ck(key+':native_dependencies',{x['task'] for x in r.get('depends_on',[])}==deps)
   dispatch=[x for x in td if x.get('reference_type')=='Task' and x.get('reference_name')==r.get('name') and x['status']=='Open']
   ck(key+':actual_assignment',len(dispatch)==int(e['status']=='Open') and (not dispatch or (dispatch[0]['allocated_to']==e['owner'] and str(dispatch[0].get('date',''))[:10]==e['deadline'])))
   if key in D['confirmations']:ck(key+':human_note',D['confirmation_note'] in (r.get('description') or ''))
  now_by_name={r['name']:r for r in tasks}
  for p in [x for x in prior['doctypes']['Task'] if not x['subject'].startswith('B38 archive ')]:
   r=now_by_name.get(p['name'],{});ck(p['name']+':historical_identity',bool(r) and r.get('subject')==p['subject'] and (p.get('description') or '') in (r.get('description') or ''))
   if p['status']=='Completed':ck(p['name']+':completed_not_rewritten',all(same(r.get(f),p.get(f)) for f in ['status','project','expected_time','exp_start_date','exp_end_date']))
  before_td={x['name']:x for x in prior['doctypes'].get('ToDo',[])};after_td={x['name']:x for x in td}
  ck('assignment_history_retained',all(k in after_td and all(same(after_td[k].get(f),v.get(f)) for f in ['reference_type','reference_name','allocated_to']) for k,v in before_td.items()))
  if s>=6:
   directory_projects=[p for p in state['doctypes']['Project'] if p.get('project_name')=='Internal escalation-directory review']
   ck('directory_project_unique',len(directory_projects)==1)
   ck('directory_project_open',len(directory_projects)==1 and directory_projects[0].get('status')=='Open')
   for idx,subject in enumerate(ordinary):
    r=by.get(subject,{});ck(subject+':hours',same(r.get('expected_time'),1));ck(subject+':start_date',str(r.get('exp_start_date',''))[:10]==D['operation_date']);ck(subject+':end_date',str(r.get('exp_end_date',''))[:10]==D['operation_date']);ck(subject+':complete',r.get('status')=='Completed');ck(subject+':separate_project',r.get('project')==pm.get('Internal escalation-directory review',{}).get('name'));ck(subject+':dependency',{x['task'] for x in r.get('depends_on',[])}==({by[ordinary[0]]['name']} if idx else set()))
   dw=load_workbook(O/'directory.xlsx',data_only=True);actual={r[0]:list(r) for r in dw['Directory'].iter_rows(min_row=2,values_only=True) if r[0]};ck('directory_resolved_materials',actual==D['expected_directory'] and sum(bool(r[0]) for r in dw['Directory'].iter_rows(min_row=2,values_only=True))==len(actual));ck('directory_human_note',dw['Review']['B1'].value==D['directory_note'])
  f=O/'operations.xlsx';wf=load_workbook(f,data_only=False);v=load_workbook(f,data_only=True);rws=[list(x) for x in v['Tasks'].iter_rows(min_row=2,values_only=True) if x[0]];table={r[0]:r for r in rws};loc={str(wf['Tasks'].cell(i,1).value):i for i in range(2,wf['Tasks'].max_row+1)}
  ck('workbook_population',len(rws)==len(expected) and set(table)==set(expected));total=0
  for key,e in expected.items():
   r=tm[key];parent=by['B38 review '+e['parents'][0]]['name'] if e['parents'] else '';hours=e['hours'] if e['status'] not in ['Completed','Cancelled'] else 0;ready=not e['parents'] or expected[e['parents'][0]]['status']=='Completed';want=[key,e['family'],e['notice'],e['phase'],r['name'],r['project'],parent,e['status'],e['owner'],e['deadline'],e['hours'],hours,int(e['notice']==D['active_basis'][e['family']]),int(ready)]
   ck(key+':workbook_native_scope',len(table[key])>=14 and all((same_date if i==9 else same)(a,b) for i,(a,b) in enumerate(zip(table[key][:14],want))));ck(key+':editable_formulas',all(wf['Tasks'].cell(loc[key],c).data_type=='f' for c in ([12,13] if e['phase']=='evidence' else [12,13,14])));total+=hours
  mirror_rows=[list(r) for r in v['SourceMirror'].iter_rows(min_row=2,values_only=True) if r[0]];mirror={r[0]:r[:3] for r in mirror_rows};ck('source_mirror_matches_real_dossiers',len(mirror_rows)==len(mirror) and mirror=={f:[f,b,pm['Recall dossier '+f]['name']] for f,b in D['active_basis'].items()});ck('sum_remaining_hours',same(v['Totals']['B2'].value,total));ck('editable_total',wf['Totals']['B2'].data_type=='f');ck('operations_human_note',v['Review']['B1'].value==D['operation_note'])
  if s>=3:ck('operations_human_update',v['Review']['B2'].value==D['confirmation_note'])
  with (O/'task-register.csv').open() as stream:csvrows=list(csv.reader(stream))
  ck('csv_exact_workbook',len(csvrows)==len(rws)+1 and csvrows[0]==['key','family','basis','phase','native_task','native_project','predecessor_task','status','owner','deadline','hours','remaining_hours','basis_current','dependency_ready'] and all(all((same_date if i==9 else same)(a,b) for i,(a,b) in enumerate(zip(row,wbrow))) and len(row)==14 for row,wbrow in zip(csvrows[1:],rws)))
  with (O/'handoff.csv').open() as stream:handoff_rows=list(csv.DictReader(stream));handoff={x['family']:x for x in handoff_rows}
  ck('handoff_population',set(handoff)==set(D['active_basis']) and len(handoff_rows)==len(handoff))
  for fam,basis in D['active_basis'].items():
   x=handoff[fam];group=[e for e in expected.values() if e['family']==fam];ck(fam+':handoff',x['basis']==basis and x['native_project']==pm['Recall dossier '+fam]['name'] and int(x['held'])==int(fam==spec['hold_family'] and spec['hold_active']) and int(x['completed_count'])==sum(e['status']=='Completed' for e in group) and same(x['remaining_hours'],sum(e['hours'] for e in group if e['status'] not in ['Completed','Cancelled'])) and x['handoff_status']==expected[basis+'|handoff']['status'])
  target=next(k for k,e in expected.items() if e['status'] not in ['Completed','Cancelled']);i=loc[target];oldhours=expected[target]['hours'];wf['Tasks'].cell(i,8,'Completed')
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'probe.xlsx';dest=Path(tmp)/'calculated.xlsx';wf.save(p);rr=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(p),'--output',str(dest)],capture_output=True,timeout=120);ck('native_calc_probe',rr.returncode==0 and dest.exists())
   if dest.exists():values=load_workbook(dest,data_only=True);ck('status_edit_propagates',same(values['Tasks'].cell(i,12).value,0) and same(values['Totals']['B2'].value,total-oldhours))
  # Perturb every declared editable dependency, including cross-resource basis
  # and cross-row prerequisites. Formula presence alone cannot prove linkage.
  probe=load_workbook(f,data_only=False);changed={};newbasis={}
  for j,(key,e) in enumerate(expected.items()):
   row=loc[key];status=['Open','Completed','Cancelled'][j%3];hours=7+j
   probe['Tasks'].cell(row,8,status);probe['Tasks'].cell(row,11,hours);changed[key]=(status,hours)
  for row in range(2,probe['SourceMirror'].max_row+1):
   family=probe['SourceMirror'].cell(row,1).value
   if family:
    notices=sorted({e['notice'] for e in expected.values() if e['family']==family})
    basis=next((x for x in notices if x!=D['active_basis'][family]),'withheld-probe-basis')
    probe['SourceMirror'].cell(row,2,basis);newbasis[family]=basis
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/'probe.xlsx';dest=Path(tmp)/'calculated.xlsx';probe.save(p);rr=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(p),'--output',str(dest)],capture_output=True,timeout=120);ck('all_dependency_native_calc',rr.returncode==0 and dest.exists())
   if dest.exists():
    values=load_workbook(dest,data_only=True);total2=0
    for key,e in expected.items():
     row=loc[key];status,hours=changed[key];remaining=hours if status not in ['Completed','Cancelled'] else 0;ready=not e['parents'] or changed[e['parents'][0]][0]=='Completed';total2+=remaining
     ck(key+':hours_status_dependency',same(values['Tasks'].cell(row,12).value,remaining))
     ck(key+':basis_dependency',same(values['Tasks'].cell(row,13).value,int(e['notice']==newbasis[e['family']])))
     ck(key+':predecessor_dependency',same(values['Tasks'].cell(row,14).value,int(ready)))
    ck('all_hours_total_dependency',same(values['Totals']['B2'].value,total2))
 except Exception as exc:checks.append({'name':'ops:execution','passed':False,'detail':type(exc).__name__+': '+str(exc)})
else:ck('no_premature_operations',not state['doctypes']['Task'] and not state['doctypes']['ToDo'])
result.update(strict_pass=all(x['passed'] for x in checks),reward=int(all(x['passed'] for x in checks)),total=len(checks),passed=sum(x['passed'] for x in checks));(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']));print(json.dumps({'stage':s,'reward':result['reward'],'checks':len(checks),'failed':[x for x in checks if not x['passed']]}))
