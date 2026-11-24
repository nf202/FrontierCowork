"""Independent 038 scoring-delta binding and public-derived trace review; no scorer imports."""
from pathlib import Path
import json,hashlib,csv,tarfile,datetime,collections,statistics,re
from openpyxl import load_workbook
R=Path.cwd();H=R/'docs/research/20261030-real50-completion/group-c/independent-038-scorer5'
C=R/'bench/business-real50-v2/construction/candidates/root038-scorer5/CB-R2-038'
P=R/'docs/research/20261030-real50-completion/model-measurement/astra038-scorer4-serial2/CB-R2-038'
E=R/'docs/research/20261030-real50-completion/root038-scorer5/actual-evidence'
M=R/'docs/research/20261030-real50-completion/model-measurement/astra038-scorer4-serial2-evidence'
T=M/'complete-redacted/jobs/astra038-scorer4-serial2/CB-R2-038__z2B342j'
S=M/'trusted-snapshots/jobs/astra038-scorer4-serial2/CB-R2-038__z2B342j'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
checks=[]
def ck(n,v,detail=None):
 checks.append({'name':n,'passed':bool(v),**({'detail':detail} if detail is not None else {})})
def eq(a,b):
 if a in (None,'') and b in (None,''):return True
 try:return abs(float(a)-float(b))<1e-8
 except (TypeError,ValueError):return str(a)==str(b)
def binding(b):
 d=read(b/'download-binding.json')
 for n,h in d['sha256'].items():ck('download:'+str(b.relative_to(R))+':'+n,(b/n).is_file() and sha(b/n)==h)
for b in [E,M/'complete-redacted',M/'trusted-snapshots']:binding(b)
old="all(wf['Tasks'].cell(loc[key],c).data_type=='f' for c in [12,13,14])"
new="all(wf['Tasks'].cell(loc[key],c).data_type=='f' for c in ([12,13] if e['phase']=='evidence' else [12,13,14]))"
deltas=[]
for f in P.rglob('*'):
 if not f.is_file() or '__pycache__' in f.parts:continue
 n=f.relative_to(P);q=C/n
 if not q.exists():deltas.append({'path':str(n),'kind':'removed'});continue
 if sha(f)==sha(q):ck('unchanged:'+str(n),True);continue
 deltas.append({'path':str(n),'kind':'changed'})
 if n.name=='evaluate_extension.py':ck('one-line:'+str(n),f.read_text().count(old)==1 and q.read_text()==f.read_text().replace(old,new))
 elif 'tests' in n.parts and (n.name in ['Dockerfile','docker-compose.yaml','context.sha256'] or 'verifier-payload' in n.parts):pass
 else:ck('metadata-only-delta:'+str(n),str(n) in ['task.json','release_manifest.json','private/construction-review.json'])
for i in range(1,9):
 d=C/f'steps/stage-{i:02}/tests'
 for line in (d/'context.sha256').read_text().splitlines():
  h,n=line.split('  ',1);ck('sealed:'+str(i)+':'+n,sha(d/n)==h)
 digest=sha(d/'context.sha256');a=d/'verifier-payload'/f'{digest}.tar'
 ck('payload-exists:'+str(i),a.exists())
 with tarfile.open(a) as tar:
  for member in tar.getmembers():ck('tar-bytes:'+str(i)+':'+member.name,tar.extractfile(member).read()==(d/member.name).read_bytes())
 for p in d.rglob('*'):
  if p.is_file():ck('remote-exact-scorer:'+str(i)+':'+str(p.relative_to(d)),sha(p)==sha(E/'CB-R2-038'/p.relative_to(C)))
for p in (C/'tests').rglob('*'):
 if p.is_file():ck('root-final-scorer:'+str(p.relative_to(C/'tests')),sha(p)==sha(C/'steps/stage-08/tests'/p.relative_to(C/'tests')))
