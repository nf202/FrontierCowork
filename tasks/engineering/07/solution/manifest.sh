#!/bin/sh
set -eu
python3 - <<'PY'
import hashlib,json
from pathlib import Path
r=Path('/workspace');names=('alignment.FCStd','alignment.step','profile.csv','nodes.nod.xml','edges.edg.xml','connections.con.xml','demand.rou.xml','detectors.add.xml','signals.add.xml')
canonical=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
hashes=lambda p:{name:hashlib.sha256((p/name).read_bytes()).hexdigest() for name in names}
checkpoint=json.loads((r/'output/checkpoint.json').read_text())['payload'];event=json.loads((r/'output/released_incident.json').read_text())['payload']
geometry=json.loads((r/'geometry_observation.json').read_text())
manifest=dict(decision='RELEASE',baseline_hashes=hashes(r/'candidate/baseline'),incident_hashes=hashes(r/'candidate/incident'),event_sha256=hashlib.sha256(canonical(event)).hexdigest(),checkpoint_sha256=hashlib.sha256(canonical(checkpoint)).hexdigest(),endpoint=geometry['endpoint'],engineering_note='Terrain-bound native alignment and exact ten-metre profile are preserved across both seeded baseline checks and the closed-edge/emergency-priority incident. Fresh native traffic outputs and detector relocation establish the two legal detours and retained survey geometry.')
(r/'candidate/manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
PY
python3 /opt/cowork/operator.py verify
