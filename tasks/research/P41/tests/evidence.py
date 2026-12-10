"""Producer archive plus a consuming gate; no scientific scoring is performed here."""
from pathlib import Path
import hashlib,json,sys

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(root):
 out={}
 for p in sorted(root.rglob('*')):
  if p.is_symlink():raise RuntimeError('native_evidence_symlink')
  if p.is_file() and p!=root/'manifest.json':out[str(p.relative_to(root))]=sha(p)
 return out

def seal(root):
 (root/'manifest.json').write_text(json.dumps({'schema_version':2,'algorithm':'sha256','files':files(root)},indent=2)+'\n')

def verify_native(source,root):
 m=json.loads((root/'manifest.json').read_text())
 if m!={'schema_version':2,'algorithm':'sha256','files':files(root)}:raise RuntimeError('native_evidence_inventory_mismatch')
 r=json.loads((root/'native.json').read_text())
 if r.get('status')!='complete' or r.get('reopen_ok') is not True or r.get('source_sha256')!=sha(source):raise RuntimeError('native_completion_or_source_mismatch')
 expected=[source,root/'reopened.xlsx']
 if r.get('formula_edit_probe') is not None:expected.append(root/'formula_edited.xlsx')
 loads=r.get('loads',[])
 if len(loads)!=len(expected):raise RuntimeError('native_load_coverage')
 for i,(event,p) in enumerate(zip(loads,expected),1):
  if not (event.get('sequence')==i and event.get('source')==str(p) and event.get('source_sha256')==sha(p)
          and event.get('macro_execution')==0 and event.get('update_doc_mode')==0
          and event.get('threaded_formula_calculation') is False and event.get('policy_verified') is True
          and event.get('load_attempted') is True and event.get('loaded') is True):raise RuntimeError('native_load_policy_or_artifact_mismatch')
 if (root/'native.exit').read_text().strip()!='0' or not (root/'render.pdf').is_file():raise RuntimeError('native_exit_or_render_missing')
 return r

if __name__=='__main__':seal(Path(sys.argv[1]))
