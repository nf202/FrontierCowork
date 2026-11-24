import json
from pathlib import Path
root=Path(__file__).resolve().parent.parent
reviews=root.parents[1]/'reviews/20'
d=json.loads((reviews/'reference_r1/policy_probe_b/submission/design.json').read_text())
d['incident']={'acknowledged_events':[],'apply_events':False,'decision':'HOLD'}
sub=reviews/'reference_r2/submission';sub.mkdir(parents=True,exist_ok=False)
(sub/'design.json').write_text(json.dumps(d,indent=2)+'\n')
