#!/usr/bin/env python3
import csv,hashlib,json
from pathlib import Path
from openpyxl import load_workbook
P=Path('bench/business-real50-v2/construction/candidates/group-b-long038-v2/CB-R2-038');O=Path(__file__).parent
expected=json.loads((O/'public-expected.json').read_text());errors=[];checks=0;bound={}
def check(name,value):
 global checks
 checks+=1
 if not value:errors.append(name)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text())
def csvrows(p):return list(csv.DictReader(p.open()))
for version in ['native-a1','scorer-a2']:
 d=P/'private/validation'/version;receipt=js(d/'export-binding.json')
 for path,h in receipt['sha256'].items():
  f=d/path;check(version+':'+path+':hash',f.exists() and sha(f)==h)
 bound[version]=len(receipt['sha256'])
for path,h in js(P/'release_manifest.json')['sha256'].items():check('manifest:'+path,(P/path).exists() and sha(P/path)==h)
for e in expected['stages']:
 for id,r in e['notices'].items():
  src=P/'provenance/original'/r['source_file'];rs=csvrows(src);original=rs[int(r['source_row'])-1]
  for k in ['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate']:check('source:'+id+':'+k,original[k]==r[k])
for sn in range(1,9):
 cur=P/f'steps/stage-{sn:02d}/tests';old=P/f'private/validation/scorer-a2/CB-R2-038/steps/stage-{sn:02d}/tests'
 for f in cur.rglob('*'):
  if f.is_file():check(f'current-scorer-{sn}:'+str(f.relative_to(cur)),(old/f.relative_to(cur)).exists() and sha(f)==sha(old/f.relative_to(cur)))
 for folder in ['environment','public','solution']:
  old=P/f'private/validation/native-a1/CB-R2-038/{folder}';cur=P/folder
  for f in cur.rglob('*'):
   if f.is_file():check('native-execution:'+str(f.relative_to(P)),(old/f.relative_to(cur)).exists() and sha(f)==sha(old/f.relative_to(cur)))
