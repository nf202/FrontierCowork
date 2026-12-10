from pathlib import Path
import hashlib,json
root=Path('/output');files={}
for p in root.rglob('*'):
 if p.is_symlink():raise ValueError('Output symlink is not a verifiable artifact')
 if p.is_file():files[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
handoffs={}
for name,p in [('output',root/'handoff.md'),('root',Path('/agent-workspace/handoff.md'))]:
 if p.is_symlink():raise ValueError('Handoff symlink is not a verifiable artifact')
 if p.is_file():
  data=p.read_bytes()
  handoffs[name]={'sha256':hashlib.sha256(data).hexdigest(),'nonempty':bool(data.decode('utf-8').strip())}
print(json.dumps({'output_sha256':files,'handoff_files':handoffs},sort_keys=True))
