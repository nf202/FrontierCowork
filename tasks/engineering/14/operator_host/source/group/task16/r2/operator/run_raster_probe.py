#!/usr/bin/env python3
"""Prepare or run a specifically leased <=60-second raster-only native probe."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time

IMAGE='sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--prepare',action='store_true')
    parser.add_argument('--revision',choices=['v1','v2','v3','v4','v5','v6','v7','v8','v9'],default='v9')
    args=parser.parse_args();root=Path(__file__).resolve().parents[1]
    output=root/('evidence/raster_benchmark_'+args.revision);snapshot=root/('evidence/raster_benchmark_'+args.revision+'_inputs')
    if (output/'run.json').exists():raise ValueError('preserve previous probe')
    output.mkdir(exist_ok=True);output.chmod(0o777)
    cprobe=args.revision in ('v4','v5','v6','v7','v8','v9')
    selected=('benchmark_raster.py','benchmark_raster_c.py','raster_native.py','raster_kernel.c') if cprobe else ('benchmark_raster.py','raster_tiled.py','raster_scanline.py')
    sources={name:root/'operator'/name for name in selected}
    sources['raster.py']=root/'public/tools/raster.py'
    sources['target_geometry.py']=root/'operator/native/target_geometry.py'
    sources['drawing_contract.json']=root/'public/inputs/drawing_contract.json'
    if cprobe:
        sources.update({name+'.png':root/'evidence/author_v4/submission/views'/(name+'.png') for name in ('plan','elevation','axon')})
    snapshot.mkdir(exist_ok=True);expected={}
    for name,source in sources.items():
        target=snapshot/name
        if not target.exists():shutil.copy2(source,target)
        raw=target.read_bytes()
        if raw!=source.read_bytes():raise ValueError('prepared source changed')
        if name.endswith('.py'):compile(ast.parse(raw),str(source),'exec')
        target.chmod(0o444)
        expected['/checker/'+name]=hashlib.sha256(raw).hexdigest()
    snapshot.chmod(0o555)
    mesh=root/'evidence/author_v4/submission/assembly.obj'
    expected['/mesh/assembly.obj']=hashlib.sha256(mesh.read_bytes()).hexdigest()
    name='task16r2-raster-benchmark-'+args.revision
    entry='/checker/benchmark_raster_c.py' if cprobe else '/checker/benchmark_raster.py'
    command=[entry,'--obj','/mesh/assembly.obj','--tools','/checker','--out','/out','--drawing','/checker/drawing_contract.json']
    command+=['--views','/checker'] if cprobe else ['--samples','3']
    if args.revision=='v9':command+=['--remaining-only']
    hard_limit=8*1024*1024 if args.revision in ('v5','v6','v7','v8','v9') else 65536
    bootstrap="import ast,hashlib,json,pathlib,resource,sys; resource.setrlimit(resource.RLIMIT_FSIZE,(65536,"+str(hard_limit)+")); expected=json.loads(sys.argv[1]); source={p:pathlib.Path(p).read_bytes() for p in expected}; assert all(hashlib.sha256(source[p]).hexdigest()==v for p,v in expected.items()),'mounted bytes differ'; [ast.parse(source[p],filename=p) for p in source if p.endswith('.py')]; print(json.dumps({'mounted_files_verified':len(expected),'native_file_limit_bytes':65536}),flush=True); sys.path.insert(0,'/checker'); sys.argv="+repr(command)+"; exec(compile(source[sys.argv[0]],sys.argv[0],'exec'),{'__name__':'__main__','__file__':sys.argv[0]})"
    argv=['docker','run','--rm','--pull=never','--name',name,'--platform=linux/arm64','--network=none','--read-only',
        '--user=65534:65534','--cap-drop=ALL','--security-opt=no-new-privileges','--cpus=1','--memory=1g','--pids-limit=256',
        '--tmpfs','/tmp:rw,noexec,nosuid,nodev,size=268435456,mode=1777',
        *(['--tmpfs','/compile:rw,exec,nosuid,nodev,size=16777216,mode=0700,uid=65534,gid=65534'] if args.revision in ('v7','v8','v9') else []),
        '--env','HOME=/tmp/raster-probe',
        '--env','PYTHONDONTWRITEBYTECODE=1','--env','OMP_NUM_THREADS=1','--env','OPENBLAS_NUM_THREADS=1',
        '--mount','type=bind,src='+str(snapshot)+',dst=/checker,readonly',
        '--mount','type=bind,src='+str(mesh)+',dst=/mesh/assembly.obj,readonly',
        '--mount','type=bind,src='+str(output)+',dst=/out','--entrypoint=/usr/bin/python3',IMAGE,'-c',bootstrap,json.dumps(expected,sort_keys=True)]
    report={'schema':'sf5-16r2-raster-probe-controller/v1','container':name,'argv':argv,'mounted_input_sha256':expected,
        'cpu_limit':1,'memory_limit_bytes':1073741824,'outer_limit_seconds':60,'inner_timeout_seconds':48,
        'native_cad_rebuild':False,'media_frames_encoded_at_most':12,'native_per_file_limit_bytes':65536,
        'compiler_only_temporary_file_limit_bytes':hard_limit,
        'compiler_executable_tmpfs_bytes':16777216 if args.revision in ('v7','v8','v9') else 0,
        'executable_tmpfs_scope':'trusted author probe only; not participant or external grader',
        'retained_output_limit_bytes':1048576,'retained_log_limit_bytes':65536,'full_task_goal':False,'lease_required':True}
    (output/'prepared.json').write_text(json.dumps(report,indent=2)+'\n')
    if args.prepare:print(json.dumps({'prepared':str(output/'prepared.json'),'native_launched':False}));return
    start=time.monotonic();report['start_epoch']=time.time()
    process=subprocess.Popen(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        allowed={'prepared.json','benchmark.json','live_gate_pass.json','stdout.txt','stderr.txt','run.json'}
        allowed.update(f'frame_{frame}_{label}.mkv' for frame in (0,163,359,360,481,899) for label in ('source','masked'))
        while True:
            try:
                stdout,stderr=process.communicate(timeout=min(1,max(.01,48-(time.monotonic()-start))))
                break
            except subprocess.TimeoutExpired as exc:
                retained=[p for p in output.rglob('*') if p.is_file()]
                unexpected=[p.relative_to(output).as_posix() for p in retained if p.relative_to(output).as_posix() not in allowed]
                size=sum(p.stat().st_size for p in retained)
                if args.revision in ('v5','v6','v7','v8','v9') and (unexpected or size>896*1024):
                    report['retained_output_guard']={'unexpected_files':unexpected,'observed_bytes':size,'passed':False}
                    raise
                if time.monotonic()-start>=48:raise
        report['exit_code']=process.returncode
        (output/'stdout.txt').write_bytes(stdout[:32768]);(output/'stderr.txt').write_bytes(stderr[:32768])
        report['output_overflow']=len(stdout)+len(stderr)>65536
    except subprocess.TimeoutExpired as exc:
        report['timeout']=True
        (output/'stdout.txt').write_bytes((exc.output or b'')[:32768])
        (output/'stderr.txt').write_bytes((exc.stderr or b'')[:32768])
    finally:
        try:
            removal=subprocess.run(['docker','rm','--force',name],capture_output=True,text=True,timeout=5)
            report['removal']={'exit_code':removal.returncode,'stderr':removal.stderr}
        except subprocess.TimeoutExpired:report['removal']={'timeout':True}
        if process.poll() is None:
            process.kill()
            try:process.wait(timeout=2)
            except subprocess.TimeoutExpired:report['client_wait_timeout']=True
        try:
            check=subprocess.run(['docker','inspect',name],capture_output=True,text=True,timeout=3)
            report['container_absent']=check.returncode!=0 and any(text in check.stderr.lower() for text in ('no such object','no such container'))
            report['closure_stderr']=check.stderr
        except subprocess.TimeoutExpired:report['container_absent']=False
        report['elapsed_seconds']=time.monotonic()-start
        report['output_bytes']=sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
        report['retained_output_within_limit']=report['output_bytes']+16384<=1048576
        (output/'run.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({key:report.get(key) for key in ('container','exit_code','timeout','container_absent','elapsed_seconds','output_bytes')}))


if __name__=='__main__':main()
