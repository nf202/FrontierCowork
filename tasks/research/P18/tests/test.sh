#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
chmod 700 /logs/verifier
/usr/bin/python3 /tests/check.py --input-dir /tests/input --output-dir /work/out --result /logs/verifier/result.json
/usr/bin/python3 - <<'PY'
import json
from pathlib import Path
r=json.loads(Path('/logs/verifier/result.json').read_text())
if r.get('evaluation_status')=='invalid':
    raise SystemExit('Evaluation invalid: inspect result.json; no technical reward emitted')
Path('/logs/verifier/reward.txt').write_text(str(r['technical_diagnostic']))
PY
