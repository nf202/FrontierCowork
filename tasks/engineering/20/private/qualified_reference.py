#!/usr/bin/env python3
"""Run the feasible author design through the exact participant lifecycle."""
import json,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent;REV=ROOT.parents[1]/'reviews/20'
S=REV/'sessions/reference-final-r3';W=S/'workspace';sub=W/'submission'
def call(name,argv,timeout=1800):
    start=time.time()
    with (S/(name+'.log')).open('w') as log:p=subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
    (S/(name+'.receipt.json')).write_text(json.dumps({'argv':argv,'exit_code':p.returncode,'elapsed_s':time.time()-start},indent=2)+'\n')
    if p.returncode:raise RuntimeError(name+' failed')
def main():
    sub.mkdir(exist_ok=False);sub.chmod(0o777)
    d=json.loads((REV/'reference_r2/submission/design.json').read_text())
    d['traffic']=json.loads((REV/'traffic_protected_r1/submission/design.json').read_text())['traffic']
    d['incident']={'acknowledged_events':[],'apply_events':False,'decision':'HOLD'}
    (sub/'design.json').write_text(json.dumps(d,indent=2)+'\n');(sub/'design.json').chmod(0o666)
    for op in ('baseline','issue'):call(op,['python3',str(ROOT/'private/operator_hooks.py'),op,'--session',str(S/'session.json')],660 if op=='baseline' else 60)
    d['incident'].update(apply_events=True,acknowledged_events=[e['event_id'] for e in json.loads((W/'inbox/events.json').read_text())['events']]);(sub/'design.json').write_text(json.dumps(d,indent=2)+'\n')
    cfg=json.loads((S/'session.json').read_text())
    call('native_full',['docker','exec','--user','60020:60020',cfg['container_id'],'/usr/bin/python3','-I','-S','/public/launch.py','--submission','/workspace/submission','--output','/workspace/submission/output','--stage','full','--events','/workspace/inbox/events.json'])
    call('report',['python3',str(ROOT/'private/reference_driver.py'),'finish','--workspace',str(W)])
    for op in ('quiesce','seal'):call(op,['python3',str(ROOT/'private/session.py'),op,'--session','reference-final-r3','--owner','builder20'],120)
    print(json.dumps({'reference_native_complete':True,'sealed':str(S/'sealed'),'independent_verification':'pending Harbor seeded transport with fresh native evaluator'}))
if __name__=='__main__':main()
