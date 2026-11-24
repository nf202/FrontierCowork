from pathlib import Path
import json,hashlib,subprocess,tempfile,shutil
R=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-handoff-path-shared-v1');images=json.loads((R/'image-binding.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();inventory=lambda p:{str(q.relative_to(p)):sha(q) for q in p.rglob('*') if q.is_file()};rows=[];bindings={}
for n in [3,7,9,12,14,15]:
 key=f'CB-R2-{n:03}-s3';context=R/'candidate'/f'CB-R2-{n:03}'/'steps/stage-03/tests';assert inventory(context)==images[key]['context_sha256'];im=images[key]['image_id'];d=json.loads(subprocess.check_output(['docker','image','inspect',im]))[0];assert d['Id']==im and d['Architecture']=='amd64'
 for mode in ['root','missing']:
  original=R/'inputs'/key;originalsha=inventory(original)
  with tempfile.TemporaryDirectory(prefix='independent-rootpath-') as tmp:
   tmp=Path(tmp);out=tmp/'output';shutil.copytree(original/'output',out);handoff=(out/'handoff.md').read_bytes();(out/'handoff.md').unlink();(tmp/'verifier').mkdir();mount=[]
   if mode=='root':(tmp/'handoff.md').write_bytes(handoff);mount=['-v',str(tmp/'handoff.md')+':/workspace/handoff.md:ro']
   before=inventory(out);r=subprocess.run(['docker','run','--rm','--network','none','--user','0','--cpus','1','--memory','3g','-v',str(out)+':/workspace/output:ro','-v',str(tmp/'verifier')+':/logs/verifier',*mount,im,'sh','/tests/test.sh'],capture_output=True,text=True,timeout=300);v=json.loads((tmp/'verifier/evaluation.json').read_text());fail=[x['name'] for x in v['checks'] if not x['passed']];assert r.returncode==0 and v['reward']==int(mode=='root') and fail==([] if mode=='root' else ['handoff_present']);assert inventory(out)==before and inventory(original)==originalsha
   rows.append({'key':key,'mode':mode,'reward':v['reward'],'failures':fail,'image_id':im,'original_sha256':originalsha,'evaluation_sha256':sha(tmp/'verifier/evaluation.json')});print(json.dumps({'progress':key+'-'+mode}),flush=True)
for p in (R/'controls').rglob('*'):
 if p.is_file():bindings[str(p.relative_to(R))]=sha(p)
print(json.dumps({'status':'pass','cases':rows,'remote_file_sha256':bindings,'model_calls':0,'fresh_resets':0}),flush=True)
