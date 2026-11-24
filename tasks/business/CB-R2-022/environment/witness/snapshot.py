from pathlib import Path
import hashlib,json
root=Path('/output');files={}
for p in root.rglob('*'):
 if p.is_symlink():raise ValueError('Output symlink is not a verifiable artifact')
 if p.is_file():files[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps({'output_sha256':files},sort_keys=True))
