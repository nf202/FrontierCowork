"""Linux-native group admission for a new private worker output root only."""
import json
import hashlib
import os
import stat
import tempfile
from pathlib import Path
import subprocess
import uuid

IMAGE='sha256:191f0d719d2fe1fadb91b9062dc8a21aa62dd8439bb8db4eea0da76454c24549'

def prepare(out, worker_uid=65534, worker_gid=65534):
    if type(worker_uid) is not int or type(worker_gid) is not int or not 0<=worker_uid<2**31 or not 0<=worker_gid<2**31:raise ValueError("Invalid fixed worker identity")
    out=Path(out)
    if out.is_symlink() or not out.is_dir() or any(out.iterdir()):
        raise RuntimeError('Worker output grant requires a new empty real directory')
    name='native-output-grant-'+uuid.uuid4().hex[:12]
    # Preserve the host owner; grant only the fixed worker group and keep all
    # other users out. Setgid carries the group onto generated child paths.
    # This trusted helper has no candidate/input/authority/key mount at all.
    code="gid="+str(worker_gid)+";import json,os,stat; p='/out'; f=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW); before=os.fstat(f); assert stat.S_ISDIR(before.st_mode); assert not os.listdir(f); os.fchown(f,-1,gid); os.fchmod(f,0o2770); after=os.fstat(f); assert after.st_uid==before.st_uid and after.st_gid==gid and stat.S_IMODE(after.st_mode)==0o2770; print(json.dumps({'schema':'native-output-admission-v1','owner_uid_preserved':True,'worker_gid':gid,'directory_mode':'2770','other_users_denied':True})); os.close(f)"
    argv=['docker','run','--rm','--pull=never','--name',name,'--platform=linux/arm64','--network=none','--read-only',
        '--user','0:0','--cap-drop=ALL','--cap-add=CHOWN','--cap-add=FOWNER','--cap-add=FSETID','--security-opt=no-new-privileges',
        '--cpus=.25','--memory=64m','--pids-limit=32','--workdir','/','--mount',f'type=bind,src={out},dst=/out',
        '--entrypoint','python3',IMAGE,'-I','-c',code]
    try: result=subprocess.run(argv,capture_output=True,text=True,timeout=45)
    except subprocess.TimeoutExpired:
        subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=15)
        raise RuntimeError('Private native-output admission timed out')
    if result.returncode:raise RuntimeError('Private native-output admission failed: '+result.stderr[-1500:])
    receipt=json.loads(result.stdout)
    if receipt.get('worker_gid')!=worker_gid or receipt.get('directory_mode')!='2770':raise RuntimeError('Wrong native-output admission receipt')
    return dict(argv=argv,receipt=receipt)

