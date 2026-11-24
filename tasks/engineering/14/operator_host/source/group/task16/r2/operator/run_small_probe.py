#!/usr/bin/env python3
"""Operator-only <=120s author probe runner; invoke only with active native lease."""
import json
import argparse
import hashlib
from pathlib import Path
import subprocess
import time


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--revision',choices=['v1','v2'],default='v1')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    out=root/('evidence/native_author_probe_'+args.revision)
    out.mkdir(parents=True,exist_ok=True);out.chmod(0o777)
    name='task16r2-author-probe-'+args.revision
    argv=['docker','run','--rm','--pull=never','--name',name,'--platform=linux/arm64',
          '--network=none','--read-only','--user=65534:65534','--cap-drop=ALL',
          '--security-opt=no-new-privileges','--cpus=1','--memory=1g','--pids-limit=256',
          '--tmpfs','/tmp:rw,nosuid,nodev,size=268435456,mode=1777',
          '--env','HOME=/tmp/native-author','--env','QT_QPA_PLATFORM=offscreen',
          '--env','PYTHONDONTWRITEBYTECODE=1','--env','OMP_NUM_THREADS=1','--env','OPENBLAS_NUM_THREADS=1',
          '--mount','type=bind,src='+str(root/'operator')+',dst=/author,readonly',
          '--mount','type=bind,src='+str(root/'public')+',dst=/public,readonly',
          '--mount','type=bind,src='+str(out)+',dst=/out',
          '--entrypoint=/usr/bin/python3','sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8',
          '/author/native_author_probe.py','--public','/public','--out','/out']
    if args.revision=='v2':
        index=argv.index('--entrypoint=/usr/bin/python3')
        argv[index:index]=['--mount','type=bind,src='+str(root/'evidence/native_author_probe_v1')+',dst=/prior,readonly']
        argv+=['--reuse-cad','/prior']
    started=time.monotonic();record={'argv':argv,'goal':False,'full_workflow':False,'start_epoch':time.time(),
        'code_sha256':{name:hashlib.sha256((root/name).read_bytes()).hexdigest() for name in
             ('operator/native_author_probe.py','operator/native/target_geometry.py','operator/author_construction.py','public/tools/cad_guard.py')}}
    try:
        result=subprocess.run(argv,capture_output=True,text=True,timeout=112)
        record.update(exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr)
    except subprocess.TimeoutExpired as exc:
        record.update(exit_code=124,stdout=(exc.stdout or b'').decode(errors='replace'),stderr=(exc.stderr or b'').decode(errors='replace'),timeout=True)
    finally:
        exists=subprocess.run(['docker','inspect',name],capture_output=True,text=True,timeout=3)
        if exists.returncode==0:subprocess.run(['docker','rm','--force',name],capture_output=True,timeout=3)
        closed=subprocess.run(['docker','inspect',name],capture_output=True,text=True,timeout=3)
        record.update(container_closed=closed.returncode!=0,elapsed_seconds=time.monotonic()-started)
        (out/'run.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))


if __name__=='__main__':main()
