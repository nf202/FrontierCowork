from pathlib import Path
import hashlib,json,tarfile,tomllib,ast
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];B=R/'bench/business-real50-v2';C=B/'construction/candidates/root040-contingency-ready-v2/CB-R2-040';S=B/'construction/candidates/root040-contingency-v1/CB-R2-040';OLD=B/'tasks/CB-R2-040';V=C/'private/validation/contingency-v2';N=H/'native-v1';NB=H/'native-v1-bindings'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());inventory=lambda p:{str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file() and '__pycache__' not in f.parts}
rep={'checks':0,'issues':[],'native':[],'controls':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ck(sha(C/'release_manifest.json')=='5e5ce863b906c0162a33f3df2cf33b9947c21daa20564726172642fc76f6ad87','manifest')
for n,h in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==h,'manifest:'+n)
for n,h in read(C/'EXECUTION-FROZEN.json')['files'].items():ck(sha(C/n)==h,'execution:'+n)
for stage in range(1,10):ck(inventory(C/f'steps/stage-{stage:02}')==inventory(OLD/f'steps/stage-{stage:02}'),'first9_original:'+str(stage))
old_review=read(OLD/'private/construction-review.json');ck(old_review['status']=='pass' and old_review['independent_of_author'],'prior_review')
for n,h in old_review['evidence_sha256'].items():ck(sha(OLD/n)==h,'prior_signed_binding:'+n)
ck(inventory(C/'environment')==inventory(OLD/'environment'),'same_native_environment')
old=read(S/'EXECUTION-FROZEN.json')['files'];new=read(C/'EXECUTION-FROZEN.json')['files'];delta={n for n in old.keys()|new.keys() if old.get(n)!=new.get(n)}
ck(delta==set(read(V/'execution-delta.json')['changed']),'actual_v1_delta')
for n in delta:ck(n.startswith('tests/') or any(n.startswith(f'steps/stage-{s:02}/tests/') for s in range(10,15)),'scoring_only_v1_delta:'+n)
for name in ['tests','solution']:ck(inventory(C/name)==inventory(C/'steps/stage-14'/name),'root_alias:'+name)
for stage in range(10,15):
 p=C/f'steps/stage-{stage:02}';ck((H/'CONTRACT.md').read_text() in (p/'instruction.md').read_text(),'public_contract:'+str(stage));ck(sha(p/'instruction.md')==sha(p/'workdir/stage_instruction.md'),'setup_instruction:'+str(stage))
 ck(sha(p/'workdir/contingency.json')==sha(H/'contingency.json'),'public_spec:'+str(stage))
 ck(inventory(p/'tests')==inventory(H/f'scorer-v2/CB-R2-040/steps/stage-{stage:02}/tests'),'scorer_exact:'+str(stage))
 for name in ['reference.py','evaluate.py']:ck(sha(p/'tests'/name)==sha(H/name),'scorer_source:'+str(stage)+name)
 for name in ['solve.py','optimizer.py']:ck(sha(p/'solution'/name)==sha(H/name),'reference_source:'+str(stage)+name)
 setup=(p/'workdir/setup.sh').read_text();ck('python' not in setup and '/tests' not in setup and '/solution' not in setup,'public_only_setup:'+str(stage))
 for script in ['tests/evaluate.py','tests/reference.py','solution/solve.py','solution/optimizer.py']:ast.parse((p/script).read_text());ck(True,'syntax:'+str(stage)+script)
config=tomllib.loads((C/'task.toml').read_text());ck(len(config['steps'])==14,'14_steps');ck(config['verifier']['environment_mode']=='separate','separate_verifier')
for st,step in enumerate(config['steps'],1):ck(step['name']==f'stage-{st:02}' and step['verifier']['environment_mode']=='separate' and f'/trusted-state/stage-{st}.json' in step['verifier']['collect'][0]['command'],'trusted_observation:'+str(st))
for folder,manifest in [(N,'collection.json'),(NB,'download-binding.json'),(H/'controls-ready-evidence','download-binding.json'),(H/'controls-final-evidence','download-binding.json'),(H/'controls-launch-failure','download-binding.json')]:
 for n,h in read(folder/manifest)['sha256'].items():ck(sha(folder/n)==h,'download:'+folder.name+n)
