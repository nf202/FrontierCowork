#!/usr/bin/env python3
"""Run only by owner/harness after r00 exists. Retain issued JSON outside solver root."""
import argparse,hashlib,json,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
from evaluate import check_revision,secure_files
p=argparse.ArgumentParser();p.add_argument('--baseline',required=True);p.add_argument('--out',required=True);a=p.parse_args()
base=Path(a.baseline);out=Path(a.out);root=Path(__file__).resolve().parents[1]
assert not out.exists(),'event output must be new'
secure_files(base)
receipt=json.loads((base/'receipt.json').read_text());assert receipt['stage']=='initial'
expected={'bridge.FCStd','bridge.step','load_sheet.ods','beam_results.csv','station_table.csv','native_readback.json','native.log'}
assert set(receipt['files'])==expected,'complete initial artifact set required'
assert {p.name for p in base.iterdir()}==expected|{'receipt.json'},'unexpected initial artifact'
for name,digest in receipt['files'].items():
    assert '/' not in name and not (base/name).is_symlink()
    assert hashlib.sha256((base/name).read_bytes()).hexdigest()==digest
# A first solve may reveal a failed design, but it must actually be a native
# solve with independently reproducible inputs/results. Goal acceptance is
# checked separately; the event does not certify structural safety.
verification=check_revision(base,False,enforce_design=False)
event=json.loads((root/'late_event/clarification.json').read_text())
event['baseline_receipt_sha256']=hashlib.sha256((base/'receipt.json').read_bytes()).hexdigest()
event['baseline_inventory']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.iterdir())}
out.mkdir(parents=True);(out/'clarification.json').write_text(json.dumps(event,indent=2)+'\n')
(out/'baseline_verification.json').write_text(json.dumps(verification,indent=2)+'\n')
shutil.copy2(root/'late_event/load_clarification.pdf',out/'load_clarification.pdf')
print(event['baseline_receipt_sha256'])
