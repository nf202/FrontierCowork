"""Actual submission capture only. No question, reply or synthetic pending receipt."""
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path
def raw(p):
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        a=os.fstat(f.fileno());b=f.read();z=os.fstat(f.fileno());c=Path(p).lstat()
        ident=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
        if not stat.S_ISREG(a.st_mode) or ident(a)!=ident(z) or ident(a)!=ident(c):raise ValueError('submission file drift')
    return b
def capture(stage,native_bytes,workspace,root):
    if type(stage)is not int or stage not in (1,2,3):raise ValueError('checkpoint')
    root=Path(root);workspace=Path(workspace);native=json.loads(native_bytes)
    if native['task_id'] not in ('CB-R2-023','CB-R2-024'):raise ValueError('task')
    target=root/'known-submissions'/str(stage);target.mkdir(parents=True,exist_ok=False)
    files={'native.json':native_bytes}
    if native['task_id']=='CB-R2-024':files['internal_slots.xlsx']=raw(workspace/'output/internal_slots.xlsx')
    for name,b in files.items():
        with (target/name).open('xb') as f:f.write(b)
    receipt={'kind':'actual_submission','stage':stage,'actual_question_or_reply':False,'files':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)} for n,b in files.items()}}
    with (target/'binding.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    (root/'after.json').write_bytes(native_bytes)
    with (root/f'stage-{stage}.json').open('xb') as f:f.write(native_bytes)
    return receipt
if __name__=='__main__':
    stage=int(sys.argv[1]);r=subprocess.run(['/home/frappe/frappe-bench/env/bin/python','-B','/runtime/native_snapshot.py'],capture_output=True,check=True,timeout=60)
    capture(stage,r.stdout,'/workspace','/trusted-state')
