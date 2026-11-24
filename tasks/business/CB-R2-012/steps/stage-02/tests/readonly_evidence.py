"""Trusted grader checks: original files and native business objects are evidence."""
import hashlib, json, stat
from pathlib import Path

def check_sources(spec, ck, workspace=Path('/workspace')):
 for name, meta in spec['readonly_sources'].items():
  p=workspace/name
  try:
   assert not p.is_symlink() and all(not q.is_symlink() for q in p.parents)
   s=p.stat();assert stat.S_ISREG(s.st_mode)
   with p.open('rb') as f:
    h=hashlib.file_digest(f,'sha256').hexdigest() if hasattr(hashlib,'file_digest') else hashlib.sha256(f.read()).hexdigest()
   ok=s.st_size==meta['bytes'] and h==meta['sha256']
  except (OSError,AssertionError):ok=False
  ck('readonly_source:'+name,ok)

def snapshot_rows(state):
 assert isinstance(state,dict) and isinstance(state.get('doctypes'),dict) and state['doctypes']
 result={}
 for dt,rows in state['doctypes'].items():
  assert isinstance(dt,str) and isinstance(rows,list)
  assert all(isinstance(d,dict) and isinstance(d.get('name'),str) and d['name'] for d in rows)
  assert len({d['name'] for d in rows})==len(rows)
  result[dt]=json.dumps(sorted(rows,key=lambda d:d['name']),sort_keys=True,ensure_ascii=False,allow_nan=False)
 return result

def check_native(before, after, ck):
 # Whole typed objects, including descriptions, human notes, identities and
 # all existing populations; no last-snapshot rebase and no self-report input.
 a=snapshot_rows(before);b=snapshot_rows(after)
 ck('readonly_native_doctype_population',set(a)==set(b))
 ck('readonly_native_initial',json.dumps(before['initial'],sort_keys=True)==json.dumps(after['initial'],sort_keys=True))
 for dt in sorted(a):ck('readonly_native:'+dt,dt in b and a[dt]==b[dt])
 ck('no_submitted_native_documents',not after.get('unexpected_submitted'))

def verify_state(ck, state_root=Path('/trusted-state')):
 check_native(json.loads((state_root/'before.json').read_text()),json.loads((state_root/'after.json').read_text()),ck)
