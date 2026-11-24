import os,subprocess,json,time,sys
from pathlib import Path
root=Path(__file__).resolve().parent
os.environ['CWB_EVAL_API_BASE']='https://llm-gateway.example.com/v1'
os.environ['CWB_EVAL_API_KEY_FILE']='/cluster/home/fangzhouxiong/.config/coworkbench/eval20261030/key'
os.environ['LITELLM_LOCAL_MODEL_COST_MAP']='True'
os.environ['CWB_MODEL_ROUTE_HOST']='127.0.0.1'
os.environ['CWB_MODEL_ROUTE_PORT']='29447'
os.environ['CWB_MODEL_ROUTE_PROVIDER_HOST']='llm-gateway.example.com'
from allocate_episode_networks import allocate
from dirhash import dirhash
import hashlib
task=root/'CB-R2-010'
allocation=allocate(task,root.parent/'.r2-network-leases')
files={str(f.relative_to(task)):hashlib.sha256(f.read_bytes()).hexdigest() for f in task.rglob('*') if f.is_file()}
(root/'execution-binding.json').write_text(json.dumps({'network_allocation':allocation,'task_sha256':files,'harbor_checksum':dirhash(task,'sha256')},indent=2))
cmd=[sys.executable,str(root/'harness/harbor/run_model.py'),'--task',str(root/'CB-R2-010'),'--jobs-dir',str(root/'jobs'),'--job-name','astra010-standardization-v4-h11-serial1','--model','gpt-6-astra','--harbor',str(root/'harbor-model-local.sh')]
with (root/'launch-once.json').open('x') as f:json.dump({'command':cmd,'started_at':time.time()},f)
with (root/'pilot.log').open('x') as f:ret=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
(root/'launcher-result.json').write_text(json.dumps({'returncode':ret.returncode}))
