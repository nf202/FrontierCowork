from pathlib import Path
import json,hashlib,tarfile,tomllib
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];B=R/'bench/business-real50-v2';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ready=read(H/'016-READY-FOR-REVIEW.json');T=R/ready['candidate'];O=B/'tasks/CB-R2-016';V1=B/'construction/candidates/root016-handoff-witness-v1/CB-R2-016';V2=B/'construction/candidates/root016-handoff-witness-v2/CB-R2-016';checks=0;ev={}
def ck(v,n):
 global checks
 assert v,n;checks+=1
def bind(p):ev[str(p.relative_to(R))]=sha(p)
ck(sha(T/'release_manifest.json')==ready['manifest_sha256'],'ready_manifest')
for n,h in read(T/'release_manifest.json')['sha256'].items():ck(sha(T/n)==h,'manifest:'+n)
execution=read(T/'EXECUTION-FROZEN.json')['files'];ck(len(execution)==233 and execution==read(V2/'EXECUTION-FROZEN.json')['files'],'233exact_native_execution')
for n,h in execution.items():ck(sha(T/n)==h,'execution:'+n)
old=read(O/'EXECUTION-FROZEN.json')['files'];delta={n for n in set(old)|set(execution) if old.get(n)!=execution.get(n)}
for n in delta:ck(n=='task.toml' or n in ['environment/docker-compose.yaml','environment/compose.json','environment/witness/snapshot.py'] or n.startswith('tests/') or n.startswith('steps/') and '/tests/' in n,'only_declared_change:'+n)
a=tomllib.loads((O/'task.toml').read_text());b=tomllib.loads((T/'task.toml').read_text());ck(b['artifacts']==[{'source':'/workspace/handoff.md','service':'main'}]+a['artifacts'],'artifact_append');b['artifacts']=a['artifacts'];ck(a==b,'other_config_same')
a=read(O/'environment/docker-compose.yaml');b=read(T/'environment/docker-compose.yaml');ck(b['volumes'].pop('workspace')=={},'workspace_named');ck(b['services']['main']['volumes'].pop()=='workspace:/workspace','main_workspace');ck(b['services']['witness']['volumes'].pop()=={'type':'volume','source':'workspace','target':'/agent-workspace','read_only':True,'volume':{'nocopy':True}},'readonly_nocopy');b['services']['witness']['image']=a['services']['witness']['image'];ck(a==b,'no_other_runtime_change')
for s in range(1,11):
 c=T/f'steps/stage-{s:02}/tests';orig=O/f'steps/stage-{s:02}/tests';v1=V1/f'steps/stage-{s:02}/tests';code=(c/'evaluate.py').read_text()
 if s<=3:
  oldline="ck('handoff_present',bool(Path('/workspace/output/handoff.md').read_text().strip()))";newline="ck('handoff_present',any(p.is_file() and bool(p.read_text().strip()) for p in [Path('/workspace/output/handoff.md'),Path('/workspace/handoff.md')]))";ck((orig/'evaluate.py').read_text().replace(oldline,newline)==code,'path_predicate_only')
 else:
  oldexpr="'received_sha256':{n:prior['output_sha256'][n] for n in received}";newexpr="'received_sha256':{n:(sha(O/'portfolio-history/received-stage03'/n) if n=='handoff.md' and 'handoff_files' in prior else prior['output_sha256'][n]) for n in received}";ck((v1/'evaluate.py').read_text().replace(oldexpr,newexpr)==code,'v2_state_map_only')
 for n in ['test.sh','spec.json','phase.json','portfolio_math.py','native_calc.py']:
  if (orig/n).exists():ck((orig/n).read_bytes()==(c/n).read_bytes(),'same_business_module:'+n)
 image=read(H/'016-v2-evidence-static/image-binding.json')[str(c.relative_to(T))];ck({str(p.relative_to(c)):sha(p) for p in c.rglob('*') if p.is_file()}==image['sha256'],'actual_context')
 with tarfile.open(next(c.glob('verifier-payload/*.tar'))) as tar:
  for m in tar:ck(m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts,'safe_tar');ck(tar.extractfile(m).read()==(c/m.name).read_bytes(),'payload_exact')
for p in [T/'tests/evaluate.py',T/'tests/test.sh']:ck(p.read_bytes()==(T/'steps/stage-10/tests'/p.name).read_bytes(),'root_stage10')
archives=read(T/'private/validation/handoff-witness-ready-v2/archive-bindings.json')
for a in archives:
 p=T/a['path'];ck(sha(p)==a['sha256'],'archive_sha');seen=set()
 with tarfile.open(p,'r|gz') as tar:
  for m in tar:ck(m.isfile() and m.name not in seen and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts,'safe_archive');ck(hashlib.sha256(tar.extractfile(m).read()).hexdigest()==a['members'][m.name],'exact_archive_bytes');seen.add(m.name)
 ck(seen==set(a['members']),'archive_members');bind(p)
for name in ['016-v1-original-evidence','016-v2-evidence-static','016-v2-completion-evidence','016-workspace-probe-evidence']:
 E=H/name
 for n,h in read(E/'download-binding.json')['sha256'].items():ck(sha(E/n)==h,'actual_download:'+n);bind(E/n)
 bind(E/'download-binding.json')
for p in [Path(__file__),H/'016-READY-FOR-REVIEW.json',T/'release_manifest.json',T/'EXECUTION-FROZEN.json',H/'promote016_v2.py',H/'prepare016.py',H/'prepare016_v2.py']:bind(p)
(W/'assembly-review.json').write_text(json.dumps({'status':'pass','checks':checks,'changed_execution_paths':sorted(delta),'evidence_sha256':ev},indent=2)+'\n');print(checks,len(ev))
