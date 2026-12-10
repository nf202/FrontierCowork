"""Native recalc evidence retention; never removes mutation inputs or outputs."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path('/logs/verifier/native-calculations')
class retained_calc_dir:
 def __enter__(self):
  ROOT.mkdir(parents=True,exist_ok=True)
  for index in range(1000):
   p=ROOT/f'case-{index:04}'
   try:p.mkdir();self.path=p;return str(p)
   except FileExistsError:continue
  raise RuntimeError('Too many calculation checkpoints')
 def __exit__(self,*args):return False
def logged_run(command,**kwargs):
 p=Path(command[command.index('--input')+1]).parent
 r=subprocess.run(command,**kwargs)
 (p/'native.stdout').write_bytes(r.stdout or b'');(p/'native.stderr').write_bytes(r.stderr or b'')
 files={x.name:{'bytes':x.stat().st_size,'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in p.iterdir() if x.is_file() and x.name!='receipt.json'}
 (p/'receipt.json').write_text(json.dumps({'command':command,'returncode':r.returncode,'files':files,'native_calc':True},indent=2)+'\n')
 return r
