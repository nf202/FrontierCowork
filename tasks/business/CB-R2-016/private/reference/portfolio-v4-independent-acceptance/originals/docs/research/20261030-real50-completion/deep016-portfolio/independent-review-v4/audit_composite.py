from pathlib import Path
import json,hashlib,tarfile,re
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];C=R/'bench/business-real50-v2/construction/candidates/root016-portfolio-ready-v4/CB-R2-016';O=C.parents[1]/'root016-portfolio-v3/CB-R2-016';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[],'archives':{}}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ck(sha(C/'release_manifest.json')==read(H/'READY-FOR-REVIEW-v4.json')['manifest_sha256'],'manifest')
for n,h in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==h,'manifest:'+n)
a=read(O/'EXECUTION-FROZEN.json')['files'];b=read(C/'EXECUTION-FROZEN.json')['files'];delta={n for n in set(a)|set(b) if a.get(n)!=b.get(n)};ck(all(n.startswith('solution/') or re.match('steps/stage-(04|05|06|07|08|09|10)/solution/',n) for n in delta),'only_solution_delta')
for n,h in b.items():ck(sha(C/n)==h,'exec:'+n)
for n,h in a.items():
 if '/tests/' in n or '/workdir/' in n or n.startswith(('tests/','public/','environment/')):ck(b[n]==h,'gate_scorer_source_unchanged:'+n)
for name,d in read(C/'private/validation/portfolio-v4-complete/archive-bindings.json').items():
 ck(sha(C/d['path'])==d['sha256'],'archive:'+name);seen={}
 with tarfile.open(C/d['path'],'r|gz') as tf:
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'member_safe');seen[m.name]=hashlib.sha256(tf.extractfile(m).read()).hexdigest()
 ck(seen==d.get('members',d.get('member_sha256')),'archive_inventory:'+name);rep['archives'][name]=len(seen)
 local=H/('controls-v2-evidence' if name=='controls-v2' else name)
 if local.is_dir():
  for n,h in seen.items():ck(sha(local/n)==h,'archive_current:'+name+n)
for dirname,m in [('native-v4','collection.json'),('native-receipts-v4','download-binding.json')]:
 for n,h in read(H/dirname/m)['sha256'].items():ck(sha(H/dirname/n)==h,'download:'+dirname+n)
col=read(H/'native-v4/collection.json')
for role in ['author','nop','reset']:
 root=next((H/'native-v4').glob(f'episodes/CB-R2-016-{role}/jobs/*/*/steps'));scores=[int(p.read_text()) for p in sorted(root.glob('*/verifier/reward.txt'))];ck(scores==[int(role!='nop')]*10,'native10:'+role)
 snapshots=col['server_task_snapshots'][f'episodes/CB-R2-016-{role}/CB-R2-016']
 for n,h in snapshots.items():ck(sha(C/n)==h,'actual_execution:'+role+n)
for p in [H/'independent-review-v3/control-artifact-review.json',H/'independent-review-v3/independent-replay-results.json',H/'independent-review-v3/gate-isolation-review.json',H/'independent-review-v3/native-v3-semantic-review.json']:ck(p.is_file(),'retained_review:'+p.name)
for n,h in read(H/'independent-review-v3/gate-isolation-review.json')['evidence_sha256'].items():ck(sha(R/n)==h,'gateverdict_binding:'+n)
for n in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','private/reference/README.md']:ck((C/n).is_file(),'SOP:'+n)
rep.update(status='pass' if not rep['issues'] else 'needs_fix',candidate_manifest_sha256=sha(C/'release_manifest.json'),changed_execution_paths=sorted(delta),new_model_calls=0,long_horizon_accepted=False);(W/'composite-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