def stage_inputs(source,parent):
    """Copy immutable bytes to a fresh RO-only mount, never chmod the source.

    Candidate600/700 are valid; the trusted private capture owner can read
    them, whereas native UID65534 needs readable copies. Executable/set-ID bits
    never survive admission. Links, hardlinks and special files never copy.
    """
    source=Path(source);parent=Path(parent)
    info=source.lstat()
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):raise ValueError('Native input root is linked/special')
    destination=Path(tempfile.mkdtemp(prefix='readonly-native-input-',dir=parent))
    files={};total=0;directories=[destination]
    def copy_file(path,target):
        nonlocal total
        fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as reader:
            before=os.fstat(reader.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1:raise ValueError('Native linked/special input rejected')
            digest=hashlib.sha256();size=0
            with target.open('xb') as writer:
                while True:
                    block=reader.read(65536)
                    if not block:break
                    size+=len(block);total+=len(block)
                    if total>1073741824:raise ValueError('Native inputs exceed bounded workspace size')
                    digest.update(block);writer.write(block)
            after=os.fstat(reader.fileno())
            if (before.st_ino,before.st_dev,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_dev,after.st_size,after.st_mtime_ns) or size!=before.st_size:raise RuntimeError('Private input changed while staging')
        target.chmod(0o444)
        files[target.relative_to(destination).as_posix()]=digest.hexdigest()
        if len(files)>20000:raise ValueError('Too many native input files')
    def tree(path,target):
        for item in os.scandir(path):
            mode=item.stat(follow_symlinks=False).st_mode;child=target/item.name
            if stat.S_ISDIR(mode):child.mkdir();directories.append(child);tree(Path(item.path),child)
            elif stat.S_ISREG(mode):copy_file(Path(item.path),child)
            else:raise ValueError('Linked/special native input rejected')
    if stat.S_ISDIR(info.st_mode):tree(source,destination);admitted=destination
    else:admitted=destination/source.name;copy_file(source,admitted)
    for directory in reversed(directories):directory.chmod(0o555)
    return admitted,dict(schema='readonly-native-input-admission-v1',regular_files_sha256=files,
        file_mode='0444',directory_mode='0555',source_bytes_and_modes_unchanged=True,
        links_and_special_rejected=True,execute_and_setid_bits_removed=True,total_bytes=total)

def readable_output(root):
    """After Docker has exited, admit bounded ordinary output bytes only."""
    name='native-output-readback-'+uuid.uuid4().hex[:12]
    code="""import json,os,stat
flags=os.O_RDONLY|os.O_NOFOLLOW
root=os.open('/out',flags|os.O_DIRECTORY)
count=0;size=0
def walk(fd):
 global count,size
 for name in os.listdir(fd):
  info=os.stat(name,dir_fd=fd,follow_symlinks=False)
  if stat.S_ISDIR(info.st_mode):
   child=os.open(name,flags|os.O_DIRECTORY,dir_fd=fd)
   try:walk(child);os.fchmod(child,0o755)
   finally:os.close(child)
  elif stat.S_ISREG(info.st_mode) and info.st_nlink==1:
   child=os.open(name,flags,dir_fd=fd)
   try:
    current=os.fstat(child)
    if not stat.S_ISREG(current.st_mode) or current.st_nlink!=1:raise ValueError('Changed output inode')
    count+=1;size+=current.st_size
    if count>20000 or size>1073741824:raise ValueError('Bounded output exceeded')
    os.fchmod(child,0o644)
   finally:os.close(child)
  else:raise ValueError('Linked/special native output rejected')
walk(root);os.fchmod(root,0o2770);os.close(root)
print(json.dumps({'ordinary_files':count,'total_bytes':size,'nofollow':True,'files_mode':'0644','directories_mode':'0755'}))
"""
    argv=['docker','run','--rm','--pull=never','--name',name,'--platform=linux/arm64','--network=none','--read-only',
        '--user','0:0','--cap-drop=ALL','--cap-add=DAC_OVERRIDE','--cap-add=FOWNER','--cap-add=FSETID','--security-opt=no-new-privileges',
        '--cpus=.25','--memory=64m','--pids-limit=32','--workdir','/','--mount',f'type=bind,src={root},dst=/out',
        '--entrypoint','python3',IMAGE,'-I','-c',code]
    try:result=subprocess.run(argv,capture_output=True,text=True,timeout=45)
    except subprocess.TimeoutExpired:
        subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=15)
        raise RuntimeError('Native output readback admission timed out')
    if result.returncode:raise RuntimeError('Native output readback admission failed: '+result.stderr[-1500:])
    return dict(argv=argv,receipt=json.loads(result.stdout))

