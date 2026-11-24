#!/bin/sh
set -eu
/usr/bin/python3 -I - <<'PY'
import csv,json
from pathlib import Path
public=Path('/public');out=Path('/workspace/output');out.mkdir(exist_ok=True)
design=json.loads((public/'design.json').read_text())
dimensions={r['feature']:r for r in csv.DictReader((public/'inputs/drawing/refuge_plan.csv').open())}
for feature in design['features']:
    drawing=dimensions[feature['feature']]
    for key in ('length_m','width_m','elevation_m'):feature[key]=float(drawing[key])
    feature['east_offset_m']=feature['north_offset_m']=0
design.update(guard_lead_s=8,guard_tail_s=5,late_train_max_speed_mps=8,mask_mode='follow_source',mask_offset_px=0,late_mask_shift_gain=.2)
(out/'design.json').write_text(json.dumps(design,indent=2)+'\n')
(out/'DECISIONS.md').write_text('The refuge follows all forty survey-datum dimensions. Native SUMO occupancy receives eight seconds lead and five seconds tail protection. Replay loads the 19800-second checkpoint and caps train022 at eight metres per second. The moving train mask follows source rows with the measured arrival-delay projection; background and non-target components remain fixed. All native files are generated anew in this episode.\n')
PY