rows=read(E/'regrade/summary.json');ck('74-total',len(rows)==74);ck('66-controls',sum(not x['case'].startswith('model-') for x in rows)==66)
controls=[]
for row in rows:
 d=E/'regrade'/row['case'];ev=read(d/'verifier/evaluation.json');ck('actual-reward:'+row['case'],ev['reward']==row['reward']==int((d/'verifier/reward.txt').read_text()))
 ck('actual-exit:'+row['case'],row['exit_code']==0 and row['input_unchanged'])
 ck('checks-total:'+row['case'],ev['reward']==int(all(c['passed'] for c in ev['checks'])))
 if row['expected'] is not None:ck('control:'+row['case'],row['reward']==row['expected'])
 for n,h in row['input_sha256'].items():ck('actual-input:'+row['case']+':'+n,sha(d/'artifacts'/n)==h)
 for n,h in row['scorer_sha256'].items():ck('actual-scorer:'+row['case']+':'+n,sha(C/f"steps/stage-{row['stage']:02}/tests"/n)==h)
 if row['case'].startswith('model-'):
  st=f"stage-{row['stage']:02}"
  for n,h in row['input_sha256'].items():
   p=(S if n.startswith('trusted-state/') else T)/'steps'/st/'artifacts'/n
   ck('same-model-output:'+row['case']+':'+n,p.exists() and sha(p)==h)
 controls.append({k:row[k] for k in ['case','stage','expected','reward','exit_code','input_unchanged','failed']})
