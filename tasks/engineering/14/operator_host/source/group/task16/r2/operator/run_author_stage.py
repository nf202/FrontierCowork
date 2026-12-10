#!/usr/bin/env python3
"""Bounded private author stage; execute only after a matching native lease."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time

IMAGE='sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'


def plan(stage,revision):
    root=Path(__file__).resolve().parents[1]
    out=root/('evidence/author_'+revision)
    name='task16r2-author-'+stage+'-'+revision
    snapshot=root/('evidence/author_'+revision+'_'+stage+'_inputs')
    argv=['docker','run','--rm','--pull=never','--name',name,'--platform=linux/arm64',
          '--network=none','--read-only','--user=65534:65534','--cap-drop=ALL',
          '--security-opt=no-new-privileges','--cpus=1','--memory=1g','--pids-limit=256',
          '--tmpfs','/tmp:rw,nosuid,nodev,'+('noexec,' if stage=='media_c' else '')+'size=268435456,mode=1777',
          '--env','HOME=/tmp/native-author','--env','QT_QPA_PLATFORM=offscreen',
          '--env','PYTHONDONTWRITEBYTECODE=1','--env','OMP_NUM_THREADS=1','--env','OPENBLAS_NUM_THREADS=1',
          '--mount','type=bind,src='+str(snapshot/'operator')+',dst=/author,readonly',
          '--mount','type=bind,src='+str(snapshot/'public')+',dst=/public,readonly',
          '--mount','type=bind,src='+str(out)+',dst=/out']
    if stage=='cam':
        argv+=['--mount','type=bind,src='+str(root/'evidence/native_author_probe_v1')+',dst=/prior,readonly']
        command=['/author/make_witness.py','--public','/public','--out','/out/submission',
                 '--reference','/out/reference','--skip-media','--reuse-cad-root','/prior']
    elif stage=='media_c':
        argv+=['--tmpfs','/compile:rw,exec,nosuid,nodev,size=16777216,mode=0700,uid=65534,gid=65534']
        command=['/author/make_inspection_c.py','--public','/public','--reference','/out/reference',
                 '--witness','/out/submission','--source-video','/out/source/inspection_source.mkv']
    else:
        command=['/author/make_inspection.py','--public','/public','--reference','/out/reference',
                 '--witness','/out/submission','--source-video','/out/source/inspection_source.mkv']
    argv+=['--entrypoint=/usr/bin/python3',IMAGE]+command
    return root,out,name,argv


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',choices=['cam','media','media_c'],required=True)
    parser.add_argument('--revision',choices=['v1','v2','v3','v4','v5','v6','v7','v8'],default='v1')
    parser.add_argument('--cam-evidence-dir',type=Path,help='Completed private CAM stage whose products remain separate and read-only')
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--prepare',action='store_true',help='Freeze/hash/compile the exact input closure without launching Docker')
    args=parser.parse_args();root,out,name,argv=plan(args.stage,args.revision)
    limit=540 if args.stage=='cam' else 600
    record={'schema':'sf5-16r2-private-author-stage/v1','stage':args.stage,'argv':argv,'container':name,
            'image_id':IMAGE,'cpu_limit':1,'memory_limit_bytes':1073741824,
            'wall_limit_seconds':limit,'tree_limit_bytes':128*1024*1024,'log_limit_bytes':2*1024*1024,
            'inner_watchdog_seconds':limit-20,
            'full_task_goal':False,'lease_required':True}
    if args.plan:
        print(json.dumps(record,indent=2));return
    out.mkdir(parents=True,exist_ok=True);out.chmod(0o777)
    if (out/(args.stage+'_run.json')).exists():raise ValueError('preserve prior author run; use a new explicit version')
    if args.stage in ('media','media_c'):
        cam_path=(args.cam_evidence_dir or out).resolve()/'author_witness_evidence.json'
        cam=json.loads(cam_path.read_text())
        if any(cam.get('stock_'+str(i),{}).get('passed') is not True for i in range(6)):
            raise ValueError('all six native CAM targets must pass before full media authoring')
        record['prior_cam_evidence']={'path':str(cam_path),'sha256':hashlib.sha256(cam_path.read_bytes()).hexdigest(),
                                      'not_mounted_or_modified_by_media_stage':True}
    elif args.cam_evidence_dir:
        raise ValueError('--cam-evidence-dir is only valid for a media stage')
    snapshot=root/('evidence/author_'+args.revision+'_'+args.stage+'_inputs')
    selected=(['make_witness.py','author_construction.py','native/target_geometry.py','native/machining.py'] if args.stage=='cam'
              else ['make_inspection.py','make_inspection_c.py','raster_native.py','raster_kernel.c','author_construction.py','native/target_geometry.py'] if args.stage=='media_c'
              else ['make_inspection.py','author_construction.py','native/target_geometry.py'])
    prepared_path=out/('prepared_'+args.stage+'.json')
    if snapshot.exists() and not prepared_path.exists():raise ValueError('incomplete prior input snapshot; preserve and choose new version')
    if not snapshot.exists():
        snapshot.mkdir()
        for name in selected:
            target=snapshot/'operator'/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(root/'operator'/name,target)
        shutil.copytree(root/'public',snapshot/'public')
    expected={}
    for location,destination in [('operator','/author'),('public','/public')]:
        for path in sorted((snapshot/location).rglob('*')):
            if path.is_file():
                raw=path.read_bytes()
                if path.suffix=='.py':ast.parse(raw,filename=str(path))
                original=root/location/path.relative_to(snapshot/location)
                if raw!=original.read_bytes():raise ValueError('source changed during or after author freeze: '+str(original))
                expected[destination+'/'+path.relative_to(snapshot/location).as_posix()]=hashlib.sha256(raw).hexdigest()
                path.chmod(0o444)
    if prepared_path.exists() and json.loads(prepared_path.read_text())['mounted_input_sha256']!=expected:
        raise ValueError('prepared source identity changed')
    for directory in sorted((p for p in snapshot.rglob('*') if p.is_dir()),reverse=True):directory.chmod(0o555)
    snapshot.chmod(0o555)
    # Fresh immutable paths avoid stale bind metadata, and the interpreter first
    # verifies the actual bytes it sees rather than trusting host-side hashes.
    index=argv.index(IMAGE)+1;command=argv[index:]
    bootstrap="import ast,hashlib,json,pathlib,sys; expected=json.loads(sys.argv[1]); command=json.loads(sys.argv[2]); source={p:pathlib.Path(p).read_bytes() for p in expected}; bad=[{'path':p,'bytes':len(source[p]),'actual':hashlib.sha256(source[p]).hexdigest(),'expected':v} for p,v in expected.items() if hashlib.sha256(source[p]).hexdigest()!=v]; print(json.dumps({'mounted_input_mismatches':bad,'mounted_files_verified':len(expected)}),flush=True); assert not bad,'mounted byte identity mismatch'; [ast.parse(source[p],filename=p) for p in source if p.endswith('.py')]; sys.path.insert(0,str(pathlib.Path(command[0]).parent)); sys.argv=command; exec(compile(source[command[0]],command[0],'exec'),{'__name__':'__main__','__file__':command[0]})"
    argv[index:]=['-c',bootstrap,json.dumps(expected,sort_keys=True),json.dumps(command)]
    record['argv']=argv
    record['immutable_input_snapshot']=str(snapshot)
    record['mounted_input_sha256']=expected
    record['host_bound_python_ast_verified']=True
    record['snapshot_bytes']=sum(p.stat().st_size for p in snapshot.rglob('*') if p.is_file())
    prepared_path.write_text(json.dumps(record,indent=2)+'\n')
    if args.prepare:
        print(json.dumps({'prepared':str(prepared_path),'snapshot_bytes':record['snapshot_bytes'],
                         'bound_files':len(expected),'host_ast_verified':True,'native_launched':False}));return
    record['code_sha256']={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in sorted((root/'operator').rglob('*.py')) if p.is_file()}
    start=time.monotonic();record['start_epoch']=time.time();record['stats']=[]
    process=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    failure=None;written=0;next_observation=0
    try:
        with (out/(args.stage+'_stdout.txt')).open('wb') as stdout,(out/(args.stage+'_stderr.txt')).open('wb') as stderr:
            streams=selectors.DefaultSelector()
            for pipe,target in ((process.stdout,stdout),(process.stderr,stderr)):
                os.set_blocking(pipe.fileno(),False);streams.register(pipe,selectors.EVENT_READ,target)
            while streams.get_map() or process.poll() is None:
                elapsed=time.monotonic()-start
                if elapsed>limit-20:failure='wall limit';break
                if elapsed>=next_observation:
                    size=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
                    if size>record['tree_limit_bytes']:failure='output tree limit';break
                    observation=subprocess.run(['docker','stats','--no-stream','--format','{{json .}}',name],capture_output=True,text=True,timeout=4)
                    record['stats'].append({'elapsed_seconds':elapsed,'tree_bytes':size,'docker_stats':observation.stdout.strip()})
                    next_observation=elapsed+30
                for key,_ in streams.select(.05):
                    chunk=os.read(key.fileobj.fileno(),65536)
                    if not chunk:streams.unregister(key.fileobj);key.fileobj.close();continue
                    remaining=record['log_limit_bytes']-written
                    key.data.write(chunk[:remaining]);key.data.flush();written+=min(len(chunk),remaining)
                    if len(chunk)>remaining:failure='log output limit';break
                if failure:break
            streams.close()
        record['exit_code']=process.poll()
    except Exception as exc:
        failure=type(exc).__name__+': '+str(exc)
    finally:
        cleanup=[]
        try:
            removed=subprocess.run(['docker','rm','--force',name],capture_output=True,text=True,timeout=5)
            cleanup.append({'operation':'rm_force','exit_code':removed.returncode,'stderr':removed.stderr})
        except subprocess.TimeoutExpired:cleanup.append({'operation':'rm_force','timeout':True})
        if process.poll() is None:
            process.kill()
            try:process.wait(timeout=2)
            except subprocess.TimeoutExpired:cleanup.append({'operation':'host_process_wait','timeout':True})
        verified=False
        try:
            closed=subprocess.run(['docker','inspect',name],capture_output=True,text=True,timeout=3)
            verified=closed.returncode!=0 and ('no such object' in closed.stderr.lower() or 'no such container' in closed.stderr.lower())
            cleanup.append({'operation':'verify_removed','exit_code':closed.returncode,'stderr':closed.stderr})
        except subprocess.TimeoutExpired:cleanup.append({'operation':'verify_removed','timeout':True})
        record.update(failure=failure,exit_code=process.returncode,cleanup=cleanup,container_closed=verified,elapsed_seconds=time.monotonic()-start,
                      output_bytes=sum(p.stat().st_size for p in out.rglob('*') if p.is_file()))
        (out/(args.stage+'_run.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record,indent=2))


if __name__=='__main__':main()
