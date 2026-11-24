import subprocess,json
image='coworkbench/r2-cb-r2-040-solver:c9fd13d43781-amd64'
info=json.loads(subprocess.check_output(['docker','image','inspect',image]))[0]
code="from pathlib import Path;import os,json,openpyxl,shutil;p=Path;print(json.dumps({'uid':os.getuid(),'tests_files':[str(f) for f in p('/tests').rglob('*') if f.is_file()],'solution_files':[str(f) for f in p('/solution').rglob('*') if f.is_file()],'trusted_state_visible':p('/trusted-state').exists(),'runtime_visible':p('/runtime').exists(),'docker_socket_visible':p('/var/run/docker.sock').exists(),'openpyxl':openpyxl.__version__,'soffice':bool(shutil.which('soffice'))}))"
result=json.loads(subprocess.check_output(['docker','run','--rm','--network','none','--pull','never','--entrypoint','python3',info['Id'],'-c',code],timeout=60))
assert info['Architecture']=='amd64' and result['uid']==1000 and not result['tests_files'] and not result['solution_files'] and not result['trusted_state_visible'] and not result['runtime_visible'] and not result['docker_socket_visible'] and result['soffice']
print(json.dumps({'status':'pass','image_id':info['Id'],'architecture':info['Architecture'],'probe':result,'scope':'Fresh image read-only inspection; actual native episodes already ended, not retrospective container filesystem inspection.'}))