for folder,a in read(V/'archive-bindings.json').items():
 ck(sha(C/a['path'])==a['sha256'],'archive:'+folder);members={}
 with tarfile.open(C/a['path'],'r|gz') as tar:
  for x in tar:
   ck(x.isfile() and x.name not in members and not Path(x.name).is_absolute() and '..' not in Path(x.name).parts,'archive_safe:'+folder);members[x.name]=hashlib.sha256(tar.extractfile(x).read()).hexdigest()
 ck(members==a['member_sha256'],'archive_members:'+folder)
 for n,h in members.items():ck(sha(H/folder/n)==h,'archive_original:'+folder+n)
collection=read(N/'collection.json')
for role in ['author','nop','reset']:
 job=next(j for j in collection['jobs'] if f'CB-R2-040-{role}/jobs/' in j['job']);trial=job['trials'][0];ck(job['error_count']==0 and trial['exception_info'] is None,'native_noexception:'+role);ck(len(trial['step_results'])==14,'native14:'+role)
 steps=next((N/job['job']).glob('CB-R2-040__*/steps'));scores=[]
 for st in range(1,15):
  step=steps/f'stage-{st:02}';ev=read(step/'verifier/evaluation.json');score=ev.get('reward',int(ev.get('strict_pass',False)));scores.append(score);ck(score==(0 if role=='nop' else 1),'native_score:'+role+str(st));ck(trial['step_results'][st-1]['exception_info'] is None,'phase_noexception:'+role+str(st))
  if role!='nop':ck(bool(ev['checks']) and all(c['passed'] for c in ev['checks']),'native_allchecks:'+role+str(st))
 key=trial['task_snapshot_key'];snap=collection['server_task_snapshots'][key]
 for n,h in snap.items():
  if n in ['environment/docker-compose.yaml','environment/compose.json']:
   ck(sha(NB/key/n)==h,'snapshot_allocated:'+role+n);a,b=read(S/n),read(NB/key/n)
   for obj in [a,b]:
    for net in obj.get('networks',{}).values():net.pop('ipam',None)
   ck(a==b,'only_network_allocation:'+role+n)
  else:ck(sha(S/n)==h,'native_frozen_execution:'+role+n)
 rep['native'].append({'role':role,'scores':scores,'task_checksum':trial['task_checksum'],'snapshot_key':key})
images=read(H/'controls-final-evidence/control-image-binding.json');allnames=[]
for folder,sub,total in [('controls-ready-evidence','ready',22),('controls-final-evidence','final',16)]:
 base=H/folder;rows=read(base/f'controls-{sub}/results.json');ck(len(rows)==total,'control_count:'+sub)
 for row in rows:
  name=row['case'];allnames.append(name);case=base/f'controls-{sub}'/name;ev=read(case/'verifier/evaluation.json');score=ev.get('reward',int(ev.get('strict_pass',False)))
  ck(row['matched'] and row['readonly_unchanged'] and row['original_unchanged'] and score==row['actual']==row['expected'],'control:'+name);ck(row['image_id']==images[str(row['stage'])]['image_id'],'control_image:'+name)
  for n,h in row['submitted_sha256'].items():ck(sha(case/'output'/n)==h,'submitted:'+name+n)
  source=Path(row['source_path']);relative=source.relative_to(Path(collection['source_root']))
  for n,h in row['source_sha256'].items():
   original=N/relative/n
   if original.is_file():ck(sha(original)==h,'control_native_original:'+name+n)
   else:
    ck(n=='workspace/instruction.md','only_instruction_not_collected:'+name+n)
    ck(sha(C/f'steps/stage-{row["stage"]:02}/instruction.md')==h,'server_recorded_instruction:'+name)
  rep['controls'].append({'case':name,'stage':row['stage'],'expected':row['expected'],'actual':score,'image_id':row['image_id'],'evidence':str(case.relative_to(R))})
ck(len(allnames)==len(set(allnames))==38,'38_distinct_controls')
for st,item in images.items():
 ck(item['architecture']=='amd64','image_arch:'+st);ck(inventory(C/f'steps/stage-{int(st):02}/tests')==item['source_context_sha256'],'image_context:'+st)
meta=read(C/'task.json');ck(not meta.get('long_horizon_accepted') and not meta.get('long_horizon_claim') and not meta.get('measurement_trial'),'no_false_current_modelclaim')
for name in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','SOP-MAPPING.md']:ck((C/name).is_file(),'SOP:'+name)
rep.update(status='pass' if not rep['issues'] else 'needs_fix',candidate_manifest_sha256=sha(C/'release_manifest.json'),execution_files=len(new),changed_scoring_paths_from_native=len(delta))
(W/'assembly-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k not in ['native','controls']}))
