from pathlib import Path
import subprocess,json,tempfile,shutil,hashlib
R=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-root016-handoff-witness-v2');read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();images=read(R/'image-binding.json');WIT=images['environment/witness']['image_id'];VER=images['steps/stage-04/tests']['image_id'];source=R/'archive-controls-v2/baseline';reports=[]
for case in ['baseline','changed_root','missing_root','wrong_archive','both_different','both_missing_one_original']:
 with tempfile.TemporaryDirectory(prefix='independent-016-root-') as temp:
  d=Path(temp);shutil.copytree(source/'output',d/'output');shutil.copytree(source/'workspace',d/'workspace');shutil.copytree(source/'trusted-state',d/'trusted-state');(d/'verifier').mkdir();expected=case in ['baseline','both_different'];target=None
  if case=='changed_root':(d/'workspace/handoff.md').write_text('changed');target='original:handoff.md'
  if case=='missing_root':(d/'workspace/handoff.md').unlink();target='original:handoff.md'
  if case=='wrong_archive':(d/'output/portfolio-history/received-stage03/handoff.md').write_text('wrong');target='received:handoff.md'
  if case.startswith('both_'):
   (d/'output/handoff.md').write_text('Second lawful, separate received handoff.\n');snap=subprocess.check_output(['docker','run','--rm','--network','none','-v',str(d/'output')+':/output:ro','-v',str(d/'workspace')+':/agent-workspace:ro',WIT,'python3','/runtime/snapshot.py']);q=json.loads(snap);prior=read(d/'trusted-state/stage-3.json');prior['handoff_files']=q['handoff_files'];(d/'trusted-state/stage-3.json').write_text(json.dumps(prior))
   if case=='both_missing_one_original':(d/'output/handoff.md').unlink();target='original:handoff.md'
  snap=subprocess.check_output(['docker','run','--rm','--network','none','-v',str(d/'output')+':/output:ro','-v',str(d/'workspace')+':/agent-workspace:ro',WIT,'python3','/runtime/snapshot.py']);(d/'trusted-state/after.json').write_bytes(snap)
  result=subprocess.run(['docker','run','--rm','--network','none','--cpus','1','--memory','3g','-v',str(d/'output')+':/workspace/output:ro','-v',str(d/'trusted-state')+':/trusted-state:ro','-v',str(d/'verifier')+':/logs/verifier',VER,'sh','/tests/test.sh'],capture_output=True,text=True,timeout=300);q=read(d/'verifier/evaluation.json');failed=[x['name'] for x in q['checks'] if not x['passed']];assert result.returncode==0 and q['reward']==int(expected),(case,failed);assert (not failed if expected else target in failed),(case,failed);reports.append({'case':case,'reward':q['reward'],'failures':failed,'witness_sha256':sha(d/'trusted-state/after.json'),'evaluation_sha256':sha(d/'verifier/evaluation.json')});print(json.dumps({'progress':case}),flush=True)
# Read-only comparison against exact uploaded contexts and actual image IDs.
for name,b in images.items():
 assert {str(p.relative_to(R/'CB-R2-016'/name)):sha(p) for p in (R/'CB-R2-016'/name).rglob('*') if p.is_file()}==b['sha256'];q=json.loads(subprocess.check_output(['docker','image','inspect',b['image_id']]))[0];assert q['Architecture']=='amd64' and q['Id']==b['image_id']
print(json.dumps({'status':'pass','cases':reports,'image_contexts':11,'scope':'Six independent actual witness+scorer controls. Both-present differing original texts preserve both originals and permit either genuine archived text; no arbitrary output preference imposed.','model_calls':0}),flush=True)
