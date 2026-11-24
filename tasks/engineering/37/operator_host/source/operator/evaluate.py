#!/usr/bin/env python3
"""Independent process verifies authoritative session, then reruns frozen inputs."""
import argparse
import json
from pathlib import Path
import broker

def evaluate(name):
    result=broker.dispatch(dict(action='verify',session=name))
    if not result['release']:
        return dict(goal_satisfied=False,status='HOLD_PROTOCOL',verification=result)
    _,_,container=broker.session(name)
    paused=broker.command(['docker','pause',container],timeout=30)
    if paused['returncode']: raise ValueError('cannot quiesce participant for independent replay')
    try:
        return evaluate_paused(name,result)
    finally:
        broker.command(['docker','unpause',container],timeout=30)

def evaluate_paused(name,result):
    directory,workspace,container,state=broker.state_for(name)
    runs=[]
    for entry in state['commits']:
        revision=entry['revision']
        output=directory/f'evaluation/r{revision}'
        replay=broker.native_private(directory/entry['private_source'],output,entry['notice'])
        if replay['returncode']:
            runs.append(dict(revision=revision,release=False,error=replay))
            continue
        fresh=broker.run.read(output/'run/result.json')
        same=fresh==entry['metrics']
        runs.append(dict(revision=revision,release=fresh.get('release',False),metrics_exact_match=same,
            metrics=fresh,artifacts=broker.run.manifest(output/'run')))
    broker.state_for(name)
    return dict(goal_satisfied=all(r.get('release') and r.get('metrics_exact_match') for r in runs),
                status='PASS' if all(r.get('release') and r.get('metrics_exact_match') for r in runs) else 'HOLD_REPLAY',
                clean_replays=runs,verification=result,model_score=None)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--session',required=True);p.add_argument('--output',required=True,type=Path)
    args=p.parse_args()
    try: result=evaluate(args.session)
    except Exception as e: result=dict(goal_satisfied=False,status='REJECTED',error=str(e))
    broker.run.write(args.output,result)
    print(json.dumps(result,sort_keys=True))
