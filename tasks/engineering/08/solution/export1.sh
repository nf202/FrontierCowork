#!/bin/sh
set -eu
python3 - <<'PY'
import json,subprocess
from pathlib import Path
subprocess.run(['python3','/opt/cowork/operator.py','export_revision','--arguments',json.dumps({'stage':'r1','blank_id':json.loads(Path('/workspace/blank1.json').read_text())})],check=True)
PY
