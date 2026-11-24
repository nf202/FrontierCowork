"""Trusted baseline sealing boundary. MIT."""
import hashlib,json,os,stat
from pathlib import Path
root=Path('/workspace/output/r0'); seal=Path('/seals/baseline.json')
assert not seal.exists(),'Baseline already sealed'
assert root.is_dir() and not root.is_symlink(),'r0 directory required'
for n in ['native/eplusout.sql','model.json','closed_loop.csv','metrics.json','procurement.json']:
    assert (root/n).is_file(),f'missing {n}'
files={}; snapshot=Path('/seals/r0');snapshot.mkdir(mode=0o700)
def capture(fd,destination,prefix=''):
    for name in sorted(os.listdir(fd)):
        child=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
        try:
            mode=os.fstat(child).st_mode; relative=prefix+name
            if stat.S_ISDIR(mode):
                dest=destination/name;dest.mkdir(mode=0o700);capture(child,dest,relative+'/')
            else:
                assert stat.S_ISREG(mode),'only regular files and directories allowed'
                assert os.fstat(child).st_size<100_000_000,'baseline file too large'
                with os.fdopen(os.dup(child),'rb') as src:data=src.read()
                (destination/name).write_bytes(data);files[relative]=hashlib.sha256(data).hexdigest()
        finally:os.close(child)
fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
try:capture(fd,snapshot)
finally:os.close(fd)
assert files,'empty baseline'
seal.write_text(json.dumps({'schema':'commissioning-41-seal-v1','files':files},sort_keys=True,indent=2)+'\n')
seal.chmod(0o400)
bulletin=Path('/workspace/bulletin.jsonl')
assert not bulletin.exists() and not bulletin.is_symlink()
bulletin.write_bytes(Path('/opt/task/bulletin.jsonl').read_bytes());bulletin.chmod(0o444)
print('Baseline sealed. Read /workspace/bulletin.jsonl and write output/r1. Root seal is independently checked by verifier.')
