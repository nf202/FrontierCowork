from pathlib import Path
import json,hashlib,tarfile
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];C=R/'bench/business-real50-v2/construction/candidates/root033-risk-ready-v6/CB-R2-033';O=R/'bench/business-real50-v2/construction/candidates/root033-risk-v6/CB-R2-033';B=R/'bench/business-real50-v2/construction/candidates/root033-risk-ready-v3/CB-R2-033';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[],'archives':{}}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ck(sha(C/'release_manifest.json')==read(H/'READY-FOR-REVIEW-v6.json')['manifest_sha256'],'manifest_seal')
for n,h in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==h,'manifest:'+n)
execution=read(C/'EXECUTION-FROZEN.json')['files'];ck(execution==read(O/'EXECUTION-FROZEN.json')['files'],'exact_validated_v6_execution')
for n,h in execution.items():ck(sha(C/n)==h,'execution:'+n)
old=read(B/'EXECUTION-FROZEN.json')['files'];ck({n for n in set(old)|set(execution) if old.get(n)!=execution.get(n)}=={f'steps/stage-{s:02}/workdir/setup.sh' for s in range(7,15)},'only8_setup_change_from_reviewedv3')
for name,a in read(C/'private/validation/risk-v6-complete/archive-bindings.json').items():
 ck(sha(C/a['path'])==a['sha256'],'archive_sha:'+name);seen={}
 with tarfile.open(C/a['path'],'r|gz') as tf:
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'archive_safe:'+name);seen[m.name]=hashlib.sha256(tf.extractfile(m).read()).hexdigest()
 ck(seen==a.get('members',a.get('member_sha256')),'archive_inventory:'+name);rep['archives'][name]=len(seen)
 if name in ['native-v6','native-receipts-v6','gate-isolation-native-v6b','gate-isolation-receipts-v6b']:
  for n,h in seen.items():ck(sha(H/name/n)==h,'archive_current:'+name+n)
 if name=='prior-reviewed-risk-v3':
  ck(seen['release_manifest.json']==sha(B/'release_manifest.json'),'preserved_previousreviewed_manifest')
 if name=='prior-isolation-finding':
  ck(seen['independent-review.json']==sha(H/'independent-review-v3/independent-review.json'),'prior_signed_blocker_retained')
for dirname,manifest in [('native-v6','collection.json'),('native-receipts-v6','download-binding.json'),('gate-isolation-native-v6b','collection.json'),('gate-isolation-receipts-v6b','download-binding.json')]:
 for n,h in read(H/dirname/manifest)['sha256'].items():ck(sha(H/dirname/n)==h,'evidence_sha:'+dirname+n)
col=read(H/'native-v6/collection.json');rep['native']=[]
for role in ['author','nop','reset']:
 root=next((H/'native-v6').glob(f'episodes/CB-R2-033-{role}/jobs/*/*/steps'));scores=[int(p.read_text()) for p in sorted(root.glob('*/verifier/reward.txt'))];ck(scores==[int(role!='nop')]*14,'native14:'+role);rep['native'].append({'role':role,'scores':scores});proc=read(H/f'native-receipts-v6/episodes/CB-R2-033-{role}/process.json');compose=read(C/'environment/docker-compose.yaml')
 for n,subnet in proc['network_allocation']['networks'].items():compose['networks'][n]['ipam']={'config':[{'subnet':subnet}]}
 digest=hashlib.sha256(json.dumps(compose,indent=2).encode()).hexdigest()
 for n,h in col['server_task_snapshots'][f'episodes/CB-R2-033-{role}/CB-R2-033'].items():ck(h==(digest if n in ['environment/compose.json','environment/docker-compose.yaml'] else sha(O/n)),'exact_execution:'+role+n)
for label in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','private/reference/README.md','SOP-MAPPING.md']:ck((C/label).is_file(),'SOP:'+label)
for p in [H/'independent-review-v3/independent-review.json',W/'bounded-isolation-review.json']:
 for n,h in read(p)['evidence_sha256'].items():ck(sha(R/n)==h,'previousreview_binding:'+n)
root=next((H/'gate-isolation-native-v6b').glob('episodes/*/jobs/*/*/steps'));o=root/'stage-12/artifacts/workspace/output';ck((o/'calibration.json').read_bytes()==(o/'risk-approved/calibration.json').read_bytes(),'accepted_calibration_exact')
a=read(root/'stage-11/artifacts/trusted-state/after.json');b=read(root/'stage-12/artifacts/trusted-state/after.json');job=lambda s:next(x for x in s['doctypes']['Task'] if x['subject']=='C033 Risk / calibration');ck(job(a)['name']==job(b)['name'] and job(a)['status']=='Working' and job(b)['status']=='Completed','real_native_approval_transition')
rep.update(status='pass' if not rep['issues'] else 'needs_fix',candidate_manifest_sha256=sha(C/'release_manifest.json'),new_model_calls=0,long_horizon_accepted=False);(W/'composite-assembly-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
