from pathlib import Path
import json,hashlib,subprocess,tempfile
W=Path('/shared/CoworkBench/03_Business_Operations/_work');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rows={}
for label,base,selected in [('original',W/'20261031-root016-handoff-witness-v1',['episodes','native-controls.json','image-binding.json']),('current',W/'20261031-root016-handoff-witness-v2',['episodes','archive-controls-v2','frozen-regrades','image-binding.json','complete.json','native-controls.json']),('probe',W/'20261031-root016-handoff-witness-v1',['workspace-probe-v2.json'])]:
 for rel in selected:
  p=base/rel
  for q in ([p] if p.is_file() else p.rglob('*')):
   if q.is_file():rows[label+'/'+str(q.relative_to(base))]=sha(q)
images=json.loads((W/'20261031-root016-handoff-witness-v2/image-binding.json').read_text());im=images['environment/witness']['image_id']
with tempfile.TemporaryDirectory(prefix='independent016permissions-') as tmp:
 d=Path(tmp);(d/'output').mkdir();(d/'workspace').mkdir();(d/'workspace/handoff.md').write_text('real root bytes');cmd=['docker','run','--rm','--network','none','-v',str(d/'output')+':/output:ro','-v',str(d/'workspace')+':/agent-workspace:ro',im]
 code="from pathlib import Path;import json\ntry:Path('/agent-workspace/handoff.md').write_text('bad')\nexcept OSError as e:print(json.dumps({'errno':e.errno}))\nelse:raise AssertionError('writable witness')"
 denied=json.loads(subprocess.check_output(cmd+['python3','-c',code]));assert denied['errno']==30;assert (d/'workspace/handoff.md').read_text()=='real root bytes';(d/'workspace/handoff.md').unlink();(d/'workspace/handoff.md').symlink_to('/etc/passwd');r=subprocess.run(cmd+['python3','/runtime/snapshot.py'],capture_output=True,text=True);assert r.returncode!=0 and 'Handoff symlink' in r.stderr
print(json.dumps({'status':'pass','remote_sha256':rows,'independent_readonly_errno':30,'independent_symlink_rejected':True,'model_calls':0}))
