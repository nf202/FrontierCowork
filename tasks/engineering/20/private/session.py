#!/usr/bin/env python3
"""Task-owned lifecycle callbacks. The dispatcher owns all clocks and locks."""
import argparse,hashlib,json,os,re,shutil,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
SESSIONS=ROOT.parents[1]/'reviews/20/sessions'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n');p.chmod(0o600)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('operation',choices=['create','quiesce','seal','grade','cleanup']);ap.add_argument('--session',required=True);ap.add_argument('--owner',required=True);a=ap.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,48}',a.session) or not re.fullmatch(r'[A-Za-z0-9_-]{4,80}',a.owner):raise ValueError('session/owner format')
    base=SESSIONS/a.session;cfgpath=base/'session.json'
    if a.operation=='create':
        base.mkdir(parents=True,exist_ok=False);base.chmod(0o700)
        workspace=base/'workspace';workspace.mkdir();workspace.chmod(0o777)
        state=base/'operator';state.mkdir();state.chmod(0o700)
        runtime=json.loads((ROOT/'RUNTIME.json').read_text());image=runtime['main_image_id'];name='riverbend20-'+a.session
        argv=['docker','run','-d','--pull=never','--platform','linux/amd64','--name',name,'--label','replacement20.session='+a.session,'--label','replacement20.owner='+a.owner,'--user','60020:60020','--cpus','1','--memory','1536m','--memory-swap','1536m','--pids-limit','128','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,exec,nosuid,nodev,size=256m,mode=1777','--tmpfs','/run/riverbend-authority:rw,nosuid,nodev,size=1m,mode=755','-v',str((ROOT/'public').resolve())+':/public:ro','-v',str(workspace.resolve())+':/workspace','--workdir','/workspace',image]
        cid=subprocess.check_output(argv,text=True,timeout=180).strip()
        cfg={'status':'READY','task_id':'20','session_id':a.session,'owner_id':a.owner,'container_id':cid,'container_name':name,'image_id':image,'workspace':str(workspace.resolve()),'operator_state':str(state.resolve()),'created_unix':time.time()}
        write(cfgpath,cfg)
        subprocess.run(['docker','exec','--user','60020:60020',cid,'/bin/sh','-c','test -r /public/contract.json && test ! -w /public && test -w /workspace && test ! -e /task && test ! -e /shared && /usr/bin/python3 -c "import numpy,scipy"'],check=True,timeout=60)
        print(json.dumps(cfg));return
    cfg=json.loads(cfgpath.read_text())
    if cfg['owner_id']!=a.owner or cfg['session_id']!=a.session:raise ValueError('wrong owner/session')
    cid=cfg['container_id']
    if not re.fullmatch(r'[0-9a-f]{64}',cid):raise ValueError('full container identity required')
    # Grading consumes the sealed snapshot after cleanup; it must not require a
    # live or retained participant container. All other operations bind Docker.
    if a.operation!='grade':
        info=json.loads(subprocess.check_output(['docker','inspect',cid],timeout=20))[0]
        if info['Id']!=cid or info['Config']['Labels'].get('replacement20.owner')!=a.owner or info['Config']['Labels'].get('replacement20.session')!=a.session:raise ValueError('container owner identity mismatch')
    state=Path(cfg['operator_state'])
    if a.operation=='quiesce':
        if info['State']['Running']:subprocess.run(['docker','stop','--timeout','3',cid],check=True,timeout=20)
        cfg.update(status='STOPPED',stopped_unix=time.time());write(state/'STOPPED.json',{'container_id':cid,'stopped_unix':cfg['stopped_unix']});write(cfgpath,cfg)
    elif a.operation=='seal':
        if info['State']['Running'] or cfg['status']!='STOPPED':raise ValueError('exact candidate must be stopped before sealing')
        sealed=base/'sealed';sealed.mkdir(exist_ok=False)
        source=Path(cfg['workspace'])/'submission'
        if source.exists():
            if source.is_symlink() or any(p.is_symlink() for p in source.rglob('*')):raise ValueError('candidate symlink not permitted')
            shutil.copytree(source,sealed/'submission')
        else:(sealed/'submission').mkdir()
        if (state/'authority.json').exists():shutil.copyfile(state/'authority.json',sealed/'authority.json')
        record={'container_id':cid,'cid':cid,'session_id':a.session,'owner_id':a.owner,'sealed_unix':time.time(),'files':{str(p.relative_to(sealed)):sha(p) for p in sorted(sealed.rglob('*')) if p.is_file()}}
        write(base/'seal.json',record);write(state/'SEALED.json',record);cfg.update(status='SEALED',seal_sha256=sha(base/'seal.json'));write(cfgpath,cfg)
    elif a.operation=='grade':
        if cfg['status']!='SEALED':raise ValueError('candidate must be sealed')
        sealed=base/'sealed';record=json.loads((base/'seal.json').read_text())
        if record.get('container_id')!=cid or record.get('session_id')!=a.session or record.get('owner_id')!=a.owner or cfg.get('seal_sha256')!=sha(base/'seal.json'):raise ValueError('sealed owner/session identity mismatch')
        if record['files']!={str(p.relative_to(sealed)):sha(p) for p in sorted(sealed.rglob('*')) if p.is_file()}:raise ValueError('sealed candidate changed')
        grade=base/'grade';grade.mkdir(exist_ok=False);runtime=json.loads((ROOT/'RUNTIME.json').read_text())
        args=['docker','run','--rm','--pull=never','--platform','linux/amd64','--name','riverbend20-grade-'+a.session,'--user','0:0','--network','none','--cpus','1','--memory','1536m','--memory-swap','1536m','--pids-limit','128','-v',str(sealed/'submission')+':/workspace/submission:ro','-v',str(grade)+':/logs/verifier']
        if (sealed/'authority.json').exists():args+=['-v',str(sealed/'authority.json')+':/run/riverbend-authority/authority.json:ro']
        args+=['--entrypoint','/bin/sh',runtime['verifier_image_id'],'/tests/test.sh']
        start=time.time()
        with (grade/'host.log').open('w') as f:proc=subprocess.run(args,stdout=f,stderr=subprocess.STDOUT,timeout=1800)
        write(grade/'host_receipt.json',{'argv':args,'exit_code':proc.returncode,'elapsed_s':time.time()-start,'seal_sha256':sha(base/'seal.json')})
        print((grade/'result.json').read_text());return
    else:
        if info['State']['Running'] or cfg['status']!='SEALED':raise ValueError('cleanup requires stopped and sealed candidate')
        subprocess.run(['docker','rm',cid],check=True,timeout=30);cfg['cleaned_unix']=time.time();write(cfgpath,cfg)
    print(json.dumps({'operation':a.operation,'session_id':a.session,'container_id':cid,'status':cfg['status']}))
if __name__=='__main__':main()
