from pathlib import Path
import subprocess,json,hashlib
ctx=Path('/shared/CoworkBench/03_Business_Operations/_work/20261031-root040-contingency-v1/CB-R2-040/environment')
image='coworkbench/reviewer-r2-040-main:20261031-v2'
p=subprocess.run(['docker','build','--pull=false','--network','none','-t',image,str(ctx)],capture_output=True,text=True,timeout=120)
assert p.returncode==0,p.stdout+p.stderr
info=json.loads(subprocess.check_output(['docker','image','inspect',image]))[0]
code="from pathlib import Path;import os,json,openpyxl,shutil;p=Path;print(json.dumps({'uid':os.getuid(),'tests_files':[str(f) for f in p('/tests').rglob('*') if f.is_file()],'solution_files':[str(f) for f in p('/solution').rglob('*') if f.is_file()],'trusted_state_visible':p('/trusted-state').exists(),'runtime_visible':p('/runtime').exists(),'docker_socket_visible':p('/var/run/docker.sock').exists(),'openpyxl':openpyxl.__version__,'soffice':bool(shutil.which('soffice'))}))"
result=json.loads(subprocess.check_output(['docker','run','--rm','--network','none','--pull','never','--entrypoint','python3',info['Id'],'-c',code],timeout=60))
assert info['Architecture']=='amd64' and result['uid']==1000 and not result['tests_files'] and not result['solution_files'] and not result['trusted_state_visible'] and not result['runtime_visible'] and not result['docker_socket_visible'] and result['soffice']
print(json.dumps({'status':'pass','image_id':info['Id'],'architecture':info['Architecture'],'Dockerfile_sha256':hashlib.sha256((ctx/'Dockerfile').read_bytes()).hexdigest(),'probe':result,'scope':'Fresh isolated build of exact main Dockerfile and read-only image inspection. Original episodes ended and declared main image tag unavailable after cleanup; not retrospective container inspection. No native reset or model call.'}))