for variant in ['author','reset']:
 trial=next((P/'private/validation/native-a1'/f'episodes/CB-R2-038-{variant}/jobs/cb-r2-038-{variant}').glob('CB-R2-038__*'))
 previous={};prev_todos={}
 for e in expected['stages']:
  sn=e['stage'];a=trial/f'steps/stage-{sn:02d}/artifacts';state=js(a/'trusted-state/after.json');ds=state['doctypes'];out=a/'workspace/output'
  projects={p['project_name']:p for p in ds['Project']};issues={i['subject']:i for i in ds['Issue']};tasks={t['subject'].removeprefix('B38 review '):t for t in ds['Task']};todos=ds['ToDo'];wb=load_workbook(out/'recall_relations.xlsx',data_only=True);wf=load_workbook(out/'recall_relations.xlsx',data_only=False)
  nr={r[7]:list(r)[:14] for r in wb['Notices'].iter_rows(min_row=2,values_only=True) if r[7]};dr={r[0]:list(r)[:7] for r in wb['Dossiers'].iter_rows(min_row=2,values_only=True) if r[0]}
  check(f'{variant}/{sn}:source_population',set(nr)==set(e['notices']))
  for n,r in e['notices'].items():
   p=projects['Recall dossier '+r['notice_family']];i=issues['Review notice '+n];check(f'{variant}/{sn}/{n}:source',nr[n][:10]==list(r.values()));check(f'{variant}/{sn}/{n}:native',i['project']==p['name'] and nr[n][10:12]==[i['name'],p['name']]);check(f'{variant}/{sn}/{n}:eligibility',nr[n][12:]==(['internal_qa_withheld',0] if n in e['withheld'] else ['eligible',1]));check(f'{variant}/{sn}/{n}:issue_status',i['status']==('On Hold' if n in e['withheld'] or n in e['held'] else 'Open'))
  for family,basis in e['basis'].items():
   p=projects['Recall dossier '+family];check(f'{variant}/{sn}/{family}:basis',dr[family][4]==basis);check(f'{variant}/{sn}/{family}:hold',p['status']==('On hold' if family in e['held'] else 'Open'))
  check(f'{variant}/{sn}:task_population',len(tasks)==len(e['tasks'])+(2 if sn>=6 else 0))
  if sn>=2:
   wb=load_workbook(out/'operations.xlsx',data_only=True);wf=load_workbook(out/'operations.xlsx',data_only=False);wr={r[0]:list(r)[:14] for r in wb['Tasks'].iter_rows(min_row=2,values_only=True) if r[0]}
   for key,t in e['tasks'].items():
    actual=tasks[key];p=projects['Recall dossier '+t['family']];parents=({tasks[t['predecessor_key']]['name']} if t['predecessor_key'] else set())
    if t['directory_dependency']:parents.add(tasks['B38 operations handoff_directory']['name'])
    label=f'{variant}/{sn}/{key}'
    check(label+':status',actual['status']==t['status']);check(label+':effort',actual['expected_time']==t['hours']);check(label+':dates',all(str(actual[f])[:10]==t['date'] for f in ['exp_start_date','exp_end_date']));check(label+':project',actual['project']==p['name']);check(label+':dependencies',{d['task'] for d in actual['depends_on']}==parents)
    active=[d for d in todos if d['reference_type']=='Task' and d['reference_name']==actual['name'] and d['status']=='Open'];check(label+':dispatch',len(active)==int(t['status']=='Open') and (not active or active[0]['allocated_to']==t['owner'] and str(active[0]['date'])[:10]==t['date']))
    if key in previous:check(label+':identity',actual['name']==previous[key]['name'] and previous[key]['description'] in actual['description'])
    vals=[key,t['family'],t['basis'],t['phase'],actual['name'],p['name'],tasks[t['predecessor_key']]['name'] if t['predecessor_key'] else None,t['status'],t['owner'],t['date'],t['hours'],t['remaining_hours'],t['basis_current'],t['dependency_ready']]
    check(label+':workbook',wr[key]==vals)
   check(f'{variant}/{sn}:sum',wb['Totals']['B2'].value==e['remaining_hours'])
   hand={r['family']:r for r in csvrows(out/'handoff.csv')}
   for f,v in e['family_handoff'].items():
    check(f'{variant}/{sn}/{f}:handoff',all(str(hand[f][k])==str(int(val) if isinstance(val,bool) else val) for k,val in v.items()))
   for td in todos:
    if td['name'] in prev_todos:check(f'{variant}/{sn}/{td["name"]}:history',all(td[f]==prev_todos[td['name']][f] for f in ['reference_type','reference_name','allocated_to']))
   check(f'{variant}/{sn}:no_deleted_todos',set(prev_todos)<=set(t['name'] for t in todos))
  if sn>=6:
   for key in ['B38 operations reconcile_directory','B38 operations handoff_directory']:
    t=tasks[key];check(f'{variant}/{sn}/{key}:directory_lifecycle',t['status']=='Completed' and t['expected_time']==1 and str(t['exp_start_date'])[:10]==str(t['exp_end_date'])[:10]=='2026-11-05')
   wb=load_workbook(out/'directory.xlsx',data_only=True);observed={r[0]:list(r)[:5] for r in wb['Directory'].iter_rows(min_row=2,values_only=True) if r[0]}
   check(f'{variant}/{sn}:directory',observed=={k:[k,v['id'],v['owner'],v['effective'],v['version']] for k,v in e['directory'].items()})
  previous=tasks;prev_todos={d['name']:d for d in todos}
summary=js(P/'private/validation/scorer-a2/regression/summary.json')
for c in summary:
 check('matrix:'+c['case'],c['reward']==c['expected'] and c['exit_code']==0)
 folder=P/'private/validation/scorer-a2/regression'/c['case'];ev=js(folder/'verifier/evaluation.json');check('matrix-evaluation:'+c['case'],ev['reward']==c['reward'] and int((folder/'verifier/reward.txt').read_text())==c['reward'])
report={'checks':checks,'errors':errors,'bound_files':bound,'native_stages_independently_compared':16,'current_scorer_matrices':len(summary),'public_expectation_sha256':sha(O/'public-expected.json')}
(O/'artifact-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));assert not errors
