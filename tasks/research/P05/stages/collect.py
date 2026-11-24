"""Integrator-owned one-stage collect helper; no execution/model/runtime entitlement."""
from pathlib import Path
import argparse, hashlib, json, shutil, datetime
p=argparse.ArgumentParser();p.add_argument('--submission',type=Path,required=True);p.add_argument('--archive',type=Path,required=True);a=p.parse_args()
src=a.submission.resolve();dst=a.archive.resolve()
if dst==src or src in dst.parents:raise SystemExit('Archive must be separate from live submission')
if dst.exists():raise SystemExit('Archive must be a new episode-specific directory; never overwrite')
files=list(src.rglob('*'))
if any(x.is_symlink() for x in files):raise SystemExit('Symlinks require integrator review, not implicit dereference')
shutil.copytree(src,dst/'out')
entries=[{'path':str(p.relative_to(dst)), 'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in (dst/'out').rglob('*') if p.is_file()]
(dst/'collection_manifest.json').write_text(json.dumps({'kind':'file_collection_only','collected_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'artifacts':entries,'runtime_validity':'not_assessed','native_reopen':'pending','strict_pass':None},indent=2)+'\n')
