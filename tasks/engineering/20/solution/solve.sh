#!/bin/sh
set -eu
mkdir -p /workspace/submission
cp /solution/reference_design.json /workspace/submission/design.json
python3 -I /opt/cowork/operator.py baseline
python3 -I /opt/cowork/operator.py issue
python3 -I - <<'EDIT_DESIGN'
from pathlib import Path
import json
p=Path('/workspace/submission/design.json');d=json.loads(p.read_text());e=json.loads(Path('/workspace/inbox/events.json').read_text());d['incident'].update(apply_events=True,acknowledged_events=[v['event_id'] for v in e['events']]);p.write_text(json.dumps(d,indent=2)+chr(10))
EDIT_DESIGN
/usr/bin/python3 -I -S /public/launch.py --submission /workspace/submission --output /workspace/submission/output --stage full --events /workspace/inbox/events.json
python3 -I /solution/reference_finish.py
