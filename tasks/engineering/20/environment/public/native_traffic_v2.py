"""R2 native traffic: deterministic prefix reconstruction, never XML restart."""
import csv
import gzip
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

def prepare(public,out,design):
    inputs=public/'inputs'/'traffic'; cfg=design['traffic']
    net=ET.parse(inputs/'riverbend.net.xml')
    # Each three/four-arm junction has protected single-approach phases. This
    # prevents detoured left turns from relying on permissive conflict gaps.
    signals=ET.Element('additional')
    for source in net.getroot().findall('tlLogic'):
        node=ET.SubElement(signals,'tlLogic',id=source.get('id'),type='static',programID='delivery',offset='0')
        connections=[c for c in net.getroot().findall('connection') if c.get('tl')==source.get('id')]
        groups={}
        for c in connections:groups.setdefault(c.get('from'),[]).append(int(c.get('linkIndex')))
        count=max(int(c.get('linkIndex')) for c in connections)+1
        junctions={j.get('id'):(float(j.get('x')),float(j.get('y'))) for j in net.getroot().findall('junction')}
        for incoming,indices in sorted(groups.items()):
            road=next(e for e in net.getroot().findall('edge') if e.get('id')==incoming)
            start=junctions[road.get('from')];end=junctions[road.get('to')]
            east_west=abs(end[0]-start[0])>abs(end[1]-start[1])
            green=''.join('G' if i in indices else 'r' for i in range(count))
            ET.SubElement(node,'phase',duration=str(cfg['green_ew_s'] if east_west else cfg['green_ns_s']),state=green)
            if cfg['yellow_s']:
                ET.SubElement(node,'phase',duration=str(cfg['yellow_s']),state=''.join('y' if char in 'gG' else char for char in green))
            if cfg['all_red_s']:
                ET.SubElement(node,'phase',duration=str(cfg['all_red_s']),state='r'*len(green))
    ET.ElementTree(signals).write(out/'signals.xml')
    vtypes=ET.Element('additional')
    for kind in ('passenger','hgv'):
        ET.SubElement(vtypes,'vType',id=kind,vClass='passenger' if kind=='passenger' else 'truck',accel=str(cfg['accel'] if kind=='passenger' else cfg['accel']*0.65),decel='4.5',sigma=str(cfg['sigma']),tau=str(cfg['tau']),length='5' if kind=='passenger' else '10',minGap='2.5',maxSpeed='13.89' if kind=='passenger' else '11.11')
    ET.ElementTree(vtypes).write(out/'vtypes.xml')
    trips=ET.Element('routes')
    count=0;manifest=[]
    for i,vehicle in enumerate(ET.parse(inputs/'evacuation_requests.rou.xml').getroot().findall('vehicle')):
        route=vehicle.find('route'); edges=route.get('edges').split()
        ET.SubElement(trips,'trip',id='v%06d'%i,type=vehicle.get('type','passenger'),depart=vehicle.get('depart','0'),**{'from':edges[0],'to':edges[-1]})
        manifest.append({'source_index':i,'source_id':vehicle.get('id'),'native_id':'v%06d'%i,'source_type':vehicle.get('type','passenger'),'requested_depart_text':vehicle.get('depart','0'),'requested_depart_s':float(vehicle.get('depart','0')),'source_route':edges,'origin':edges[0],'destination':edges[-1]})
        count+=1
    trips[:]=sorted(list(trips),key=lambda n:(float(n.get('depart')),n.get('id')))
    ET.ElementTree(trips).write(out/'trips.xml')
    command=['duarouter','--net-file',str(inputs/'riverbend.net.xml'),'--route-files',str(out/'trips.xml'),'--additional-files',str(out/'vtypes.xml'),'--output-file',str(out/'routes.xml'),'--repair','--seed','73','--no-step-log','true']
    proc=subprocess.run(command,capture_output=True,text=True)
    (out/'duarouter.log').write_text(proc.stdout+proc.stderr)
    if proc.returncode: raise RuntimeError('native duarouter failed')
    if len(ET.parse(out/'routes.xml').getroot().findall('vehicle'))!=count: raise RuntimeError('native routing dropped demand')
    routed=ET.parse(out/'routes.xml')
    for node in list(routed.getroot()):
        if node.tag=='vType': routed.getroot().remove(node)
    routed.write(out/'routes.xml')
    native_routes={v.get('id'):v.find('route').get('edges').split() for v in routed.getroot().findall('vehicle')}
    if len(native_routes)!=count:raise RuntimeError('duplicate native demand IDs')
    for row in manifest:
        row['native_route']=native_routes[row['native_id']]
        if (row['native_route'][0],row['native_route'][-1])!=(row['origin'],row['destination']):raise RuntimeError('native routing changed source OD')
    (out/'demand_manifest.json').write_text(json.dumps({'schema':'campus-response.source-demand/v1','vehicles':manifest},indent=2)+'\n')
    detectors=ET.parse(inputs/'screenlines.add.xml')
    for e in detectors.getroot(): e.set('file',str(out/'detectors.xml'))
    detectors.write(out/'detector_setup.xml')
    return count

