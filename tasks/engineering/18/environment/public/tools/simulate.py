#!/usr/bin/env python3
"""Replay a real SUMO state and apply the submitted late speed restriction."""
import argparse,json,os,sys,xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0,'/usr/share/sumo/tools')
import traci
p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--state',required=True);p.add_argument('--out',required=True);p.add_argument('--speed',type=float,required=True);a=p.parse_args();out=Path(a.out)
cmd=['sumo','-c',a.config,'--load-state',a.state,'--begin','19800','--end','86400','--tripinfo-output',str(out/'tripinfo.xml'),'--fcd-output',str(out/'fcd.xml'),'--fcd-output.period','1','--duration-log.disable','--no-step-log','--seed','2007','--collision.action','warn','--time-to-teleport','-1','--tripinfo-output.write-unfinished','true']
ix=cmd.index('--fcd-output.period');del cmd[ix:ix+2]
cmd+=['--xml-validation','never']
config=ET.parse(a.config).getroot();additional=ET.parse(config.find('input/additional-files').attrib['value'])
for e in additional.getroot().findall('timedEvent'):e.set('dest',str(out/'tls_states.xml'))
additional.write(out/'crossing.add.xml');cmd+=['--additional-files',str(out/'crossing.add.xml')]
traci.start(cmd,stdout=(out/'sumo.stdout.log').open('w'));touched=[];maxspeed=0
while traci.simulation.getTime()<20500:
    traci.simulationStep()
    if 'train022' in traci.vehicle.getIDList():
        traci.vehicle.setMaxSpeed('train022',a.speed);maxspeed=max(maxspeed,traci.vehicle.getSpeed('train022'));touched.append(traci.simulation.getTime())
traci.simulationStep(86400);traci.close()
(out/'control_applied.json').write_text(json.dumps({'train':'train022','first_applied_s':min(touched) if touched else None,'samples':len(touched),'requested_speed_mps':a.speed,'observed_peak_mps':maxspeed},indent=2)+'\n')