class Invocation:
    """Transport adapter; native scientific argv/target paths remain unchanged."""
    def __init__(self,argv,parent,worker_uid,worker_gid,output_targets,mutable_working_copies=False):
        import re
        argv=list(argv)
        if len(argv)<3 or Path(argv[0]).name!='docker' or argv[1]!='run':raise ValueError('Only fixed Docker runs can be adapted')
        image_index=next(i for i,x in enumerate(argv) if re.fullmatch(r'sha256:[0-9a-f]{64}',x) or x.startswith('cowork-repaired-'))
        self.root=Path(tempfile.mkdtemp(prefix='native-transport-',dir=parent))
        self.readonly=[];self.outputs=[];self.grants=[]
        head=[];index=0
        while index<image_index:
            value=argv[index]
            if value in ('--user','--workdir'):index+=2;continue
            if value.startswith('--user=') or value.startswith('--workdir='):index+=1;continue
            if value=='--tmpfs' and argv[index+1].split(':',1)[0]=='/tmp':index+=2;continue
            if value!='--mount':head.append(value);index+=1;continue
            raw=argv[index+1];fields=raw.split(',')
            options=dict(x.split('=',1) for x in fields if '=' in x)
            if options.get('type')!='bind' or set(options)-{'type','src','source','dst','target','destination'}:raise RuntimeError('Unsupported fixed bind schema')
            source=Path(options.get('src') or options.get('source'))
            target=options.get('dst') or options.get('target') or options.get('destination')
            if 'readonly' in fields or 'ro' in fields:
                admitted,receipt=stage_inputs(source,self.root)
                self.readonly.append(dict(target=target,receipt=receipt))
                rewritten=f'type=bind,src={admitted},dst={target},readonly'
            else:
                if target not in output_targets or source.is_symlink() or not source.is_dir():raise RuntimeError('Unexpected writable mount; authority directories may not be mounted')
                shadow=Path(tempfile.mkdtemp(prefix='worker-output-',dir=self.root))
                self.grants.append(prepare(shadow,worker_uid,worker_gid))
                self.outputs.append((source,shadow))
                rewritten=f'type=bind,src={shadow},dst={target}'
            head+=['--mount',rewritten];index+=2
        if len(self.outputs)!=1:raise RuntimeError('Exactly one isolated native output mount is required')
        # Do not rely on the default UID or working directory stored in an image.
        head+=['--user',f'{worker_uid}:{worker_gid}','--workdir','/tmp','--read-only',
            '--tmpfs','/tmp:rw,nosuid,nodev,size=512m,mode=1777',
            '--env','HOME=/tmp','--env','XDG_CONFIG_HOME=/tmp/.config',
            '--env','MPLCONFIGDIR=/tmp/mpl','--env','PYTHONDONTWRITEBYTECODE=1']
        image=argv[image_index]
        inspection=subprocess.run([argv[0],'image','inspect',image,'--format','{{.Id}}'],capture_output=True,text=True,timeout=20)
        if inspection.returncode:raise RuntimeError('Fixed native image unavailable: '+image)
        resolved=inspection.stdout.strip()
        if not re.fullmatch(r'sha256:[0-9a-f]{64}',resolved):raise RuntimeError('Invalid native image resolution')
        tail=argv[image_index+1:]
        bootstrap=None
        if mutable_working_copies:
            if worker_uid!=0 or set(output_targets)!={'/output'} or not tail or tail[0]!='/task/starter/runtime/run_pipeline.py':
                raise RuntimeError('Working-copy bootstrap restricted to fixed task28 runtime')
            bootstrap=Path(__file__).resolve()
            head+=['--mount',f'type=bind,src={bootstrap},dst=/native-transport-bootstrap.py,readonly']
            tail=['-I','/native-transport-bootstrap.py','--working-copy-bootstrap']+tail
        self.argv=head+[resolved]+tail
        self.receipt=dict(schema='isolated-native-transport-v1',worker_uid=worker_uid,worker_gid=worker_gid,
            requested_image=image,immutable_image_id=resolved,input_admission=self.readonly,output_admission=self.grants,
            actual_argv=self.argv,authority_parent_mounted=False,
            working_copy_bootstrap=None if bootstrap is None else dict(sha256=hashlib.sha256(bootstrap.read_bytes()).hexdigest(),writable_roots=['/tmp','/output'],only_worker_owned_fresh_copies=True))
        self.finished=False

    def finish(self):
        if self.finished:return self.receipt
        import shutil
        records=[]
        for original,shadow in self.outputs:
            readback=readable_output(shadow)
            # Copy bytes under the host owner. Do not adopt worker ownership or
            # follow links. Parent paths are private trusted directories only.
            admitted,inventory=stage_inputs(shadow,self.root)
            for path in sorted(admitted.rglob('*')):
                relative=path.relative_to(admitted);target=original/relative
                if path.is_dir():
                    if target.exists() and (target.is_symlink() or not target.is_dir()):raise RuntimeError('Native output collides with non-directory')
                    target.mkdir(parents=True,exist_ok=True)
                else:
                    if target.exists() or target.is_symlink():raise RuntimeError('Native output collides with prior evidence')
                    with path.open('rb') as reader,target.open('xb') as writer:shutil.copyfileobj(reader,writer)
                    target.chmod(0o644)
            records.append(dict(target=str(original),native_readback=readback,ordinary_bytes=inventory))
        self.receipt['output_readback']=records;self.finished=True
        (self.root/'transport-receipt.json').write_text(json.dumps(self.receipt,sort_keys=True,indent=2)+'\n')
        return self.receipt

def working_copy_bootstrap(script, arguments, writable_roots):
    """Permit edits to fresh, worker-owned copies, never to admitted input."""
    import runpy
    import shutil
    import sys
    if script!='/task/starter/runtime/run_pipeline.py':
        raise RuntimeError('Only the fixed trusted runtime can use working-copy bootstrap')
    roots=tuple(Path(value).resolve(strict=True) for value in writable_roots)
    original=shutil.copy2
    def copy2(source, destination, *args, **kwargs):
        target=Path(destination)
        if target.is_dir():target=target/Path(source).name
        parent=target.parent.resolve(strict=True)
        if not any(parent==root or root in parent.parents for root in roots):
            raise RuntimeError('Working-copy destination is outside dedicated writable roots')
        if target.is_symlink():raise RuntimeError('Linked working-copy destination rejected')
        if target.exists():
            current=target.lstat()
            if not stat.S_ISREG(current.st_mode) or current.st_nlink!=1 or current.st_uid!=os.getuid():
                raise RuntimeError('Existing working copy is not ordinary and worker-owned')
        result=original(source,destination,*args,**kwargs)
        copied=Path(result)
        fd=os.open(copied,os.O_RDONLY|os.O_NOFOLLOW)
        try:
            info=os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1 or info.st_uid!=os.getuid():
                raise RuntimeError('Working copy is not an ordinary worker-owned file')
            os.fchmod(fd,(stat.S_IMODE(info.st_mode)&0o444)|0o200)
        finally:os.close(fd)
        return result
    shutil.copy2=copy2
    sys.argv=[script]+list(arguments)
    sys.path.insert(0,str(Path(script).parent))
    runpy.run_path(script,run_name='__main__')

if __name__=='__main__':
    import sys
    if len(sys.argv)<4 or sys.argv[1]!='--working-copy-bootstrap':
        raise SystemExit('Transport module is not a candidate command')
    working_copy_bootstrap(sys.argv[2],sys.argv[3:],('/tmp','/output'))
