import hashlib,json,subprocess,sys
from pathlib import Path
root=Path('/task');w=Path('/workspace');sub=w/'submission'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def call(args):subprocess.run(args,check=True)
call(['/usr/bin/python3','-I','-S','/public/launch.py','--submission',str(sub),'--output',str(w/'baseline'),'--stage','baseline'])
proof=w/'proof.json';proof.write_text(json.dumps({'completed':True,'native_exit_code':0,'checkpoint_sha256':sha(w/'baseline/checkpoint.json'),'design_sha256':sha(sub/'design.json')}))
sys.path.insert(0,'/task/private')
from issue_event import issue
issue(w,Path('/public'),w/'authority.json',proof)
d=json.loads((sub/'design.json').read_text());d['incident'].update(apply_events=True,acknowledged_events=[e['event_id'] for e in json.loads((w/'inbox/events.json').read_text())['events']]);(sub/'design.json').write_text(json.dumps(d,indent=2)+'\n')
call(['/usr/bin/python3','-I','-S','/public/launch.py','--submission',str(sub),'--output',str(sub/'output'),'--stage','full','--events',str(w/'inbox/events.json')])
