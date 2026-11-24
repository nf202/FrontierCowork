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

def prepare(out):
    out=Path(out)
    if out.is_symlink() or not out.is_dir() or any(out.iterdir()):
        raise RuntimeError('Worker output grant requires a new empty real directory')
    name='native-output-grant-'+uuid.uuid4().hex[:12]
    # Preserve the host owner; grant only the fixed worker group and keep all
    # other users out. Setgid carries the group onto generated child paths.
    # This trusted helper has no candidate/input/authority/key mount at all.
    code="import json,os,stat; p='/out'; f=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW); before=os.fstat(f); assert stat.S_ISDIR(before.st_mode); assert not os.listdir(f); os.fchown(f,-1,65534); os.fchmod(f,0o2770); after=os.fstat(f); assert after.st_uid==before.st_uid and after.st_gid==65534 and stat.S_IMODE(after.st_mode)==0o2770; print(json.dumps({'schema':'native-output-admission-v1','owner_uid_preserved':True,'worker_gid':65534,'directory_mode':'2770','other_users_denied':True})); os.close(f)"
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
    if receipt.get('worker_gid')!=65534 or receipt.get('directory_mode')!='2770':raise RuntimeError('Wrong native-output admission receipt')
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
                    if total>402653184:raise ValueError('Native inputs exceed bounded workspace size')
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
