import hashlib,json,subprocess,sys
from pathlib import Path
root=Path('/task');w=Path('/workspace');sub=w/'submission';sub.mkdir(exist_ok=True)
d=json.loads((root/'public/starter/design.json').read_text())
d['traffic'].update(green_ew_s=31,green_ns_s=24,yellow_s=5,all_red_s=3,tau=2.3,accel=1.2,sigma=0)
(sub/'design.json').write_text(json.dumps(d,indent=2)+'\n')
for branch in ['baseline_traffic','incident_traffic']:
    args=['/usr/bin/python3','-I','-S','/public/launch.py','--worker','traffic','--submission',str(sub),'--output',str(w/branch)]
    if branch=='incident_traffic':args+=['--events','/task/private/incident.json','--resume',str(w/'baseline_traffic')]
    subprocess.run(args,check=True)
    print(branch,(w/branch/'metrics.json').read_text(),flush=True)
