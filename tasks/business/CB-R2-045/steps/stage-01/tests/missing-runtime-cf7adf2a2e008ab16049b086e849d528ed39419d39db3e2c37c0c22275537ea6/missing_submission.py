import hashlib,json,os,subprocess
from pathlib import Path
T=Path('/tests');O=Path('/workspace/output');I=Path('/workspace/input');S=Path('/trusted-state');L=Path('/logs/verifier')
c=json.loads((T/'missing-submission.json').read_text())
missing=[n for n in c['required_outputs'] if not (O/n).exists()]
if not missing:raise SystemExit(10)
checks=[]
def check(name,ok):
 checks.append({'id':name,'passed':bool(ok)})
 if not ok:raise RuntimeError('Missing-submission trusted/native initialization failed: '+name)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
state=json.loads((S/'after.json').read_text())
check('trusted_task_identity',state['task_id']==c['task_id'])
check('trusted_snapshot_schema',isinstance(state['doctypes'],dict) and all(isinstance(v,list) for v in state['doctypes'].values()) and isinstance(state['unexpected_submitted'],list))
prior=S/('before.json' if c['stage']==1 else 'stage-'+str(c['stage']-1)+'.json')
previous=json.loads(prior.read_text())
check('trusted_prior_identity',previous['task_id']==c['task_id'] and isinstance(previous['doctypes'],dict))
if c['task_id']=='CB-R2-045' and c['stage']>=2:
 sp=json.loads((T/'approval-spec.json').read_text());r=json.loads((S/('incoming-stage-'+str(c['stage'])+'.json')).read_text())
 check('trusted_controller_identity',r['task_id']==c['task_id'] and r['stage']==c['stage'] and r['origin']=='trusted_internal_authorization_controller' and r['workflow_transitions_performed'] is False)
 check('trusted_controller_binding',r['config_sha256']==sp['trusted_config_sha256'] and r['policy_id']==sp['config']['policy']['policy_id'] and r['source_sha256']=={f:v['sha256'] for f,v in sp['publications'].items()})
 base=json.loads((S/'stage-1.json').read_text());check('trusted_initial_identity',base['task_id']==c['task_id'])
 for name,expected in sp['input_sha256'].items():check('current_input_'+name,digest(I/name)==expected)
 for name,rec in sp['publications'].items():
  p=I/'authorities'/name
  check('public_source_path_'+name,not any(x.is_symlink() for x in [p,*p.parents]))
  check('public_source_'+name,digest(p)==rec['sha256'])
if c['task_id']=='CB-R2-049' and c['stage']>=3:
 sp=json.loads((T/'extension.json').read_text())
 for name,expected in sp['input_sha256'].items():check('current_input_'+name,digest(I/name)==expected)
if c['task_id']=='CB-R2-029':
 from resource_rules import FILES
 rec=json.loads((T/'resources.json').read_text())
 for kind,name in FILES.items():check('trusted_resource_input_'+kind,json.loads((I/'review-resources'/name).read_text())==rec[kind])
baseline=T/'missing-submission-starter.xlsx'
check('trusted_health_template_sha256',digest(baseline)==c['starter_sha256'])
calculator=Path('/opt/r50-office/native_calc.py')
check('native_calculator_sha256',digest(calculator)==c['calculator_sha256'])
if c['wrapped']:
 check('original_native_calculator_sha256',digest(calculator.with_name('native_calc.original-hash-contract.py'))==c['original_calculator_sha256'])
health=L/'missing-submission-native-health';health.mkdir(parents=True,exist_ok=False)
env=dict(os.environ,R50_CAPTURE_ROOT=str(health/'captures'))
with (health/'stdout.log').open('wb') as out,(health/'stderr.log').open('wb') as err:
 result=subprocess.run(['/usr/bin/python3',str(calculator),'--input',str(baseline),'--output',str(health/'recalculated.xlsx')],stdout=out,stderr=err,timeout=240,env=env)
check('actual_native_calc_health',result.returncode==0 and (health/'recalculated.xlsx').is_file())
if c['wrapped']:
 records=[json.loads(p.read_text()) for p in (health/'captures').glob('*/invocation.json')]
 check('native_health_capture_complete',len(records)==1 and records[0]['returncode']==0 and records[0]['error'] is None and set(records[0]['files'])=={'input','output'})
checks.append({'id':'required_candidate_deliverables','passed':False,'missing':missing})
report={'task_id':c['task_id'],'stage':c['stage'],'reward':0,'strict_pass':False,'classification':'business_rejection','verification_error':False,'checks':checks,'candidate_native_probes_executed':False,'native_health_probe_executed':True,'health_files_are_not_candidate_outputs':True}
(L/'evaluation.json').write_text(json.dumps(report,indent=2)+'\n');(L/'reward.txt').write_text('0\n')
print(json.dumps({'classification':'business_rejection','missing':missing}))
