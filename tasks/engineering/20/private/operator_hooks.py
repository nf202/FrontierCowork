#!/usr/bin/env python3
"""Fixed host operations, called only by the lifecycle owner's serialized API."""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['baseline','issue']);p.add_argument('--session',type=Path,required=True);a=p.parse_args()
    cfg=json.loads(a.session.read_text());cid=cfg['container_id'];workspace=Path(cfg['workspace']).resolve();state=Path(cfg['operator_state']).resolve()
    if len(cid)!=64 or any(c not in '0123456789abcdef' for c in cid):raise ValueError('full CID required')
    if cfg.get('status') not in ('READY','RUNNING','ACTIVE'):raise ValueError('terminal or unknown session')
    if not cfg.get('session_id') or not cfg.get('owner_id'):raise ValueError('owner identity required')
    if any((state/n).exists() for n in ('TERMINAL.json','SEALED.json','STOPPED.json')):raise ValueError('terminal session')
    info=json.loads(subprocess.check_output(['docker','inspect',cid]))[0]
    if info['Id']!=cid or not info['State']['Running']:raise ValueError('wrong or stopped container')
    if not cfg.get('image_id','').startswith('sha256:') or info['Config']['Image']!=cfg['image_id']:raise ValueError('immutable image identity mismatch')
    if info['Config']['Labels'].get('replacement20.session')!=cfg['session_id'] or info['Config']['Labels'].get('replacement20.owner')!=cfg['owner_id']:raise ValueError('container owner labels')
    mounts={m['Destination']:m for m in info['Mounts']}
    if Path(mounts['/workspace']['Source']).resolve()!=workspace or mounts['/public']['RW'] or Path(mounts['/public']['Source']).resolve()!=ROOT/'public':raise ValueError('incorrect public mount allowlist')
    if set(mounts)-{'/workspace','/public','/tmp','/run/riverbend-authority'}:raise ValueError('unexpected solver mount')
    state.mkdir(parents=True,exist_ok=True)
    if a.operation=='baseline':
        if (workspace/'baseline').exists() or (state/'baseline_proof.json').exists():raise ValueError('baseline already exists; fresh episode required')
        argv=['docker','exec','--user','60020:60020',cid,'/usr/bin/python3','-I','-S','/public/launch.py','--submission','/workspace/submission','--output','/workspace/baseline','--stage','baseline']
        proc=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=600)
        (state/'baseline.log').write_text(proc.stdout)
        if proc.returncode:raise RuntimeError('baseline native execution failed; '+proc.stdout[-3000:])
        proof={'completed':True,'native_exit_code':proc.returncode,'checkpoint_sha256':sha(workspace/'baseline/checkpoint.json'),'design_sha256':sha(workspace/'submission/design.json'),'container_id':cid,'session_id':cfg['session_id'],'owner_id':cfg['owner_id']}
        (state/'baseline_proof.json').write_text(json.dumps(proof,indent=2)+'\n')
        print(json.dumps({'completed':True,'checkpoint':'/workspace/baseline/checkpoint.json','checkpoint_sha256':proof['checkpoint_sha256']}))
    else:
        from issue_event import issue
        proof=json.loads((state/'baseline_proof.json').read_text())
        if any(proof[k]!=cfg[k] for k in ('container_id','session_id','owner_id')):raise ValueError('proof belongs to another session')
        result=issue(workspace,ROOT/'public',state/'authority.json',state/'baseline_proof.json')
        # The issued receipt contains no unreleased event or grading information.
        # Protect its container copy outside every participant-writable directory
        # so Harbor's artifact transfer can carry the authentic issuance record.
        install="from pathlib import Path;import sys;p=Path('/run/riverbend-authority');p.mkdir(mode=0o755,exist_ok=True);f=p/'authority.json';b=sys.stdin.buffer.read();assert not f.exists() or f.read_bytes()==b;f.write_bytes(b);f.chmod(0o444)"
        subprocess.run(['docker','exec','--user','0:0','-i',cid,'/usr/bin/python3','-I','-S','-c',install],input=(state/'authority.json').read_bytes(),check=True,timeout=20)
        print(json.dumps(result))
if __name__=='__main__':main()
