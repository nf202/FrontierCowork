"""Replay the verified gold submission through the agent-facing workbench CLI."""
import json,subprocess,sys
plan=json.load(open('/solution/plan.json'))
def call(tool,args):
    p=subprocess.run(['cowork','call',tool,json.dumps(args,ensure_ascii=False)],capture_output=True,text=True)
    if p.returncode:print(tool,p.stdout[-800:],p.stderr[-400:],file=sys.stderr);raise SystemExit(1)
    return json.loads(p.stdout)
ids={};rev={}
for n,rnd in enumerate(plan,1):
    for act in rnd:
        a=dict(act['args'])
        if act['tool']=='update_record':a['id']=ids.get(a['id'],a['id']);a['revision']=rev[a['id']]
        r=call(act['tool'],a)
        if act['tool']=='create_record':ids[act['result_id']]=r['id'];rev[r['id']]=r['revision']
        elif act['tool']=='update_record':rev[r['id']]=r['revision']
    print('round',n,'actions',len(rnd),flush=True)
