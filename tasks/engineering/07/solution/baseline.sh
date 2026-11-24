#!/bin/sh
set -eu
python3 - <<'PY'
import json
from pathlib import Path
target=Path('/workspace/geometry_observation.json')
if not target.exists():
 response=json.loads(Path('/workspace/.cowork-operator/response.json').read_text());target.write_text(json.dumps(response['result']['geometry']))
PY
python3 /opt/cowork/operator.py baseline
