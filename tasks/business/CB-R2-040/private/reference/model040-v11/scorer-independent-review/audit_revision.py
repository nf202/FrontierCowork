from pathlib import Path
import json,hashlib,tarfile,re,difflib
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];M=H.parent/'model-measurement';C=R/'bench/business-real50-v2/construction/candidates/root040-equivalence-ready-v5/CB-R2-040';O=M/'astra040-resilience-v3-h11-serial1/CB-R2-040';E=M/'astra040-resilience-v3-h11-serial1-evidence';N=M/'astra040-resilience-v3-h11-serial1-native';D=H/'evidence-v5';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rep={'checks':0,'issues':[]};difftext=[]
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ready=read(H/'READY-FOR-REVIEW.json');ck(sha(C/'release_manifest.json')==ready['manifest_sha256'],'manifest_seal')
for n,h in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==h,'manifest:'+n)
for n,h in read(D/'download-binding.json')['sha256'].items():ck(sha(D/n)==h,'download:'+n)
orig=next(t['execution_sha256'] for t in read(M/'corpus-evaluation-h11-snapshot-v2.json')['tasks'] if t['task_id']=='CB-R2-040');new=read(C/'EXECUTION-FROZEN.json')['files'];changes={n for n in set(orig)|set(new) if orig.get(n)!=new.get(n)};delta=read(C/'private/scoring-delta.json')['changed_execution'];ck(changes==set(delta),'exact_delta');ck(all(n.startswith('tests/') or re.match(r'steps/stage-0[1-9]/tests/',n) for n in changes),'only_scoring')
for n,h in new.items():ck(sha(C/n)==h,'exec:'+n)
for prefix in ['tests']+[f'steps/stage-{s:02}/tests' for s in range(1,10)]:
 p=Path(prefix);context=(C/p/'context.sha256').read_text();names={line.split()[1] for line in context.splitlines()}|{'context.sha256'};tar=next((C/p/'verifier-payload').iterdir())
 with tarfile.open(tar) as tf:
  seen=set()
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'payload_member');seen.add(m.name);ck(tf.extractfile(m).read()==(C/p/m.name).read_bytes(),'payload:'+prefix+':'+m.name)
  ck(seen==names,'complete_payload:'+prefix)
 for line in context.splitlines():h,n=line.split();ck(sha(C/p/n)==h,'context:'+prefix+':'+n)
 for n in names-{'context.sha256'}:
  old=(O/p/n).read_text();current=(C/p/n).read_text()
  if current!=old:
   ck(n in (['change_records.py','verify.py'] if re.match(r'steps/stage-0[123]/',prefix) else ['evaluate.py']),'only_reviewed_source:'+prefix+':'+n);difftext.extend(difflib.unified_diff(old.splitlines(True),current.splitlines(True),fromfile=str(O/p/n),tofile=str(C/p/n)))
 for filename in ['Dockerfile','docker-compose.yaml']:
  # Context IDs/digests are the only packaging source changes.
  normalize=lambda s:re.sub(r'[a-f0-9]{20,64}','<SHA>',s)
  ck(normalize((O/p/filename).read_text())==normalize((C/p/filename).read_text()),'seal_only:'+prefix+':'+filename)
for name,a in read(C/'private/validation/equivalence-v5/archive-bindings.json').items():
 ck(sha(C/a['path'])==a['sha256'],'archive_sha:'+name);seen={}
 with tarfile.open(C/a['path'],'r|gz') as tf:
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'archive_member');seen[m.name]=hashlib.sha256(tf.extractfile(m).read()).hexdigest()
 ck(seen==a['members'],'archive_inventory:'+name)
rows=read(D/'controls/results.json');ck(len(rows)==73,'73controls');root=next(E.glob('jobs/*/*/steps'));nr=next(N.glob('jobs/*/*/steps'))
for r in rows:
 name=r['case'];p=D/'controls'/name;ev=read(p/'verifier/evaluation.json');ck(int((p/'verifier/reward.txt').read_text())==r['actual']==r['expected'] and r['matched'] and r['readonly_unchanged'] and r['original_unchanged'],'control_expected:'+name)
 for area,files in r['input_sha256'].items():
  for n,h in files.items():ck(sha(p/area/n)==h,'control_sha:'+name+':'+area+':'+n)
 if name.startswith('model-'):
  st=r['stage'];o=root/f'stage-{st:02}/artifacts/workspace/output';v=nr/f'stage-{st:02}/artifacts/trusted-state'
  for area,path in [('output',o),('trusted-state',v)]:
   for n,h in r['input_sha256'][area].items():ck(sha(path/n)==h,'unchanged_actual:'+name+area+n)
(W/'source.diff').write_text(''.join(difftext));rep.update(status='pass' if not rep['issues'] else 'needs_fix',controls=73,changed_execution_paths=len(changes),candidate_manifest_sha256=ready['manifest_sha256'],model_calls=0,fresh_resets=0);(W/'revision-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
