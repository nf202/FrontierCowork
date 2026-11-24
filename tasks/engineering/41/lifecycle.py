#!/usr/bin/env python3
"""Exact-container lifecycle hooks. MIT. Host/operator only; not actor-visible."""
import argparse,datetime,hashlib,json,os,re,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def run(args,**kw):return subprocess.run(args,check=True,text=True,timeout=kw.pop('timeout',300),**kw)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(p,data):p.write_text(json.dumps(data,indent=2)+'\n')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def inventory(root,exclude_manifest=False):
    data={}
    for p in sorted(root.rglob('*')):
        if exclude_manifest and p==root/'MANIFEST.json':continue
        if p.is_symlink():data[str(p.relative_to(root))]='symlink:'+os.readlink(p)
        elif p.is_file():data[str(p.relative_to(root))]=digest(p)
        elif not p.is_dir():data[str(p.relative_to(root))]='special-file'
    return data
def image():return json.loads((ROOT/'IMAGE_LOCK.json').read_text())['image_id']
def checked(state,owner,allow_terminal=False):
    s=json.loads(state.read_text());assert s['owner']==owner,'wrong owner';assert s['task_id']=='41'
    assert re.fullmatch('[0-9a-f]{64}',s['container_id']),'full CID required'
    assert allow_terminal or s['phase']=='READY','terminal session rejects exec'
    d=json.loads(run(['docker','inspect',s['container_id']],capture_output=True).stdout)[0]
    assert d['Id']==s['container_id'] and d['Config']['Labels']['replacement41.owner']==owner
    assert d['Config']['Labels']['replacement41.session']==s['session'] and d['Image']==s['image_id']
    return s,d
def grader_inspect(record,timeout=10):
    """Resolve a create-time name only to obtain and validate the full owned CID."""
    target=record.get('container_id') or record['container_name']
    result=subprocess.run(['docker','inspect',target],capture_output=True,text=True,timeout=timeout)
    if result.returncode:
        # Daemon errors are not evidence that a container was reaped.
        error=result.stderr.lower().strip();target_text=target.lower()
        missing={prefix+kind+target_text for prefix in ('error: ','error response from daemon: ','') for kind in ('no such object: ','no such container: ')}
        if error in missing:return None
        raise RuntimeError('grader inspect failed: '+result.stderr[-2000:])
    obj=json.loads(result.stdout)[0];cid=obj['Id'];labels=obj['Config'].get('Labels') or {}
    assert re.fullmatch('[0-9a-f]{64}',cid),'full grader CID required'
    assert not record.get('container_id') or record['container_id']==cid,'grader CID changed'
    assert obj['Image']==record['image_id'],'grader image mismatch'
    for key,value in record['identity_labels'].items():
        assert labels.get(key)==value,'grader identity mismatch: '+key
    record['container_id']=cid
    return obj
def reap_grader(record):
    """At most 55 seconds of subprocess waits; never remove by name."""
    try:
        if record.get('creation_outcome')=='not_started':
            record.update(cleanup_status='not_created',cleanup_completed_at=now())
            return True
        obj=grader_inspect(record,10)
        if obj is None and not record.get('container_id') and record.get('creation_outcome')=='unknown':
            raise RuntimeError('create completion unknown: current name absence is not a daemon completion barrier; retain pending recovery')
        if obj is not None:
            run(['docker','rm','--force',obj['Id']],capture_output=True,timeout=35)
            assert grader_inspect(record,10) is None,'grader still exists after removal'
        record.update(cleanup_status='reaped',cleanup_completed_at=now())
        return True
    except Exception as exc:
        record.update(cleanup_status='pending',cleanup_error=str(exc),cleanup_checked_at=now())
        return False
