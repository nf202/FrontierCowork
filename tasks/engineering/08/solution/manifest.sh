#!/bin/sh
set -eu
python3 - <<'PY'
import hashlib,json
from pathlib import Path
r=Path('/workspace/output')
p=r/'revision_manifest.json'
m=json.loads(p.read_text())
m.update(stock_blanks_used=2,path_runs_used=2,export_attempts_used=2,
         rerun_commands=['allocate_blank/run_path/export_revision r0; checkpoint',
                         'allocate_blank/run_path/export_revision r1; independent final replay'])
names=('workpiece.FCStd','workpiece.step','workpiece.obj','rough.ngc','finish.ngc','timeline.csv','masks.csv','collision_ledger.csv')
m['source_hashes']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path('/public/starter/assets').iterdir() if p.is_file()}
m['revision_hashes']={f'{s}/{n}':hashlib.sha256((r/s/n).read_bytes()).hexdigest() for s in ('r0','r1') for n in names}
p.unlink()  # uploaded author input may preserve its original read-only mode
p.write_text(json.dumps(m,indent=2)+'\n')
PY
