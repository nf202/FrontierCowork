"""Host-built byte manifests and a stdlib-only pre-native mount verifier.

No authority keys or author inputs are included. The bootstrap itself is carried
in the Docker argv, so a truncated bind cannot replace the checker of that bind.
"""
import hashlib
import json
from pathlib import Path


def sha(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def inventory(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("ordinary mounted input directory required")
    found = {}
    total = 0
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not (path.is_file() or path.is_dir()):
            raise ValueError("unsafe mounted input member")
        if path.is_file():
            if path.stat().st_nlink != 1:
                raise ValueError("mounted hardlink rejected")
            total += path.stat().st_size
            found[path.relative_to(root).as_posix()] = sha(path)
    if len(found) > 3000 or total > 256 * 1024 * 1024:
        raise ValueError("mounted input proof exceeds declared guard bounds")
    return found


def prepare(event, directories, files):
    """directories: container -> (host, AST-check trusted Python); files likewise."""
    manifest = {
        "directories": {container: {"files": inventory(host), "check_python": check_python}
                        for container, (host, check_python) in directories.items()},
        "files": {container: {"sha256": sha(host), "check_python": check_python}
                  for container, (host, check_python) in files.items()},
    }
    path = Path(event) / "mounted_bytes.json"
    path.write_text(json.dumps(manifest, sort_keys=True) + "\n")
    expected = sha(path)
    # verified_code also permits the caller to execute the exact checked entry
    # bytes, rather than reopening that entry across the bind transport.
    bootstrap = f'''import ast,hashlib,json,pathlib,sys
p=pathlib.Path('/event/mounted_bytes.json')
raw=p.read_bytes()
if hashlib.sha256(raw).hexdigest()!={expected!r}:raise ValueError('mount manifest bytes changed')
manifest=json.loads(raw); verified_code={{}}
def checked(path,wanted,check_python):
 if path.is_symlink() or not path.is_file(): raise ValueError('unsafe mounted file: '+str(path))
 h=hashlib.sha256()
 with path.open('rb') as stream:
  for block in iter(lambda:stream.read(1048576),b''):h.update(block)
 if h.hexdigest()!=wanted: raise ValueError('mounted bytes differ: '+str(path))
 if check_python and path.suffix=='.py':
  code=path.read_bytes()
  if hashlib.sha256(code).hexdigest()!=wanted: raise ValueError('mounted code changed during read')
  ast.parse(code,filename=str(path));verified_code[str(path)]=code
for root,spec in manifest['directories'].items():
 base=pathlib.Path(root); members=list(base.rglob('*'))
 if not base.is_dir() or base.is_symlink() or any(x.is_symlink() or not(x.is_file() or x.is_dir()) for x in members):raise ValueError('unsafe mounted tree')
 actual={{str(x.relative_to(base)) for x in members if x.is_file()}}
 if actual!=set(spec['files']):raise ValueError('mounted file set differs: '+root)
 for relative,wanted in spec['files'].items():checked(base/relative,wanted,spec['check_python'])
for name,spec in manifest['files'].items():checked(pathlib.Path(name),spec['sha256'],spec['check_python'])
print('MOUNTED_BYTES_VERIFIED '+{expected!r},flush=True)
'''
    return bootstrap, expected