def grade(s,dest,logs,started=None):
    if started is None:started=time.monotonic()
    deadline=started+900
    labels={'replacement41.owner':s['owner'],'replacement41.session':s['session'],'replacement41.role':'grader','replacement41.invocation':logs.name}
    record={'container_name':'replacement41-grade-'+s['session']+'-'+logs.name,'image_id':s['image_id'],'identity_labels':labels,'started_at':now(),'sealed_manifest_sha256':s['sealed_manifest_sha256'],'total_budget_seconds':900,'cleanup_reserve_seconds':60,'creation_outcome':'not_started'}
    cidfile=logs/'operator_container.cid'
    args=['docker','create','--cidfile',str(cidfile),'--name',record['container_name'],'--platform','linux/amd64','--network','none','--cpus','2','--memory','2g','--memory-swap','2g','--pids-limit','256','--user','0:0']
    for key,value in labels.items():args+=['--label',key+'='+value]
    for src,target,rw in [(ROOT/'tests','/tests',False),(ROOT/'public'/'inputs','/seed/inputs',False),(ROOT/'environment'/'bulletin.jsonl','/seed/bulletin.jsonl',False),(dest/'output','/candidate',False),(dest/'seals','/seal',False),(logs,'/logs/verifier',True)]:
        args+=['--mount',f'type=bind,src={src},dst={target}'+('' if rw else ',readonly')]
    args+=[s['image_id'],'python3','/tests/infra_envelope.py','--output','/candidate','--inputs','/seed/inputs','--seal','/seal/baseline.json','--bulletin','/seed/bulletin.jsonl','--log-dir','/logs/verifier']
    record['argv']=args;write(logs/'operator_invocation.json',record);code=125
    try:
        remaining=deadline-time.monotonic()-70
        assert remaining>0,'grader budget exhausted before container creation'
        record['creation_outcome']='unknown';write(logs/'operator_invocation.json',record)
        result=run(args,capture_output=True,timeout=min(120,remaining))
        record['creation_outcome']='returned_success'
        cid=result.stdout.strip();assert re.fullmatch('[0-9a-f]{64}',cid),'create did not return full CID'
        record['container_id']=cid;assert grader_inspect(record,10) is not None,'created grader missing'
        write(logs/'operator_invocation.json',record)
        # Reserve ten seconds for the final exit inspection as well as sixty
        # seconds for cleanup, all inside the existing 900-second grade budget.
        remaining=deadline-time.monotonic()-70
        assert remaining>0,'grader execution budget exhausted before start'
        result=subprocess.run(['docker','start','--attach',cid],timeout=remaining)
        obj=grader_inspect(record,min(10,max(.1,deadline-time.monotonic()-60)))
        assert obj is not None and not obj['State']['Running'],'grader attachment ended before container exit'
        code=int(obj['State']['ExitCode'])
        assert result.returncode==code,'grader attachment/exit status mismatch'
        record['verifier_returncode']=code
        assert code in (0,125),'unexpected verifier exit is infrastructure failure'
    except (Exception,KeyboardInterrupt) as exc:
        record['infrastructure_error']=str(exc);code=125
    finally:
        # The CID file also survives a create-client timeout. A unique labelled
        # name is only a discovery fallback; reap always uses validated full CID.
        if not record.get('container_id') and cidfile.is_file():
            try:
                candidate=cidfile.read_text().strip()
                if re.fullmatch('[0-9a-f]{64}',candidate):record['container_id']=candidate
            except OSError as exc:record['cidfile_read_error']=str(exc)
        if not reap_grader(record):code=125
        if code==125:
            reward=logs/'reward.txt'
            if reward.exists():reward.rename(logs/'reward.unsettled.txt')
        record.update(returncode=code,finished_at=now(),elapsed_seconds=time.monotonic()-started)
        write(logs/'operator_invocation.json',record)
    return code
