from pathlib import Path
import json,hashlib,tarfile
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();C=R/read(H/'READY-FOR-REVIEW.json')['candidate'];E=H/'evidence';V=C/'private/validation/contract-v7';rep={'checks':0,'issues':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ck(sha(C/'release_manifest.json')=='8d5b212d5ffb97dc7beba59cc6e10db9145621b2c94183875d33c96634633bf2','manifest')
for n,d in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==d,'manifest:'+n)
b=read(H/'candidate-binding.json')
for n,d in b['sha256'].items():ck(sha(H/n)==d,'candidate:'+n);ck(sha(C/Path(n).relative_to('candidate/CB-R2-033'))==d,'candidate_assembly:'+n)
snap=read(R/'docs/research/20261030-real50-completion/model-measurement/corpus-evaluation-h12-snapshot-v1.json');old=next(t['execution_sha256'] for t in snap['tasks'] if t['task_id']=='CB-R2-033');new=read(C/'EXECUTION-FROZEN.json')['files'];delta=read(V/'execution-delta.json');ck(delta['original_frozen_execution_sha256']==old,'original_execution');ck(delta['current_execution_sha256']==new,'current_execution');observed={n for n in old.keys()|new.keys() if old.get(n)!=new.get(n)};ck(observed==set(delta['changed']) and len(observed)==48,'delta_exact')
for n in observed:ck(any(n.startswith(f'steps/stage-{s:02}/tests/') for s in range(7,15)),'scorer_only:'+n)
for n,h in new.items():ck(sha(C/n)==h,'execution:'+n)
for n,h in old.items():
 if n not in observed:ck(sha(C/n)==h,'unchanged:'+n)
for n,h in read(E/'download-binding.json')['sha256'].items():ck(sha(E/n)==h,'download:'+n)
archive=read(V/'archive-binding.json');ck(sha(C/archive['path'])==archive['sha256'],'archive_sha');seen={}
with tarfile.open(C/archive['path'],'r|gz') as tar:
 for x in tar:
  ck(x.isfile() and x.name not in seen and '..' not in Path(x.name).parts and not Path(x.name).is_absolute(),'archive_safe');seen[x.name]=hashlib.sha256(tar.extractfile(x).read()).hexdigest()
ck(seen==archive['members'],'archive_inventory')
for n,h in seen.items():ck(sha(E/n)==h,'archive_local:'+n)
controls=read(E/'controls/results.json');ck(len(controls)==21 and read(E/'controls/complete.json')['all_expected'],'21_controls')
model=R/'docs/research/20261030-real50-completion/model-measurement/astra033-risk-v6-h12-serial1-evidence';native=R/'docs/research/20261030-real50-completion/model-measurement/astra033-risk-v6-h12-serial1-native';independent=read(W/'actual-independent-replays.json')
for row in controls:
 name=row['case'];ck(row['matched'] and row['readonly_unchanged'] and row['original_unchanged'] and row['actual']==row['expected'],'control:'+name)
 ev=read(E/f'controls/{name}/verifier/evaluation.json');ck(ev['reward']==row['actual'],'control_eval:'+name)
 for n,h in row['submitted_sha256'].items():ck(sha(E/f'controls/{name}/output'/n)==h,'submission:'+name+':'+n)
 if row['role']=='model':
  for n,h in row['source_sha256'].items():
   root=native if n.startswith('trusted-state/') else model
   art=next(root.glob(f'jobs/*/*/steps/stage-{row["stage"]:02}/artifacts'));ck(sha(art/n)==h,'actual_model_source:'+name+':'+n)
 if name.startswith('model'):
  expected=next(r for r in independent['image_payloads'] if r['stage']==row['stage']);ck(expected['image_id']==row['image_id'],'independent_image:'+name)
for n in ['release_manifest.json','task.json','reset_report.json','review.md','EXECUTION-FROZEN.json','private/construction-review.json']:
 p=R/'bench/business-real50-v2/tasks/CB-R2-033'/n;ck(sha(p)==sha(V/'before-v7'/n),'prior_record_unchanged:'+n)
rep.update(status='pass' if not rep['issues'] else 'needs_fix',manifest_sha256=sha(C/'release_manifest.json'),controls=21,archive_members=len(seen),execution_files=len(new),scoring_delta_paths=len(observed),model_calls=0,new_resets=0);(W/'assembly-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
