#!/usr/bin/env python3
"""Legacy receiver export. Inspect its coordinate handling before release.

Run with /usr/bin/python3 (FreeCAD libraries are in PYTHONPATH in the runtime).
The utility is editable assistance, not an acceptance oracle.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
sys.path[:0]=['/usr/lib/freecad/lib','/usr/share/freecad/Ext','/usr/share/freecad/Mod']
import FreeCAD as App
import Part

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def csvout(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def export(native,contract_path,out):
    out.mkdir(parents=True,exist_ok=True)
    contract=json.loads(contract_path.read_text());d=App.openDocument(str(native));d.recompute()
    assets={o.AssetId:o for o in d.Objects if 'AssetId' in o.PropertiesList}
    deck=assets['BC28-DECK'];supports=[assets[k] for k in contract['required_assets']]
    # Legacy v1 treated shapes as already being in site coordinates.
    def worldshape(o):return o.Shape.copy()
    shapes=[worldshape(o) for o in [deck]+supports]
    Part.makeCompound(shapes).exportStep(str(out/'bridge_exchange.step'))
    regs=[]
    for o in supports:
        b=worldshape(o).BoundBox
        regs.append(dict(asset_id=o.AssetId,survey_id=o.SurveyId,east_m=b.Center.x/1000,north_m=b.Center.y/1000,
                         foot_height_m=b.ZMin/1000,seat_height_m=b.ZMax/1000))
    csvout(out/'support_register.csv',regs)
    first,last=regs[0],regs[-1];bb=worldshape(deck).BoundBox
    profile=[]
    for station in contract['station_chain_m']:
        a=station/48
        profile.append(dict(station_m=station,east_m=first['east_m']*(1-a)+last['east_m']*a,
                            north_m=first['north_m']*(1-a)+last['north_m']*a,
                            running_surface_m=bb.ZMax/1000,underside_m=bb.ZMin/1000,
                            clearance_m=bb.ZMin/1000-contract['crossing_top_m']))
    csvout(out/'profile.csv',profile)
    report=dict(revision=contract['revision'],native_sha256=sha(native),step_sha256=sha(out/'bridge_exchange.step'),
                support_register_sha256=sha(out/'support_register.csv'),profile_sha256=sha(out/'profile.csv'),
                support_count=len(supports),minimum_clearance_m=min(r['clearance_m'] for r in profile),
                running_surface_m=bb.ZMax/1000,decision='HOLD')
    (out/'release_report.json').write_text(json.dumps(report,indent=2)+'\n');App.closeDocument(d.Name)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--native',type=Path,required=True);p.add_argument('--contract',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();export(a.native,a.contract,a.out)
