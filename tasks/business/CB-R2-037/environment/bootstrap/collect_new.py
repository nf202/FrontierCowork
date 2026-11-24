"""Trusted RO collection of explicitly named public artifacts; no recursive private walk."""
import base64,hashlib,json,sys
from pathlib import Path
stage=int(sys.argv[1]);O=Path('/model-workspace/output');result={'stage':stage}
for name,key in [('scope_decision.json','scope_decision'),('clarification.json','clarification')]:
 p=O/name
 if p.is_file() and not p.is_symlink() and p.stat().st_size<1048576:result[key]=json.loads(p.read_text())
 else:result[key]=None
p=O/'preparation.xlsx'
if p.exists():
 if p.is_symlink() or not p.is_file() or p.stat().st_size>20*1024**2:raise ValueError('unsafe workbook')
 blob=p.read_bytes();result['preparation_workbook']={'base64':base64.b64encode(blob).decode(),'bytes':len(blob),'sha256':hashlib.sha256(blob).hexdigest()}
Path('/trusted-state/new-stage-'+str(stage)+'.json').write_text(json.dumps(result,indent=2)+'\n')

if stage==1:
 from clarification_bridge import process
 process(Path('/bridge-public'),Path('/trusted-state'))