def run(public,out,design,events=None,reconstruct=None,stop_s=5400):
    from reconstruction import bind, verify_reference, verify_boundary
    record_vehicle_states=True
    prefix_trace=verify_reference(reconstruct,public,design) if reconstruct else None
    if events and not reconstruct:raise ValueError('incident requires a committed reconstruction prefix')
    out.mkdir(parents=True,exist_ok=False)
    os.environ['SUMO_HOME']='/usr/share/sumo'
    sys.path.insert(0,'/usr/share/sumo/tools')
    import traci
    inputs=public/'inputs'/'traffic'
    count=prepare(public,out,design)
    command=['sumo','--net-file',str(inputs/'riverbend.net.xml'),'--route-files',str(out/'routes.xml'),'--additional-files',','.join(str(out/name) for name in ('vtypes.xml','signals.xml','detector_setup.xml')),'--seed','73','--tripinfo-output',str(out/'tripinfo.xml'),'--no-step-log','true','--log',str(out/'sumo.log'),'--duration-log.disable','true','--time-to-teleport','-1','--end','5400']
    command[command.index('--end')+1]=str(stop_s)
    command += ['--save-state.rng','true','--save-state.precision','17','--collision.check-junctions','true','--xml-validation','never','--route-steps','0','--tripinfo-output.write-undeparted','true','--fcd-output',str(out/'vehicle_states.xml.gz'),'--precision','17','--fcd-output.attributes','id,lane,pos,speed']
    holds=[];pending_at_checkpoint=set();prefix_checked=0
    (out/'native_command.json').write_text(json.dumps(command,indent=2)+'\n')
    # In1.9.2 write-undeparted implies write-unfinished; don't set both.
    connection=traci.start(command,label=str(out),numRetries=2,stdout=open(out/'stdout.log','w'))
    conn=traci.getConnection(str(out)); rows=[]; applied=[]; closed=[]; entered_closed=0; previous_closed=set(); grandfathered=set()
    def reroute(vid,cohort):
        entry={'vehicle_id':vid,'cohort':cohort,'time_s':conn.simulation.getTime(),'pre_route':list(conn.vehicle.getRoute(vid))}
        try:
            conn.vehicle.rerouteTraveltime(vid)
            entry.update(success=True,exception=None)
        except traci.TraCIException as exc:
            entry.update(success=False,exception=str(exc))
        entry['post_route']=list(conn.vehicle.getRoute(vid))
        with (out/'reroute_attempts.jsonl').open('a') as log:log.write(json.dumps(entry,sort_keys=True)+'\n')
    if events:(out/'reroute_attempts.jsonl').write_text('')
    for tls in conn.trafficlight.getIDList():conn.trafficlight.setProgram(tls,'delivery')
    tc=traci.constants
    closure_edges={event['road_edge'] for event in (events or []) if 'road_edge' in event}
    for edge in conn.edge.getIDList():
        if not edge.startswith(':'):
            variables=[tc.LAST_STEP_VEHICLE_HALTING_NUMBER]
            if edge in closure_edges: variables.append(tc.LAST_STEP_VEHICLE_ID_LIST)
            conn.edge.subscribe(edge,variables)
    conn.simulation.subscribe([tc.VAR_DEPARTED_VEHICLES_IDS,tc.VAR_ARRIVED_VEHICLES_NUMBER,tc.VAR_COLLIDING_VEHICLES_NUMBER,tc.VAR_TELEPORT_STARTING_VEHICLES_NUMBER])
    try:
        for time in range(stop_s):
            if events:
                for event in events:
                    if event['event_id'] not in applied and time>=event['effective_s']:
                        applied.append(event['event_id'])
                        if 'road_edge' in event:
                            if time!=1800 or not (out/'prefix_verified_at1800.json').is_file():raise ValueError('road event before verified prefix')
                            from pending_reschedule import apply as reschedule_pending
                            holds=reschedule_pending(conn,out,event,tc.REMOVE_VAPORIZED)
                            edge=event['road_edge']; closed.append(edge)
                            grandfathered.update(conn.edge.getLastStepVehicleIDs(edge))
                            previous_closed.update(conn.edge.getLastStepVehicleIDs(edge))
                            # SUMO1.9.2 supports permission mutation on lanes,
                            # not the newer edge-domain wrapper shipped beside it.
                            permissions=[]
                            for lane_index in range(conn.edge.getLaneNumber(edge)):
                                lane=edge+'_'+str(lane_index)
                                conn.lane.setDisallowed(lane,['passenger','truck'])
                                actual=sorted(conn.lane.getDisallowed(lane))
                                if not {'passenger','truck'}.issubset(actual):raise ValueError('native closure permission readback')
                                permissions.append({'op':'lane.setDisallowed','lane':lane,'disallowed':actual,'time_s':conn.simulation.getTime(),'success':True})
                            if conn.simulation.getTime()!=1800:raise ValueError('simulation stepped before completed closure')
                            (out/'closure_actions.json').write_text(json.dumps({'schema':'campus-response.native-closure/v2','event':event,'after_replacement_sha256':hashlib.sha256((out/'event_actions.json').read_bytes()).hexdigest(),'commands':permissions,'completed_time_s':conn.simulation.getTime()},indent=2)+'\n')
                            # Native rerouting before insertion for all remaining
                            # pending demand; closed-OD holds stay in native state.
                            active_ids=set(conn.vehicle.getIDList())
                            reroute_ids=active_ids | (pending_at_checkpoint-{h['vehicle_id'] for h in holds})
                            for vid in sorted(reroute_ids):
                                reroute(vid,'active_at_closure' if vid in active_ids else 'pending_at_closure')
            conn.simulationStep()
            sim=conn.simulation.getSubscriptionResults();edges=conn.edge.getAllSubscriptionResults()
            if record_vehicle_states:
                for vid in sim[tc.VAR_DEPARTED_VEHICLES_IDS]:
                    conn.vehicle.subscribe(vid,[tc.VAR_SPEED,tc.VAR_LANEPOSITION,tc.VAR_LANE_ID])
            for vid in sim[tc.VAR_DEPARTED_VEHICLES_IDS]:
                if closed:
                    reroute(vid,'newly_departed')
            current_closed=set(v for edge in closed for v in edges[edge][tc.LAST_STEP_VEHICLE_ID_LIST])
            new_entries=current_closed-previous_closed-grandfathered
            entered_closed+=len(new_entries)
            grandfathered.intersection_update(current_closed)
            previous_closed=current_closed
            queue=sum(values[tc.LAST_STEP_VEHICLE_HALTING_NUMBER] for edge,values in edges.items() if not edge.startswith(':'))
            row={'time_s':time+1,'active':conn.vehicle.getIDCount(),'departed':len(sim[tc.VAR_DEPARTED_VEHICLES_IDS]),'arrived':sim[tc.VAR_ARRIVED_VEHICLES_NUMBER],'queue':queue,'collisions':sim[tc.VAR_COLLIDING_VEHICLES_NUMBER],'teleports':sim[tc.VAR_TELEPORT_STARTING_VEHICLES_NUMBER],'events':'|'.join(applied),'forbidden_entries':len(new_entries)}
            # Vehicles already inside a newly closed edge are grandfathered.
            row['closed_edge_occupancy']=len(current_closed)
            if record_vehicle_states:
                live_ids=conn.vehicle.getIDList();subscriptions=conn.vehicle.getAllSubscriptionResults()
                states=[{'id':vid,'speed':format(subscriptions[vid][tc.VAR_SPEED],'.17f'),'pos':format(subscriptions[vid][tc.VAR_LANEPOSITION],'.17f'),'lane':subscriptions[vid][tc.VAR_LANE_ID]} for vid in sorted(live_ids)]
                row['vehicle_state_sha256']=hashlib.sha256(json.dumps(states,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                if len(states)!=row['active']:raise RuntimeError('native subscription identity count')
            if prefix_trace is not None and row['time_s']<=1800:
                if {k:str(v) for k,v in row.items()}!=prefix_trace[row['time_s']-1]:raise RuntimeError('reconstructed native prefix mismatch at '+str(row['time_s']))
                prefix_checked+=1
            rows.append(row)
            if row['time_s']==1800:
                conn.simulation.saveState(str(out/'state1800.xml'))
                controllers={tls:{'program':conn.trafficlight.getProgram(tls),'phase':conn.trafficlight.getPhase(tls),'next_switch_s':conn.trafficlight.getNextSwitch(tls),'state':conn.trafficlight.getRedYellowGreenState(tls)} for tls in conn.trafficlight.getIDList()}
                (out/'tls1800.json').write_text(json.dumps({'time_s':1800,'controllers':controllers},indent=2)+'\n')
                if reconstruct:verify_boundary(out,reconstruct,prefix_checked)
                raw=ET.parse(out/'state1800.xml').getroot()
                pending_at_checkpoint={v.get('id') for v in raw.findall('vehicle') if v.get('state').split()[1]=='9223372036854775807'}
        conn.simulation.saveState(str(out/'final_state.xml'))
        final_active=sorted(conn.vehicle.getIDList())
        conn.close()
    finally:
        try: conn.close()
        except Exception: pass
    native_states={}
    with gzip.open(out/'vehicle_states.xml.gz','rb') as source:
        for _,node in ET.iterparse(source,events=('end',)):
            if node.tag=='timestep':
                state=sorted((vehicle.attrib for vehicle in node),key=lambda v:v['id'])
                raw_time=float(node.get('time'))
                if not math.isfinite(raw_time) or not raw_time.is_integer():raise ValueError('nonintegral native FCD timestep')
                stamp=int(raw_time)+1
                if stamp in native_states or len({v['id'] for v in state})!=len(state):raise ValueError('duplicate native FCD timestep or identity')
                native_states[stamp]=hashlib.sha256(json.dumps(state,sort_keys=True,separators=(',',':')).encode()).hexdigest()
                node.clear()
    for row in rows:
        if record_vehicle_states and row['vehicle_state_sha256']!=native_states[row['time_s']]:raise RuntimeError('native TraCI/FCD per-vehicle evidence mismatch at '+str(row['time_s']))
        row['vehicle_state_sha256']=native_states[row['time_s']]
    with (out/'trace.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    trips=ET.parse(out/'tripinfo.xml').getroot().findall('tripinfo')
    completed=[t for t in trips if float(t.get('arrival','-1'))>=0]
    intervals=ET.parse(out/'detectors.xml').getroot().findall('interval')
    measured={(n.get('id'),float(n.get('begin')),float(n.get('end'))):float(n.get('nVehContrib')) for n in intervals}
    residual=[]
    if not reconstruct:
        for observation in ET.parse(inputs/'screenline_observations.xml').getroot():
            key=(observation.get('detector_id'),float(observation.get('begin')),float(observation.get('end')))
            obs=float(observation.get('vehicles_mean')); sim=measured.get(key,0)
            geh=(2*(obs-sim)**2/max(obs+sim,1e-9))**0.5
            residual.append({'detector':key[0],'begin':key[1],'observed':obs,'simulated':sim,'geh':geh})
    prefix_completed=0
    prefix_ids=[]
    if reconstruct:
        prefix_ids=[t.get('id') for t in completed if float(t.get('arrival'))<1800]
        prefix_completed=len(prefix_ids)
    suffix_completed=[t for t in completed if not reconstruct or float(t.get('arrival'))>=1800]
    final_root=ET.parse(out/'final_state.xml').getroot()
    final_pending=sorted(v.get('id') for v in final_root.findall('vehicle') if v.get('state').split()[1]=='9223372036854775807')
    accounting={'original_ids':sorted(v.get('id') for v in ET.parse(out/'routes.xml').getroot().findall('vehicle')),'prefix_completed':sorted(prefix_ids),'resumed_completed':sorted(t.get('id') for t in suffix_completed),'final_active':final_active,'final_pending':final_pending,'held_ids':sorted(h['vehicle_id'] for h in holds),'native_final_time_s':float(final_root.get('time'))}
    cohorts=[accounting[k] for k in ('prefix_completed','resumed_completed','final_active','final_pending')]
    flat=[rid for cohort in cohorts for rid in cohort]
    if len(flat)!=len(set(flat)) or sorted(flat)!=accounting['original_ids']: raise RuntimeError('native demand accounting lost or duplicated vehicles')
    if not set(accounting['held_ids']).issubset(final_pending): raise RuntimeError('held vehicle missing from native final pending state')
    (out/'demand_accounting.json').write_text(json.dumps(accounting,indent=2)+'\n')
    state_files=['final_state.xml','demand_accounting.json','demand_manifest.json','vehicle_states.xml.gz']
    if reconstruct:state_files.append('prefix_verified_at1800.json')
    if events:state_files.extend(['event_actions.json','event_before.xml','event_after.xml','closure_actions.json','reroute_attempts.jsonl'])
    receipt={'schema':'campus-response.native-state-receipt/v2','parent_commitment_sha256':hashlib.sha256((reconstruct/'reconstruction_commitment.json').read_bytes()).hexdigest() if reconstruct else None,'files':{name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in state_files}}
    (out/'state_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    data={'vehicles':count,'completed':len(completed),'prefix_completed':prefix_completed,'mean_time_loss_s':sum(float(t.get('timeLoss')) for t in suffix_completed)/max(1,len(suffix_completed)),'collision_count':sum(r['collisions'] for r in rows),'teleport_count':sum(r['teleports'] for r in rows),'max_queue':max(r['queue'] for r in rows),'detector_geh_pass_fraction':sum(r['geh']<5 for r in residual)/max(1,len(residual)),'detector_residuals':residual,'forbidden_entries':entered_closed,'closure_final_occupancy':rows[-1]['closed_edge_occupancy'],'applied_events':applied,'native_reconstruction':bool(reconstruct),'native_snapshot_resume':False}
    (out/'metrics.json').write_text(json.dumps(data,indent=2)+'\n')
    bind(out,public,design)
    if reconstruct:
        with (out/'suffix.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows[1800:])
    return rows,data
