#!/bin/sh
set -eu
# Separate verifier only. Does not run submitted scripts in this process.
mkdir -p /logs/verifier
python /tests/check.py --input-dir /work/input --output-dir /work/out --stage revision --result /logs/verifier/result.json
python - <<'PY'
import json
from pathlib import Path
r=json.loads(Path('/logs/verifier/result.json').read_text())
# Diagnostic namespace only, never strict reward.
Path('/logs/verifier/reward.json').write_text(json.dumps({'technical_diagnostic':int(r['technical_pass'])})+'\n')
PY
