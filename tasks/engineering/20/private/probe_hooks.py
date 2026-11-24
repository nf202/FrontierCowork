import hashlib,json,subprocess,time
from pathlib import Path
root=Path(__file__).resolve().parent.parent
review=root.parents[1]/'reviews/20/hook_probe'
w=review/'workspace';s=review/'operator';w.mkdir(parents=True,exist_ok=False);w.chmod(0o777);s.mkdir()
sub=w/'submission';sub.mkdir();sub.chmod(0o777)
d=json.loads((root.parents[1]/'reviews/20/reference_r2/submission/design.json').read_text());d['incident']={'acknowledged_events':[],'apply_events':False,'decision':'HOLD'}
(sub/'design.json').write_text(json.dumps(d,indent=2)+'\n')
image=subprocess.check_output(['docker','image','inspect','riverbend20-main:20261012','--format','{{.Id}}'],text=True).strip()
argv=['docker','run','-d','--pull=never','--platform','linux/amd64','--name','replacement20-hooks-probe','--label','replacement20.session=qualification-hooks-r1','--label','replacement20.owner=builder20','--user','60020:60020','--cpus','1','--memory','1536m','--pids-limit','128','--network','none','-v',str((root/'public').resolve())+':/public:ro','-v',str(w.resolve())+':/workspace',image]
cid=subprocess.check_output(argv,text=True).strip();cfg={'container_id':cid,'image_id':image,'session_id':'qualification-hooks-r1','owner_id':'builder20','workspace':str(w.resolve()),'operator_state':str(s.resolve()),'status':'RUNNING'}
(review/'session.json').write_text(json.dumps(cfg,indent=2)+'\n')
receipts=[]
try:
    for op in ('baseline','issue'):
        start=time.time();cmd=['python3',str(root/'private/operator_hooks.py'),op,'--session',str(review/'session.json')]
        p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=660 if op=='baseline' else 60)
        receipts.append({'operation':op,'argv':cmd,'elapsed_s':time.time()-start,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
        (review/'operations.json').write_text(json.dumps(receipts,indent=2)+'\n')
        if p.returncode:raise RuntimeError(op+' failed: '+p.stderr)
    # Exercise protection under the actual solver UID.
    p=subprocess.run(['docker','exec','--user','60020:60020',cid,'/bin/sh','-c','test ! -w /public && test ! -w /run/riverbend-authority && test ! -w /run/riverbend-authority/authority.json && test -r /workspace/inbox/events.json && test ! -e /task'],capture_output=True,text=True)
    receipts.append({'operation':'unprivileged_protection','returncode':p.returncode})
    assert p.returncode==0
finally:
    p=subprocess.run(['docker','stop','--time','5',cid],capture_output=True,text=True)
    receipts.append({'operation':'stop_exact_cid','returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    (review/'operations.json').write_text(json.dumps(receipts,indent=2)+'\n')
    subprocess.run(['docker','rm',cid],check=True)
print(json.dumps({'passed':all(r['returncode']==0 for r in receipts),'container_id':cid,'operations':str(review/'operations.json')}))
