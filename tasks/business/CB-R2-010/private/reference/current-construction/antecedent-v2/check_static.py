from pathlib import Path
import json,hashlib,tarfile,tomllib
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'visual010/independent-review-v2';OLD=R/'bench/business-real50-v2/tasks/CB-R2-010';T=R/'bench/business-real50-v2/construction/candidates/standard-v2-visual010-v2/CB-R2-010';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[];bindings={}
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
def unchanged(rel):
 ck('unchanged:'+rel,h(OLD/rel)==h(T/rel));bindings[rel]=h(T/rel)
for rel in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','task.json','task.toml','instruction.md','prompt.md']:ck('SOP-file:'+rel,(T/rel).is_file())
ck('independent-reference-retained',(T/'private/reference/model010-v11/model-evidence/independent-review/source-native-review.json').is_file())
for prefix in ['public/input','environment/input','solution']:
 for p in (OLD/prefix).rglob('*'):
  if p.is_file() and p.name!='contract.md':unchanged(str(p.relative_to(OLD)))
for rel in ['rights.md','environment/Dockerfile']:unchanged(rel)
source=json.loads((T/'source_record.json').read_text());prior=json.loads((OLD/'source_record.json').read_text());ck('source-metadata-no-change',{k:v for k,v in source.items() if k!='constructed'}=={k:v for k,v in prior.items() if k!='constructed'});ck('visual-edit-disclosed',len(source['constructed'])==len(prior['constructed'])+1 and source['constructed'][:-1]==prior['constructed'] and 'native chart relocation' in source['constructed'][-1]);ck('source-excerpt-binding',h(T/source['distributed_excerpt'])==source['distributed_excerpt_sha256'])
for rel in ['instruction.md','prompt.md','environment/instruction.md','public/input/contract.md','environment/input/contract.md']:
 text=(T/rel).read_text();ck('contract-additive:'+rel,text.startswith((OLD/rel).read_text()) and 'Two visual review cycles' in text and 'not proof of inspection' in text and 'No exact prose or pixel coordinates' in text)
for i in range(1,7):
 prefix=f'steps/stage-{i:02}'
 for part in ['solution','tests','workdir']:
  for p in (OLD/prefix/part).rglob('*'):
   if not p.is_file() or '__pycache__' in p.parts:continue
   rel=str(p.relative_to(OLD));local=str(p.relative_to(OLD/prefix/part))
   changed=(part=='tests' and i>=2 and (local in ['test.sh','Dockerfile','docker-compose.yaml','context.sha256'] or local.startswith('verifier-payload/'))) or (part=='workdir' and i in [2,5] and local in ['setup.sh','stage_instruction.md'])
   if not changed:unchanged(rel)
 if i in [2,5]:
  setup=(T/prefix/'workdir/setup.sh').read_text();ck('exact-feedback-setup:'+str(i),setup==(OLD/prefix/'workdir/setup.sh').read_text()+f'python3 "$HERE/visual_feedback.py" --stage {i}\n');ck('feedback-script-copy:'+str(i),h(T/prefix/'workdir/visual_feedback.py')==h(N/'visual010_feedback.py'))
  ck('active-visual-contract:'+str(i),'Two visual review cycles' in (T/prefix/'instruction.md').read_text() and 'Two visual review cycles' in (T/prefix/'workdir/stage_instruction.md').read_text())
 if i>=2:
  ck('exact-appended-grader:'+str(i),(T/prefix/'tests/test.sh').read_text()==(OLD/prefix/'tests/test.sh').read_text()+'python3 /tests/visual_layout.py\n');ck('visual-script-copy:'+str(i),h(T/prefix/'tests/visual_layout.py')==h(N/'visual010_layout.py'));payloads=list((T/prefix/'tests/verifier-payload').glob('*.tar'));ck('one-sealed-payload:'+str(i),len(payloads)==1)
  with tarfile.open(payloads[0]) as tar:
   for m in tar.getmembers():
    if m.isfile():ck('sealed-context:'+str(i)+':'+m.name,tar.extractfile(m).read()==(T/prefix/'tests'/m.name.lstrip('./')).read_bytes())
  for line in (T/prefix/'tests/context.sha256').read_text().splitlines():
   sha,rel=line.split('  ',1);ck('context-sha:'+str(i)+':'+rel,h(T/prefix/'tests'/rel)==sha)
meta=json.loads((T/'task.json').read_text());ck('no-acceptance-claims',meta['features_accepted']==[] and meta['long_horizon_claim'] is False and meta['long_horizon_accepted'] is False and meta['current_version_model_runs']==0 and meta['visual_cycle_stages']==[2,5]);config=tomllib.loads((T/'task.toml').read_text());ck('six-stages',len(config['steps'])==6 and config['verifier']['environment_mode']=='separate');ck('agent-timeouts-removed',all('timeout_sec' not in c.get('agent',{}) for c in [config]+config['steps']));docker=(T/'environment/Dockerfile').read_text();ck('solver-image-no-author-grader-copy',not any(x in docker for x in ['COPY solution','COPY tests','COPY private']));ck('untrusted-feedback-observation-status',"'solver_image_observation': 'not_measured'" in (N/'visual010_feedback.py').read_text());ck('geometry-is-explicit-limited-screen','visual semantics require image review' in (N/'visual010_layout.py').read_text())
report={'status':'accepted_with_conditions' if all(x['passed'] for x in checks) else 'needs_fix','scope':'Only original-to-visual-v2 active source/author/grader delta, SOP minimum files and scoped metadata. Native/visual/controls separately reviewed.','checks':checks,'check_count':len(checks),'unchanged_active_bindings':bindings,'candidate_modified_bindings':{str(p.relative_to(T)):h(p) for p in T.rglob('*') if p.is_file() and not any(x in p.parts for x in ['private','validation','__pycache__'])},'inherited_source_review_sha256':h(T/'private/reference/model010-v11/model-evidence/independent-review/source-native-review.json'),'model_calls':0};(O/'static-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(checks),[x for x in checks if not x['passed']][:12])