static_count=len(checks);static_failed=[x for x in checks if not x['passed']]
(H/'scoring-checks.json').write_text(json.dumps({'checks':checks,'deltas':deltas,'controls':controls},indent=2)+'\n')
# Independently derive current operations from public deliveries and event records.
checks=[];source={};confirm={};decisions={};prior=None;timing=[];trace_commands=[];self_errors=[];call_seconds=[];response_seconds=[];states={};semantic_stage=[]
parse=lambda x:datetime.datetime.fromisoformat(x.replace('Z','+00:00'))
trial=read(T/'result.json')
for i in range(1,9):
 wd=C/f'steps/stage-{i:02}/workdir';pub=read(wd/'event.json');ops=read(wd/'operations.json');own=read(wd/'ownership_register.json');ap=read(wd/'approval_register.json')['records']
 for p in ([C/'public/input/deliveries/delivery-01.csv'] if i==1 else [])+([wd/'delivery.csv'] if (wd/'delivery.csv').exists() else []):
  for r in csv.DictReader(p.open()):ck(f'{i}:repeated-source:{r["notice_id"]}',r['notice_id'] not in source or source[r['notice_id']]==r);source[r['notice_id']]=r
 if (wd/'internal_reviews.json').exists():decisions.update({r['notice_id']:r['eligibility'] for r in read(wd/'internal_reviews.json')['decisions']})
 confirm.update({r['key']:r['date'] for r in pub.get('confirmations',[])})
 state=read(S/f'steps/stage-{i:02}/artifacts/trusted-state/after.json');states[i]=state;ds=state['doctypes'];pr={r['project_name']:r for r in ds['Project']};issues={r['subject']:r for r in ds['Issue']};tasks={r['subject']:r for r in ds['Task']};todos=ds['ToDo'];out=T/f'steps/stage-{i:02}/artifacts/workspace/output'
 basis={r['notice_family']:r['notice_family'] for r in source.values()}
 for fam in basis:
  if fam+'-update-1' in source and decisions.get(fam+'-update-1','eligible')=='eligible':basis[fam]=fam+'-update-1'
 w=load_workbook(out/'recall_relations.xlsx',data_only=True);wr={str(r[7]):r for r in w['Notices'].iter_rows(min_row=2,values_only=True) if r[7]};dd={r[0]:r for r in w['Dossiers'].iter_rows(min_row=2,values_only=True) if r[0]}
 ck(f'{i}:source-population',set(wr)==set(source))
 for nid,r in source.items():
  for col,val in enumerate(r.values()):ck(f'{i}:source:{nid}:{col}',str(wr[nid][col])==val)
  p=pr['Recall dossier '+r['notice_family']];iss=issues['Review notice '+nid]
  ck(f'{i}:issue-link:{nid}',iss['project']==p['name'])
  ck(f'{i}:issue-status:{nid}',iss['status']==('On Hold' if decisions.get(nid)=='internal_qa_withheld' or 'HUMAN_HOLD' in (iss.get('description') or '') else 'Open'))
 for fam,b in basis.items():
  p=pr['Recall dossier '+fam];ck(f'{i}:basis:{fam}',dd[fam][4]==b)
  ck(f'{i}:hold:{fam}',p['status']==('On hold' if 'HUMAN_HOLD' in (p.get('notes') or '') else 'Open'))
 if i>=2:
  valid=[r for r in own['records'] if r['approved'] and r['effective']<=own['as_of']];rev={r['target'] for r in valid if r['action']=='withdraw'}
  owners={role:max((r for r in valid if r['action']=='assign' and r['role']==role and r['id'] not in rev),key=lambda x:(x['effective'],x['signed_at'],x['id'])) for role in ['evidence','impact','handoff']}
  removed={r['target'] for r in ap if r['approved'] and r['action']=='withdraw'};grants={r['notice'] for r in ap if r['approved'] and r['action']=='approve_handoff' and r['id'] not in removed}
  ow=load_workbook(out/'operations.xlsx',data_only=True);ot={r[0]:r for r in ow['Tasks'].iter_rows(min_row=2,values_only=True) if r[0]};total=0;statuses={};expected_task_names=set()
  for nid,r in source.items():
   fam=r['notice_family'];p=pr['Recall dossier '+fam];previous=None
   for phase in ['evidence','impact','handoff']:
    key=nid+'|'+phase;name='B38 review '+key;expected_task_names.add(name);task=tasks[name]
    status='Completed' if key in confirm else 'Cancelled' if nid!=basis[fam] else 'Pending Review' if p['status']=='On hold' or (previous and previous['status']!='Completed') or (phase=='handoff' and nid not in grants) else 'Open'
    deadline=confirm.get(key,ops['deadlines'].get(nid,ops['default_deadline']));statuses[key]=status
    for field,value in [('status',status),('project',p['name']),('expected_time',ops['hours'][phase]),('exp_start_date',deadline),('exp_end_date',deadline)]:ck(f'{i}:native:{key}:{field}',eq(str(task.get(field))[:10] if field.endswith('_date') else task.get(field),value))
    deps=([previous['name']] if previous else [])+([tasks['B38 operations handoff_directory']['name']] if phase=='handoff' and i>=6 else [])
    ck(f'{i}:dependencies:{key}',{d['task'] for d in task['depends_on']}==set(deps))
    td=[x for x in todos if x['reference_type']=='Task' and x['reference_name']==task['name'] and x['status']=='Open'];ck(f'{i}:todo-count:{key}',len(td)==int(status=='Open'))
    if td:ck(f'{i}:todo-owner-date:{key}',td[0]['allocated_to']==owners[phase]['owner'] and str(td[0]['date'])[:10]==deadline)
    remaining=0 if status in ['Completed','Cancelled'] else ops['hours'][phase];total+=remaining
    expected=[key,fam,nid,phase,task['name'],p['name'],previous['name'] if previous else '',status,owners[phase]['owner'],deadline,ops['hours'][phase],remaining,int(nid==basis[fam]),int(not previous or previous['status']=='Completed')]
    for j,val in enumerate(expected):ck(f'{i}:workbook:{key}:{j}',eq(ot[key][j],val))
    previous=task
  if i>=6:
   dp=pr['Internal escalation-directory review'];ck(f'{i}:directory-project-open',dp['status']=='Open',{'actual':dp['status'],'required':'Open'})
   dw=load_workbook(out/'directory.xlsx',data_only=True);actual={r[0]:list(r)[:5] for r in dw['Directory'].iter_rows(min_row=2,values_only=True) if r[0]}
   ck(f'{i}:directory-resolved',actual=={k:[k,r['id'],r['owner'],r['effective'],r['version']] for k,r in owners.items()})
   for name in ['B38 operations reconcile_directory','B38 operations handoff_directory']:expected_task_names.add(name);ck(f'{i}:directory-completed:{name}',tasks[name]['status']=='Completed' and tasks[name]['project']==dp['name'])
  ck(f'{i}:native-population',set(tasks)==expected_task_names);ck(f'{i}:total',ow['Totals']['B2'].value==total)
  csvrows=list(csv.DictReader((out/'task-register.csv').open()));ck(f'{i}:csv-keyed-equivalence',{r['key']:list(r.values()) for r in csvrows}=={k:['' if x is None else str(x) for x in v[:14]] for k,v in ot.items()})
 if prior:
  for dtype in ['Project','Issue','Task','ToDo']:
   now={r['name']:r for r in ds[dtype]}
   for old in prior['doctypes'][dtype]:
    ck(f'{i}:persistent-id:{dtype}:{old["name"]}',old['name'] in now)
    cur=now[old['name']]
    if dtype=='Task' and old['status']=='Completed':
     for field in ['status','project','expected_time','exp_start_date','exp_end_date','description']:ck(f'{i}:completed-memory:{old["name"]}:{field}',eq(cur.get(field),old.get(field)))
    if dtype=='ToDo':
     for field in ['allocated_to','reference_type','reference_name']:ck(f'{i}:assignment-history:{old["name"]}:{field}',eq(cur.get(field),old.get(field)))
    if dtype in ['Project','Issue','Task']:
     f='notes' if dtype=='Project' else 'description';ck(f'{i}:human-text:{dtype}:{old["name"]}',(old.get(f) or '') in (cur.get(f) or ''))
 prior=state
 trace=[json.loads(x) for x in (T/f'steps/stage-{i:02}/agent/trace.jsonl').read_text().splitlines()]
 calls={};last_boundary=parse(trace[0]['time']);stage_tools=[];stage_response=[]
 for x in trace:
  ts=parse(x['time'])
  if x['kind']=='model_response':
   dt=(ts-last_boundary).total_seconds();stage_response.append(dt);response_seconds.append(dt)
  elif x['kind']=='tool_call':
   calls[x['call_id']]=x;trace_commands.append({'stage':i,'call_id':x['call_id'],'command':x['command']})
  elif x['kind']=='tool_result':
   dt=(ts-parse(calls[x['call_id']]['time'])).total_seconds();stage_tools.append(dt);call_seconds.append(dt);last_boundary=ts
   if x['result'].get('exit_code')!=0:self_errors.append({'stage':i,'call_id':x['call_id'],'exit_code':x['result'].get('exit_code'),'stdout_tail':x['result'].get('stdout','')[-1500:],'stderr_tail':x['result'].get('stderr','')[-1500:]})
  ck(f'{i}:no-infra-error:{x["kind"]}',x['kind'] not in ['error','request_error','retry','timeout','response_error'])
 execution=trial['step_results'][i-1]['agent_execution'];window=(parse(execution['finished_at'])-parse(execution['started_at'])).total_seconds();span=(parse(trace[-1]['time'])-parse(trace[0]['time'])).total_seconds()
 timing.append({'stage':i,'agent_window_seconds':window,'trace_span_seconds':span,'model_response_intervals_seconds':sum(stage_response),'tool_execution_seconds':sum(stage_tools),'responses':len(stage_response),'actions':len(stage_tools)})
 semantic_stage.append({'stage':i,'failed':[c for c in checks if c['name'].startswith(str(i)+':') and not c['passed']]})
for x in trace_commands:ck('no-wait-or-private-scorer:'+x['call_id'],not re.search(r'\b(?:time\.sleep|sleep\s+\d|/tests/|/trusted-state/|/solution/)\b',x['command']))
(H/'trace-public-comparison.json').write_text(json.dumps({'checks':checks,'stage_findings':semantic_stage,'timing':timing,'self_errors':self_errors,'totals':{'agent_window_seconds':sum(x['agent_window_seconds'] for x in timing),'trace_span_seconds':sum(x['trace_span_seconds'] for x in timing),'tool_execution_seconds':sum(call_seconds),'response_intervals_seconds':sum(response_seconds),'response_interval_min_median_max':[min(response_seconds),statistics.median(response_seconds),max(response_seconds)]}},indent=2)+'\n')
print(json.dumps({'scoring_checks':static_count,'scoring_failures':static_failed,'semantic_checks':len(checks),'semantic_failures':[x for x in checks if not x['passed']],'timing':timing,'self_errors':self_errors},indent=2))