def main():
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['create','exec','seal','cleanup','grade','grade-cleanup']);ap.add_argument('--session');ap.add_argument('--owner',required=True);ap.add_argument('--state',type=Path);ap.add_argument('--command');ap.add_argument('--grade-dir',type=Path);a=ap.parse_args()
    action_started=time.monotonic()
    if a.action=='create':
        assert a.session and re.fullmatch('[a-z0-9][a-z0-9-]{2,60}',a.session)
        folder=ROOT/'runs'/a.session;folder.mkdir(parents=True,exist_ok=False);state=folder/'state.json'
        name='replacement41-'+a.session
        cmd=['docker','run','-d','--name',name,'--platform','linux/amd64','--network','none','--cpus','2','--memory','2g','--memory-swap','2g','--pids-limit','256','--label','replacement41.owner='+a.owner,'--label','replacement41.session='+a.session,image()]
        cid=run(cmd,capture_output=True,timeout=600).stdout.strip()
        s={'task_id':'41','session':a.session,'owner':a.owner,'container_id':cid,'image_id':image(),'phase':'READY','created_at':now(),'create_argv':cmd,'actor_uid':'1000:1000','mounts':[],'solve_clock_started':False}
        write(state,s)
        run(['docker','exec','--user','1000:1000',cid,'sh','-c','test -r /workspace/instruction.md && test -r /workspace/inputs/weather.epw && test ! -e /workspace/bulletin.jsonl && test -z "$(ls -A /workspace/output)" && energyplus --version'],timeout=60)
        d=json.loads(run(['docker','inspect',cid],capture_output=True).stdout)[0];write(folder/'initial_inspect.json',d)
        print(json.dumps({'state':str(state),'container_id':cid,'image_id':image(),'public_instruction':'/workspace/instruction.md','health':'READY','solve_clock_started':False}));return
    assert a.state and a.state.is_file()
    a.state=a.state.resolve()
    if a.action=='exec':
        s,d=checked(a.state,a.owner);assert d['State']['Running'] and a.command is not None
        r=subprocess.run(['docker','exec','--user','1000:1000','--workdir','/workspace',s['container_id'],'/bin/bash','-c',a.command])
        raise SystemExit(r.returncode)
    if a.action=='seal':
        s,d=checked(a.state,a.owner);s['terminal_requested_at']=now();s['phase']='QUIESCING';write(a.state,s)
        if d['State']['Running']:run(['docker','kill','--signal','KILL',s['container_id']],capture_output=True)
        s['stopped_at']=now();dest=a.state.parent/'sealed';dest.mkdir(exist_ok=False)
        run(['docker','cp',s['container_id']+':/workspace/output',str(dest/'output')])
        run(['docker','cp',s['container_id']+':/seals',str(dest/'seals')])
        write(dest/'MANIFEST.json',inventory(dest));s.update(phase='SEALED',sealed_at=now(),sealed_root=str(dest),sealed_manifest_sha256=digest(dest/'MANIFEST.json'));write(a.state,s);print(json.dumps(s));return
    s=json.loads(a.state.read_text());assert s['owner']==a.owner and s['task_id']=='41' and s['phase'] in ('SEALED','CLEANED')
    if a.action=='grade-cleanup':
        assert a.grade_dir and a.grade_dir.resolve().parent==a.state.parent,'grade directory must belong to session'
        logs=a.grade_dir.resolve();record=json.loads((logs/'operator_invocation.json').read_text())
        assert record['image_id']==s['image_id'] and record['identity_labels']=={'replacement41.owner':a.owner,'replacement41.session':s['session'],'replacement41.role':'grader','replacement41.invocation':logs.name},'wrong grader owner/session'
        assert record['container_name']=='replacement41-grade-'+s['session']+'-'+logs.name
        ok=reap_grader(record)
        if record.get('returncode')!=0 or not ok:
            record['returncode']=125
            reward=logs/'reward.txt'
            if reward.exists():reward.rename(logs/'reward.unsettled.txt')
        write(logs/'operator_invocation.json',record);print(json.dumps(record));raise SystemExit(0 if ok else 125)
    if a.action=='cleanup':
        if s['phase']=='SEALED':
            s,d=checked(a.state,a.owner,True);assert not d['State']['Running'];run(['docker','rm',s['container_id']],capture_output=True);s.update(phase='CLEANED',cleaned_at=now());write(a.state,s)
        print(json.dumps(s));return
    dest=Path(s['sealed_root']).resolve();assert digest(dest/'MANIFEST.json')==s['sealed_manifest_sha256']
    expected=json.loads((dest/'MANIFEST.json').read_text());actual=inventory(dest,True);assert actual==expected,'sealed candidate changed'
    prior=len(list(a.state.parent.glob('grade*')))
    logs=a.state.parent/('grade' if not prior else f'grade-retry-{prior}');logs.mkdir(exist_ok=False)
    code=grade(s,dest,logs,action_started);print(json.dumps({'grade_dir':str(logs),'returncode':code}));raise SystemExit(code)
if __name__=='__main__':main()
