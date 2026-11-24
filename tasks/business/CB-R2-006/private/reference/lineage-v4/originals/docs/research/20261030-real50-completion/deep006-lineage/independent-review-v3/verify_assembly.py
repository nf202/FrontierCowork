from pathlib import Path
import json,hashlib,tarfile
R=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parent;H=D.parent;B=R/'bench/business-real50-v2';T=B/'construction/candidates/root006-lineage-ready-v3/CB-R2-006';V2=B/'construction/candidates/root006-lineage-v2/CB-R2-006';BASE=B/'tasks/CB-R2-006';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());r={'checks':0,'issues':[],'archives':{}}
def ck(x,n):
 r['checks']+=1
 if not x:r['issues'].append(n)
ck(sha(T/'release_manifest.json')=='dd9eafc3205d5f25e931b7c63ff54041351b7abc4e56cbe0d85b444e8ce518cd','manifest_receipt')
for n,h in read(T/'release_manifest.json')['sha256'].items():ck(sha(T/n)==h,'manifest:'+n)
for n,h in read(T/'EXECUTION-FROZEN.json')['files'].items():ck(sha(T/n)==h,'frozen:'+n)
for stage in range(1,6):
 for p in (BASE/f'steps/stage-{stage:02}').rglob('*'):
  if p.is_file():ck(sha(p)==sha(T/p.relative_to(BASE)),'base_stage:'+str(p.relative_to(BASE)))
for folder,manifest in [('native-v2','collection.json'),('controls-v2','download-binding.json'),('revision-v3','download-binding.json')]:
 for n,h in read(H/folder/manifest)['sha256'].items():ck(sha(H/folder/n)==h,'download:'+folder+n)
col=read(H/'native-v2/collection.json')
for role in ['author','nop','reset']:
 process=read(H/f'controls-v2/episodes/CB-R2-006-{role}/process.json');compose=read(V2/'environment/docker-compose.yaml')
 for n,subnet in process['network_allocation']['networks'].items():compose['networks'][n]['ipam']={'config':[{'subnet':subnet}]}
 digest=hashlib.sha256(json.dumps(compose,indent=2).encode()).hexdigest()
 for n,h in col['server_task_snapshots'][f'episodes/CB-R2-006-{role}/CB-R2-006'].items():ck(h==(digest if n in ['environment/compose.json','environment/docker-compose.yaml'] else sha(V2/n)),'native_exact:'+role+n)
for prefix in ['environment','steps','public','solution','tests']:
 for p in (T/prefix).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts:continue
  n=str(p.relative_to(T))
  if not (V2/n).is_file() or sha(p)!=sha(V2/n):ck(any(n.startswith(f'steps/stage-{i:02}/tests/') for i in range(6,11)),'scorer_only_delta:'+n)
for folder,sub,count in [('controls-v2','boundary-controls-v2',27),('revision-v3','revision-controls-v3',39)]:
 rows=read(H/folder/sub/'results.json');ck(len(rows)==count,'control_count:'+folder)
 for row in rows:ck(row['matched'] and row['readonly_unchanged'] and row['original_unchanged'],'control:'+row['case'])
for name,binding in read(T/'private/validation/lineage-v3/archive-bindings.json').items():
 path=T/binding['path'];ck(sha(path)==binding['sha256'],'archive_hash:'+name);seen=set()
 with tarfile.open(path,'r|gz') as tar:
  for m in tar:
   ck(m.isfile() and m.name not in seen,'member_unique:'+name+m.name);seen.add(m.name);ck(hashlib.sha256(tar.extractfile(m).read()).hexdigest()==binding['member_sha256'][m.name],'member_bytes:'+name+m.name)
 ck(seen==set(binding['member_sha256']),'members:'+name);r['archives'][name]=len(seen)
spec=read(T/'environment/task/task_spec.json');old=read(BASE/'environment/task/task_spec.json');ck(set(spec['permissions'])-set(old['permissions'])=={'Issue'},'permission_added_only_issue');ck(set(old['permissions'])=={'Project','Task'},'old_permissions')
seed=(T/'environment/bootstrap/seed.py').read_text();ck("'submit':0,'cancel':0,'delete':0" in seed and "'email':0" in seed,'restricted_role_flags');ck(sha(T/'environment/bootstrap/seed.py')==sha(BASE/'environment/bootstrap/seed.py'),'seed_unchanged')
rights=(T/'rights.md').read_text();ck('CC BY 4.0' in rights and 'Daqing Chen' in rights and '10.24432/C5BW33' in rights,'rights_attribution')
r['status']='pass' if not r['issues'] else 'needs_fix';(D/'assembly-checks.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
