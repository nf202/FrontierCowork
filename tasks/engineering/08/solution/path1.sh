#!/bin/sh
set -eu
python3 - <<'PY'
import json,subprocess
from pathlib import Path
r=json.loads(Path('/workspace/.cowork-operator/response.json').read_text())
blank=r['result']['payload']['blank_id']
Path('/workspace/blank1.json').write_text(json.dumps(blank))
subprocess.run(['python3','/opt/cowork/operator.py','run_path','--arguments',json.dumps({'stage':'r1','blank_id':blank})],check=True)
PY
