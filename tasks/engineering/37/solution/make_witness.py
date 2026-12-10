#!/usr/bin/env python3
"""Private engineering feasibility authoring, never included in public bundle."""
import argparse
import csv
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
import sys

sys.path.insert(0, '/task/runtime' if Path('/task/runtime').exists() else str(Path(__file__).resolve().parents[1] / 'public/runtime'))
import run

def build(destination, rate_scale=1):
    run.init(destination)
    root=Path(destination)
    subprocess.run(['netconvert','--node-files',str(root/'nodes.nod.xml'),'--edge-files',str(root/'edges.edg.xml'),
                    '--output-file',str(root/'temporary.net.xml')],check=True,capture_output=True)
    net=ET.parse(root/'temporary.net.xml').getroot()
    signals=ET.Element('additional')
    for logic in net.findall('tlLogic'):
        logic.set('programID','calibrated')
        width=len(logic.find('phase').get('state'))
        for phase in list(logic): logic.remove(phase)
        for duration,state in ((50,'g'*width),(4,'y'*width),(2,'r'*width)):
            ET.SubElement(logic,'phase',duration=str(duration),state=state)
        signals.append(logic)
    ET.ElementTree(signals).write(root/'signals.add.xml')
    (root/'temporary.net.xml').unlink()
    lanes=[0,0,2,0,1,1,0,1,2,0,1,1,0,1,1,0]
    detectors=ET.parse(root/'detectors.add.xml')
    for index,det in enumerate(detectors.getroot()): det.set('lane',f'e{index:03}_{lanes[index]}')
    detectors.write(root/'detectors.add.xml')
    # Candidate rates are a private engineering hypothesis, not metric values.
    # Native measurement must establish both RMSE and the distinct GEH objective.
    rates=[210,135.384615,284.615385,105.384615,70,470.769231,.01,327.692308,223.846154,.01,.01,60.769231,254.615385,70,275.384615,570]
    demand=ET.parse(root/'demand.rou.xml')
    for flow in demand.getroot().findall('flow'):
        if flow.get('id').startswith('od'):
            idx=int(flow.get('id')[2:])
            flow.set('vehsPerHour',str(max(.01,rates[idx]*rate_scale if idx<16 else .01)))
            flow.set('departLane','0')
    elements=list(demand.getroot())
    for x in elements:demand.getroot().remove(x)
    for x in sorted(elements,key=lambda x:(0 if x.tag in ('vType','route') else 1,float(x.get('begin',x.get('depart','0'))))):
        demand.getroot().append(x)
    demand.write(root/'demand.rou.xml')
    run.write(root/'controller.json',dict(mode='feedback',fixed_kw=200,gain=20,target_c=26,max_kw=80,hospital_priority=1))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('destination',type=Path);parser.add_argument('--scale',type=float,default=1)
    args=parser.parse_args();build(args.destination,args.scale)
