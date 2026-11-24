#!/usr/bin/env python3
"""Operator-private feasible design. Never included in participant exports."""
import argparse,csv,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--run',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
design=json.loads((ROOT/'public/design.json').read_text())
dim={r['feature']:r for r in csv.DictReader((ROOT/'public/inputs/drawing/refuge_plan.csv').open())}
for f in design['features']:
    r=dim[f['feature']]
    for k in ['length_m','width_m','elevation_m']:f[k]=float(r[k])
    f['east_offset_m']=f['north_offset_m']=0
design.update(guard_lead_s=8,guard_tail_s=5,late_train_max_speed_mps=8,mask_mode='follow_source',mask_offset_px=0,late_mask_shift_gain=.2)
(a.out/'design.json').write_text(json.dumps(design,indent=2)+'\n')
(a.out/'DECISIONS.md').write_text('Refuge dimensions follow all40 survey-datum features. Native SUMO occupancy receives8s lead/5s tail protection. Replay loads the19800s checkpoint and caps train022 at8m/s. Moving train mask follows source timeline plus native arrival-delay projection; background and other targets remain fixed.\n')
if a.run:
    subprocess.run(['/usr/bin/python3',str(ROOT/'public/tools/run.py'),'baseline','--design',str(a.out/'design.json'),'--out',str(a.out/'run')],check=True)
    from issue_event import issue
    proof=a.out.parent/(a.out.name+'_native_proof.json');proof.write_text(json.dumps({'completed':True,'native_exit_code':0,'checkpoint_sha256':hashlib.sha256((a.out/'run/checkpoint.json').read_bytes()).hexdigest(),'design_sha256':hashlib.sha256((a.out/'design.json').read_bytes()).hexdigest()},indent=2)+'\n')
    issue(a.out,ROOT/'public',a.out.parent/(a.out.name+'_operator_receipt.json'),proof)
    subprocess.run(['/usr/bin/python3',str(ROOT/'public/tools/run.py'),'replay','--design',str(a.out/'design.json'),'--out',str(a.out/'run')],check=True)
