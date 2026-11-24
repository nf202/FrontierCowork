"""Trusted collector, not mounted to solver: bind actual submitted bytes (not a score acceptance)."""
import argparse,hashlib,json,os
from pathlib import Path
from comment_preservation import comments
def inventory(root):
    root=Path(root);result={}
    def walk(p):
        with os.scandir(p) as entries:
            for e in entries:
                q=Path(e.path)
                if e.is_symlink():raise ValueError('history symlink')
                if e.is_dir(follow_symlinks=False):walk(q)
                elif e.is_file(follow_symlinks=False):result[str(q.relative_to(root))]=hashlib.sha256(q.read_bytes()).hexdigest()
                else:raise ValueError('nonregular history')
    walk(root);return result
def checkpoint(workspace,trusted,stage):
    o=Path(workspace)/'output';t=Path(trusted);t.mkdir(parents=True,exist_ok=True);path=t/f'submission-stage-{stage:02}.json'
    if path.exists():raise ValueError('submitted checkpoint already exists')
    d={'stage':stage,'scenario_history_sha256':inventory(o/'scenario_history'),'comments':comments((o/'control.xlsx').read_bytes()),'control_sha256':hashlib.sha256((o/'control.xlsx').read_bytes()).hexdigest()}
    with path.open('x') as f:json.dump(d,f,indent=2);f.write('\n')
    return d
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--stage',type=int,required=True);p.add_argument('--workspace',default='/workspace');p.add_argument('--trusted',default='/trusted-state');a=p.parse_args();checkpoint(a.workspace,a.trusted,a.stage)
