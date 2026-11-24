"""Independent control mutation, deployed-image and unchanged-model-output verification."""
from pathlib import Path
import copy,hashlib,json
R=Path.cwd();H=Path(__file__).resolve().parent
C=R/'bench/business-real50-v2/construction/candidates/root038-scorer6/CB-R2-038'
A=R/'docs/research/20261030-real50-completion/root038-scorer6/actual-evidence'
P=R/'docs/research/20261030-real50-completion/root038-scorer5/actual-evidence'
M=R/'docs/research/20261030-real50-completion/model-measurement/astra038-scorer4-serial2-evidence'
trial='jobs/astra038-scorer4-serial2/CB-R2-038__z2B342j'
T=M/'complete-redacted'/trial;S=M/'trusted-snapshots'/trial
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
for n,h in read(A/'download-binding.json')['sha256'].items():ck('download:'+n,sha(A/n)==h)
for p in (A/'CB-R2-038').rglob('*'):
 if p.is_file():ck('deployed_exact:'+str(p.relative_to(A/'CB-R2-038')),sha(p)==sha(C/p.relative_to(A/'CB-R2-038')))
rows=read(A/'regrade/summary.json');ck('92_cases',len(rows)==92)
prior={x['case']:x for x in read(P/'regrade/summary.json')};ck('prior66_controls',sum(not n.startswith('model-') for n in prior)==66)
new=[x for x in rows if x['case'].startswith('new-')];ck('18_new_controls',len(new)==18)
model=[]
for row in rows:
 name=row['case'];st=row['stage'];d=A/'regrade'/name;art=d/'artifacts';ev=read(d/'verifier/evaluation.json')
 ck('receipt:'+name,row['reward']==row['expected']==ev['reward']==int((d/'verifier/reward.txt').read_text()) and row['match'] and row['input_unchanged'] and row['exit_code']==0)
 ck('computed_reward:'+name,ev['reward']==int(all(x['passed'] for x in ev['checks'])))
 for n,h in row['input_sha256'].items():ck('input:'+name+':'+n,sha(art/n)==h)
 for n,h in row['scorer_sha256'].items():ck('scorer:'+name+':'+n,sha(C/f'steps/stage-{st:02}/tests'/n)==h)
 if name.startswith('prior-'):
  original=name[len('prior-'):];old=prior[original];src=P/'regrade'/original/'artifacts'
  ck('prior_expected_unchanged:'+name,row['expected']==old['expected']==old['reward'])
  ck('prior_inputs_unchanged:'+name,row['source_sha256']==row['input_sha256']==old['input_sha256'])
  for n,h in row['source_sha256'].items():ck('original_control_binding:'+name+':'+n,sha(src/n)==h)
 elif name.startswith('new-'):
  mode=name.split('-',2)[2];src=P/f'regrade/old-prior-author-{st}/artifacts'
  for n,h in row['source_sha256'].items():ck('new_original_binding:'+name+':'+n,sha(src/n)==h)
  ck('same_input_file_set:'+name,set(row['source_sha256'])==set(row['input_sha256']))
  changed={n for n in row['source_sha256'] if row['source_sha256'][n]!=row['input_sha256'][n]}
  ck('only_after_snapshot_mutated:'+name,changed=={'trusted-state/after.json'})
  original=read(src/'trusted-state/after.json');expected=copy.deepcopy(original);projects=expected['doctypes']['Project'];targets=[x for x in projects if x['project_name']=='Internal escalation-directory review'];ck('original_public_project:'+name,len(targets)==1 and targets[0]['status']=='Open');target=targets[0]
  if mode=='completed':target.update(status='Completed',percent_complete=100)
  elif mode=='cancelled':target['status']='Cancelled'
  elif mode=='missing':projects.remove(target)
  elif mode=='duplicate':item=copy.deepcopy(target);item['name']='PROJ-NEGATIVE-DUPLICATE';projects.append(item)
  elif mode=='open-100-percent':target.update(status='Open',percent_complete=100,percent_complete_method='Manual')
  elif mode=='open-zero-percent':target.update(status='Open',percent_complete=0,percent_complete_method='Manual')
  else:raise ValueError(mode)
  ck('exact_public_derived_mutation:'+name,expected==read(art/'trusted-state/after.json'))
  ck('public_derived_expected:'+name,row['reward']==int(mode.startswith('open-')))
  failures={x.get('id',x.get('name')) for x in ev['checks'] if not x['passed']}
  if mode in ['completed','cancelled']:ck('status_negative_detected:'+name,failures=={'ops:directory_project_open'})
  elif mode in ['missing','duplicate']:ck('identity_negative_detected:'+name,{'ops:directory_project_unique','ops:directory_project_open'}<=failures)
  else:ck('no_unspecified_percentage_restriction:'+name,not failures)
 elif name.startswith('model-'):
  ck('model_same_inputs:'+name,row['source_sha256']==row['input_sha256']==prior[name]['input_sha256'])
  for n,h in row['input_sha256'].items():
   root=S if n.startswith('trusted-state/') else T
   ck('frozen_original_model:'+name+':'+n,sha(root/f'steps/stage-{st:02}/artifacts'/n)==h)
  failures={x.get('id',x.get('name')) for x in ev['checks'] if not x['passed']}
  ck('model_only_stage6_public_failure:'+name,failures==({'ops:directory_project_open'} if st==6 else set()))
  state=read(art/'trusted-state/after.json')
  if st>=6:
   targets=[x for x in state['doctypes']['Project'] if x['project_name']=='Internal escalation-directory review'];ck('model_semantics:'+name,len(targets)==1 and targets[0]['status']==('Completed' if st==6 else 'Open'))
  model.append({'stage':st,'original_reward':read(H.with_name('independent-038-scorer5')/'trace-review.json')['original_machine_scores'][st-1],'scorer5_reward':prior[name]['reward'],'scorer6_reward':row['reward'],'failed':sorted(failures)})
 else:raise ValueError(name)
done=read(A/'regrade/complete.json');ck('completion',done['status']=='complete' and done['controls']==84 and done['model_stages']==8 and done['new_model_execution'] is False and done['all_expected'] and done['summary_sha256']==sha(A/'regrade/summary.json'))
ck('eight_model_stages',[x['stage'] for x in model]==list(range(1,9)))
priorH=H.with_name('independent-038-scorer5');metric=read(priorH/'long-horizon-metric-addendum.json')
for n,h in metric['evidence_sha256'].items():ck('metric_underlying_evidence:'+n,sha(R/n)==h)
for root in [M/'complete-redacted',M/'trusted-snapshots']:
 for n,h in read(root/'download-binding.json')['sha256'].items():ck('frozen_trace_binding:'+str(root.relative_to(M))+':'+n,sha(root/n)==h)
ck('metric_single_observed',metric['metric_verdict']=='PASS_SINGLE_OBSERVED_BOUNDARY_CASE' and metric['trace_evidence']['agent_window_seconds']==1206.546435 and metric['trace_evidence']['known_idle_timeout_retry_sleep_seconds']==0)
report={'scope':'84 real-image controls plus eight same-output model regrades; no new model execution','checks':len(checks),'failures':[x for x in checks if not x['passed']],'details':checks,'controls':84,'new_controls':18,'model':model,'model_stage_pass_fraction':7/8,'all_stage_pass':False,'final_stage_pass':True,'metric_verdict':metric['metric_verdict'],'agent_window_seconds':metric['trace_evidence']['agent_window_seconds']}
(H/'actual-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='details'},indent=2))
