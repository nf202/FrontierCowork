"""Independent complete-source/persistence/causal-rescheduling checks for r2."""
import csv
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from validate_traffic import native_fcd, tree
PENDING='9223372036854775807'
SETTINGS={'departLane':'first','departPos':'base','departSpeed':'0','arrivalLane':'current','arrivalPos':'max','arrivalSpeed':'current','fromTaz':'','toTaz':'','line':'','personCapacity':0,'personNumber':0}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(path):
    with path.open() as f:return list(csv.DictReader(f))
def unique(nodes):
    ids=[n.get('id') for n in nodes]
    if len(ids)!=len(set(ids)):raise ValueError('duplicate native identity')
    return dict(zip(ids,nodes))
def inspect(directory,baseline,events,original_ids,stop_s=5400,source_path=None):
    checks={};reconstructed=directory!=baseline
    trace=rows(directory/'trace.csv');fcd=native_fcd(directory/'vehicle_states.xml.gz')
    expected_times=list(range(1,stop_s+1));clocks=[float(r['time_s']) for r in trace]
    checks['full_native_clock_and_per_vehicle_evidence']=clocks==expected_times and all(math.isfinite(t) and t.is_integer() for t in clocks) and sorted(fcd)==expected_times and all(fcd[int(r['time_s'])]==(r['vehicle_state_sha256'],int(r['active'])) for r in trace)
    commands=json.loads((directory/'native_command.json').read_text())
    checks['no_native_snapshot_load']='--load-state' not in commands and '--begin' not in commands
    required=['final_state.xml','demand_accounting.json','demand_manifest.json','vehicle_states.xml.gz']
    if reconstructed:required.append('prefix_verified_at1800.json')
    if events:required.extend(['event_actions.json','event_before.xml','event_after.xml','closure_actions.json','reroute_attempts.jsonl'])
    expected_receipt={'schema':'campus-response.native-state-receipt/v2','parent_commitment_sha256':sha(baseline/'reconstruction_commitment.json') if reconstructed else None,'files':{name:sha(directory/name) for name in required}}
    checks['state_artifact_hash_binding']=json.loads((directory/'state_receipt.json').read_text())==expected_receipt
    route_vehicles=unique(ET.parse(directory/'routes.xml').getroot().findall('vehicle'))
    expected_manifest=[]
    for i,vehicle in enumerate(ET.parse(source_path).getroot().findall('vehicle')):
        rid='v%06d'%i;original_route=vehicle.find('route').get('edges').split();native=route_vehicles[rid];route=native.find('route').get('edges').split()
        expected_manifest.append({'source_index':i,'source_id':vehicle.get('id'),'native_id':rid,'source_type':vehicle.get('type','passenger'),'requested_depart_text':vehicle.get('depart','0'),'requested_depart_s':float(vehicle.get('depart','0')),'source_route':original_route,'origin':original_route[0],'destination':original_route[-1],'native_route':route})
    checks['source_demand_mapping']=json.loads((directory/'demand_manifest.json').read_text())=={'schema':'campus-response.source-demand/v1','vehicles':expected_manifest} and set(route_vehicles)==set(original_ids) and all((r['native_route'][0],r['native_route'][-1])==(r['origin'],r['destination']) and float(route_vehicles[r['native_id']].get('depart'))==r['requested_depart_s'] and route_vehicles[r['native_id']].get('type','passenger')==r['source_type'] for r in expected_manifest)
    source={row['native_id']:row for row in expected_manifest}
    trips=unique(ET.parse(directory/'tripinfo.xml').getroot().findall('tripinfo'))
    completed=[rid for rid,t in trips.items() if float(t.get('arrival','-1'))>=0]
    prefix=[rid for rid in completed if float(trips[rid].get('arrival'))<1800] if reconstructed else []
    suffix=[rid for rid in completed if not reconstructed or float(trips[rid].get('arrival'))>=1800]
    final=ET.parse(directory/'final_state.xml').getroot();final_vehicles=unique(final.findall('vehicle'))
    active=[rid for rid,v in final_vehicles.items() if v.get('state').split()[1]!=PENDING]
    pending=[rid for rid,v in final_vehicles.items() if v.get('state').split()[1]==PENDING]
    flat=prefix+suffix+active+pending
    checks['all2027_disjoint_native_accounting']=len(flat)==len(set(flat)) and sorted(flat)==sorted(original_ids) and float(final.get('time'))==stop_s
    claimed=json.loads((directory/'demand_accounting.json').read_text())
    for key,value in [('original_ids',original_ids),('prefix_completed',prefix),('resumed_completed',suffix),('final_active',active),('final_pending',pending)]:checks['accounting_'+key]=claimed.get(key)==sorted(value)
    checks['accounting_clock']=claimed.get('native_final_time_s')==stop_s
    if reconstructed:
        base_trace=rows(baseline/'trace.csv')
        receipt=json.loads((directory/'prefix_verified_at1800.json').read_text())
        expected={'schema':'campus-response.prefix-verified/v2','clock_s':1800,'parent_commitment_sha256':sha(baseline/'reconstruction_commitment.json'),'parent_trace_sha256':sha(baseline/'trace.csv'),'checks':{'clock1800_native_state_semantics':True,'native_tls':True,'prefix_rows_checked_before_event':1800}}
        checks['exact_committed_native_prefix']=trace[:1800]==base_trace[:1800] and receipt==expected
        checks['diagnostic_boundary_state_equal']=tree(ET.parse(directory/'state1800.xml').getroot())==tree(ET.parse(baseline/'state1800.xml').getroot()) and json.loads((directory/'tls1800.json').read_text())==json.loads((baseline/'tls1800.json').read_text())
        checks['traffic_suffix_publication']=rows(directory/'suffix.csv')==trace[1800:]
    holds=[]
    if events:
        road_events=[e for e in events if 'road_edge' in e]
        if len(road_events)!=1:raise ValueError('one road-event fixture required')
        event=road_events[0]
        before=ET.parse(directory/'event_before.xml').getroot();after=ET.parse(directory/'event_after.xml').getroot()
        before_v=unique(before.findall('vehicle'));after_v=unique(after.findall('vehicle'));before_r=unique(before.findall('route'));after_r=unique(after.findall('route'))
        checks['event_after_verified_native_boundary']=event['effective_s']==1800 and float(before.get('time'))==1800 and float(after.get('time'))==1800 and tree(before)==tree(ET.parse(directory/'state1800.xml').getroot())
        for rid in sorted(before_v):
            v=before_v[rid];row=source[rid]
            if v.get('state').split()[1]!=PENDING or event['road_edge'] not in (row['origin'],row['destination']):continue
            route=before_r[v.get('route')].get('edges').split()
            settings={name:route_vehicles[rid].get(name,default) for name,default in SETTINGS.items()}
            for name in ('personCapacity','personNumber'):settings[name]=int(settings[name])
            holds.append({'vehicle_id':rid,'source_index':row['source_index'],'source_id':row['source_id'],'event_id':event['event_id'],'effective_s':1800,'original_requested_depart_s':row['requested_depart_s'],'commanded_depart_s':5401,'original_type':row['source_type'],'original_route':route,'original_origin':row['origin'],'original_destination':row['destination'],'original_native_attributes':dict(v.attrib),'original_route_vehicle_attributes':dict(route_vehicles[rid].attrib),'chosen_speed_factor':v.get('speedFactor'),'departure_arrival_settings':settings,'replacement_route_id':'administrative_hold_'+rid})
        ledger=json.loads((directory/'event_actions.json').read_text())
        checks['declared_native_object_lifecycle']=ledger.get('schema')=='campus-response.pending-reschedule/v2' and ledger.get('mechanism')=='native_pending_object_replacement_same_source_obligation' and bool(ledger.get('waiting_semantics'))
        checks['exact_eligible_native_source_hold_ledger']=ledger.get('holds')==holds and all(h['original_route']==source[h['vehicle_id']]['native_route'] and float(h['original_native_attributes']['depart'])==h['original_requested_depart_s'] for h in holds)
        commands=[]
        for row in holds:
            rid=row['vehicle_id'];route_id=row['replacement_route_id']
            commands.extend([{'op':'route.add','id':route_id,'edges':row['original_route'],'time_s':1800,'success':True},{'op':'vehicle.remove_pending','id':rid,'time_s':1800,'success':True},{'op':'vehicle.add_same_id','id':rid,'route_id':route_id,'depart_s':5401,'time_s':1800,'success':True},{'op':'vehicle.setSpeedFactor','id':rid,'value':row['chosen_speed_factor'],'time_s':1800,'success':True}])
        checks['same_boundary_sorted_complete_native_commands']=ledger.get('commands')==commands and ledger.get('time_before_s')==1800 and ledger.get('time_after_s')==1800 and ledger.get('event')==event
        closure=json.loads((directory/'closure_actions.json').read_text())
        net=ET.parse(source_path.with_name('riverbend.net.xml')).getroot()
        lanes=[lane.get('id') for edge in net.findall('edge') if edge.get('id')==event['road_edge'] for lane in edge.findall('lane')]
        actions=closure.get('commands',[])
        checks['closure_after_complete_replacement_same_boundary']=closure.get('schema')=='campus-response.native-closure/v2' and closure.get('event')==event and closure.get('after_replacement_sha256')==sha(directory/'event_actions.json') and closure.get('completed_time_s')==1800 and [a.get('lane') for a in actions]==lanes and all(a.get('op')=='lane.setDisallowed' and a.get('time_s')==1800 and a.get('success') is True and set(a.get('disallowed',[]))=={'passenger','truck'} for a in actions)
        checks['native_snapshot_binding']=ledger.get('before_sha256')==sha(directory/'event_before.xml') and ledger.get('after_sha256')==sha(directory/'event_after.xml')
        held={h['vehicle_id'] for h in holds}
        reroutes=[json.loads(line) for line in (directory/'reroute_attempts.jsonl').read_text().splitlines()]
        boundary=[r for r in reroutes if r['cohort']!='newly_departed']
        expected_boundary=[{'vehicle_id':rid,'cohort':'pending_at_closure' if before_v[rid].get('state').split()[1]==PENDING else 'active_at_closure'} for rid in sorted(set(before_v)-held)]
        checks['explicit_native_reroute_outcomes']=[{'vehicle_id':r['vehicle_id'],'cohort':r['cohort']} for r in boundary]==expected_boundary and all(r['time_s']==1800 for r in boundary) and all(r['vehicle_id'] in source and r['vehicle_id'] not in held and r['cohort'] in ('pending_at_closure','active_at_closure','newly_departed') and isinstance(r['time_s'],(int,float)) and math.isfinite(r['time_s']) and 1800<=r['time_s']<=stop_s and isinstance(r['pre_route'],list) and bool(r['pre_route']) and isinstance(r['post_route'],list) and bool(r['post_route']) and ((r['success'] is True and r['exception'] is None) or (r['success'] is False and isinstance(r['exception'],str) and bool(r['exception']))) for r in reroutes)
        newly=[r for r in reroutes if r['cohort']=='newly_departed']
        expected_departures=sorted((rid,float(t.get('depart'))+1) for rid,t in trips.items() if float(t.get('depart','-1'))>=1800)
        checks['complete_native_new_departure_reroutes']=sorted((r['vehicle_id'],r['time_s']) for r in newly)==expected_departures and all(float(r['time_s']).is_integer() for r in reroutes)
        checks['same_source_identity_set_before_after']=set(before_v)==set(after_v)
        checks['unrelated_native_objects_unchanged']=all(tree(after_v[rid])==tree(node) for rid,node in before_v.items() if rid not in held)
        final_routes=unique(final.findall('route'))
        checks['held_native_pending_with_original_properties']=held.issubset(pending) and held.isdisjoint(completed+active) and all(after_v[h['vehicle_id']].get('state').split()[1]==PENDING and float(after_v[h['vehicle_id']].get('depart'))==5401 and float(final_vehicles[h['vehicle_id']].get('depart'))==5401 and all(v.get('type')==h['original_type'] and float(v.get('speedFactor'))==float(h['chosen_speed_factor']) for v in (after_v[h['vehicle_id']],final_vehicles[h['vehicle_id']])) and after_r[after_v[h['vehicle_id']].get('route')].get('edges').split()==h['original_route'] and final_routes[final_vehicles[h['vehicle_id']].get('route')].get('edges').split()==h['original_route'] for h in holds)
        checks['held_departure_arrival_settings_preserved']=all(str(node.get(key,default))==str(h['departure_arrival_settings'][key]) for h in holds for node in (after_v[h['vehicle_id']],final_vehicles[h['vehicle_id']]) for key,default in SETTINGS.items())
        bd=dict(before.find('delay').attrib);ad=dict(after.find('delay').attrib)
        checks['native_object_counter_effects_disclosed']=ledger.get('native_delay_before')==bd and ledger.get('native_delay_after')==ad and int(ad['begin'])-int(bd['begin'])==len(holds) and int(ad['end'])-int(bd['end'])==len(holds) and bool(ledger.get('counter_semantics'))
        checks['native_rng_effects_disclosed']=ledger.get('rng_before_sha256')==hashlib.sha256(ET.tostring(before.find('rngState'))).hexdigest() and ledger.get('rng_after_sha256')==hashlib.sha256(ET.tostring(after.find('rngState'))).hexdigest() and bool(ledger.get('rng_semantics'))
    checks['accounting_held_ids']=claimed.get('held_ids')==sorted(h['vehicle_id'] for h in holds)
    return checks
