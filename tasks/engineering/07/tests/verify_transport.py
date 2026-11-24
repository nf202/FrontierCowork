"""New transport binding around the unchanged original scientific disposition."""
import hashlib,json,re,stat,runpy
from pathlib import Path
p=Path('/run/cowork-authority');logs=Path('/logs/verifier');logs.mkdir(parents=True,exist_ok=True)
try:
 if (p/'INFRA_ERROR.json').exists():raise RuntimeError('authority infrastructure failed')
 transport=json.loads((p/'TRANSPORT.json').read_text());binding=json.loads((p/'binding.json').read_text());grade=json.loads((p/'grade.json').read_text());expected=json.loads(Path('/tests/EXPECTED_SOURCE.json').read_text())
 assert transport['schema']=='compose-authority-export/v2' and transport['origin_service']=='authority' and transport['final_candidate_processes_frozen'] is True and transport['independent_physics_unchanged'] is True
 assert transport['grade_sha256']==hashlib.sha256((p/'grade.json').read_bytes()).hexdigest() and transport['binding_sha256']==hashlib.sha256((p/'binding.json').read_bytes()).hexdigest()
 assert binding['schema']=='cowork-isolated-authority-binding/v2' and re.fullmatch('[0-9a-f]{32}',binding['nonce']) and binding['authority_origin']=='isolated-compose-service' and binding['docker_socket_exposed'] is False and binding['container_id_claimed'] is True and re.fullmatch('[0-9a-f]{64}',binding['container_id']) and binding['identity_origin']=='root-startup-kernel-mountinfo/v1' and binding['external_docker_inspect_claimed'] is False
 for key in ('private_handler_sha256','private_evaluator_sha256','public_freeze_sha256'):assert binding[key]==expected[key]
 assert binding['declared_runtime_config']==expected['declared_runtime_config']
 assert grade['binding']==binding and grade['valid'] is True and grade['authority']=='same-trial-host-native-replay/v1'
 score=grade['score'];assert type(score) in (int,float) and score in (0,1)
 actual={}
 for f in sorted(Path('/workspace').rglob('*')):
  s=f.lstat()
  if stat.S_ISDIR(s.st_mode):continue
  if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1:score=0;break
  actual[f.relative_to('/workspace').as_posix()]=hashlib.sha256(f.read_bytes()).hexdigest()
 if actual!=grade['workspace_hashes']:score=0;grade['artifact_changed_after_final_native_replay']=True
 # Exactly the same explicit root-level manual-review disposition as original verifier.
 details=grade.get('details',{});pending=score==1 and isinstance(details,dict) and (details.get('manual_review_required') is True or details.get('scientific_review_status') in ('pending','required'))
 if pending:(logs/'result.json').write_text(json.dumps({'evaluation_status':'scientific_review_pending','score':None,'details':grade},indent=2)+'\n')
 else:
  (logs/'result.json').write_text(json.dumps({'evaluation_status':'scored','score':score,'details':grade,'transport_revision':'isolated-compose-authority/v2'},indent=2)+'\n');(logs/'reward.txt').write_text(str(int(score))+'\n')
except Exception as exc:
 (logs/'infra_error.json').write_text(json.dumps({'evaluation_status':'invalid','score':None,'type':type(exc).__name__,'message':str(exc)},indent=2)+'\n');raise SystemExit(125)
