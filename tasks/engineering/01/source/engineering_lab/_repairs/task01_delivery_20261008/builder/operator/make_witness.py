#!/usr/bin/env python3
"""Private author-only source preparation. Never include in contestant export."""
import argparse, json, shutil
from pathlib import Path
ap=argparse.ArgumentParser(); ap.add_argument('--session-root',type=Path,required=True); ap.add_argument('--phase',choices=['pnr','suffix'],required=True); args=ap.parse_args()
out=args.session_root/'workspace/output'; submission=out/'submission'; source=args.session_root/'workspace/starter/assets'
if args.phase=='pnr':
    for group,names in {'rtl':['edge_controller.sv','flow.sdc','openroad_config.mk'],'spice':['power.cir','analog_monitor.sp','loadstep.csv'],'cad':['package_fixture.FCStd','package_envelope.step']}.items():
        (submission/group).mkdir(parents=True,exist_ok=True)
        for name in names: shutil.copyfile(source/name,submission/group/name)
    config=(submission/'rtl/openroad_config.mk').read_text().replace('export CORE_UTILIZATION := 62','export DIE_AREA := 0 0 100 100\nexport CORE_AREA := 10 10 90 90\nexport PLACE_DENSITY := 0.3')
    (submission/'rtl/openroad_config.mk').write_text(config)
    rev={'revision_id':'author-r1','decision':'Use a 100 um die with an explicit 80 um core so the fixed tiny controller fits the SKY130 power grid; inspect native routing before accepting.','changed_files':['rtl/openroad_config.mk']}
else:
    pnr=sorted((out/'runs').glob('pnr-*'))[-1]
    shutil.copyfile(pnr/'recommended_loadstep.csv',submission/'spice/loadstep.csv')
    power=(source/'power.cir').read_text().replace('.param VIN=5','.param VIN=1.5').replace('Rwire in out 0.2','Rwire in out 0.006')
    (submission/'spice/power.cir').write_text(power)
    rev={'revision_id':'author-r2','bulletin_revision':'edge-ctrl-r2','decision':'The late ECO requires less than 60 mV droop and 78 C junction. Use 6 milliohm path resistance and a 14 mm spreader; propagate measured PNR current into the whole transient and verify native heat/geometry.','changed_files':['rtl/openroad_config.mk','spice/power.cir','spice/loadstep.csv','cad/package_fixture.FCStd','cad/package_envelope.step']}
(out/'revision.json').write_text(json.dumps(rev,indent=2)+'\n')
print(json.dumps({'prepared':args.phase}))
