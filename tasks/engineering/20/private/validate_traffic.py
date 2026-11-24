"""Independent native identity, state-adapter and pending-demand evidence checks."""
import csv
import gzip
import hashlib
import json
import math
import xml.etree.ElementTree as ET

PENDING='9223372036854775807'
def tree(node):
    return (node.tag,tuple(sorted(node.attrib.items())),node.text,node.tail,tuple(tree(c) for c in node))
def csv_rows(path):
    with path.open() as f:return list(csv.DictReader(f))
def native_fcd(path):
    states={}
    with gzip.open(path,'rb') as source:
        for _,node in ET.iterparse(source,events=('end',)):
            if node.tag=='timestep':
                values=sorted((dict(v.attrib) for v in node),key=lambda x:x['id'])
                if len({v['id'] for v in values})!=len(values):raise ValueError('duplicate native FCD identity')
                raw_time=float(node.get('time'))
                if not math.isfinite(raw_time) or not raw_time.is_integer():raise ValueError('nonintegral native FCD timestep')
                time=int(raw_time)+1
                if time in states:raise ValueError('duplicate native FCD timestep')
                states[time]=(hashlib.sha256(json.dumps(values,sort_keys=True,separators=(',',':')).encode()).hexdigest(),len(values))
                node.clear()
    return states
def inspect(directory,baseline,events,original_ids,stop_s=5400,source_path=None):
    checks={};resumed=directory!=baseline
    required=['final_state.xml','demand_accounting.json','demand_manifest.json','vehicle_states.xml.gz']
    if resumed:required.append('resume_state.xml')
    if events:required.extend(['event_state.xml','event_actions.json'])
    expected_receipt={'schema':'campus-response.native-state-receipt/v1','raw_checkpoint_sha256':hashlib.sha256((baseline/'state1800.xml').read_bytes()).hexdigest() if resumed else None,'files':{name:hashlib.sha256((directory/name).read_bytes()).hexdigest() for name in required}}
    checks['state_artifact_hash_binding']=json.loads((directory/'state_receipt.json').read_text())==expected_receipt
    states=native_fcd(directory/'vehicle_states.xml.gz');trace=csv_rows(directory/'trace.csv')
    expected_times=list(range(1801 if resumed else 1,stop_s+1))
    checks['per_vehicle_native_state_digest']=sorted(states)==expected_times and [int(r['time_s']) for r in trace]==expected_times and all(states[int(r['time_s'])]==(r['vehicle_state_sha256'],int(r['active'])) for r in trace)
    if source_path is not None:
        routed_nodes=ET.parse(directory/'routes.xml').getroot().findall('vehicle')
        if len({v.get('id') for v in routed_nodes})!=len(routed_nodes):raise ValueError('duplicate native routed identity')
        routed={v.get('id'):v for v in routed_nodes}
        repaired={rid:v.find('route').get('edges').split() for rid,v in routed.items()}
        expected_manifest=[]
        for i,vehicle in enumerate(ET.parse(source_path).getroot().findall('vehicle')):
            route=vehicle.find('route').get('edges').split();rid='v%06d'%i
            expected_manifest.append({'source_index':i,'source_id':vehicle.get('id'),'native_id':rid,'source_type':vehicle.get('type','passenger'),'requested_depart_text':vehicle.get('depart','0'),'requested_depart_s':float(vehicle.get('depart','0')),'source_route':route,'origin':route[0],'destination':route[-1],'native_route':repaired[rid]})
        checks['source_demand_mapping']=json.loads((directory/'demand_manifest.json').read_text())=={'schema':'campus-response.source-demand/v1','vehicles':expected_manifest} and len(repaired)==len(original_ids) and all((r['native_route'][0],r['native_route'][-1])==(r['origin'],r['destination']) for r in expected_manifest)
        checks['native_departure_type_matches_source']=all(float(routed[r['native_id']].get('depart'))==r['requested_depart_s'] and routed[r['native_id']].get('type','passenger')==r['source_type'] for r in expected_manifest)
    final=ET.parse(directory/'final_state.xml').getroot()
    final_nodes=final.findall('vehicle');final_ids=[v.get('id') for v in final_nodes]
    checks['final_native_clock_and_unique_ids']=float(final.get('time'))==stop_s and len(final_ids)==len(set(final_ids))
    prefix=[]
    if resumed:
        prefix=[n.get('id') for n in ET.parse(baseline/'tripinfo.xml').getroot().findall('tripinfo') if 0<=float(n.get('arrival','-1'))<1800]
    completed=[n.get('id') for n in ET.parse(directory/'tripinfo.xml').getroot().findall('tripinfo') if float(n.get('arrival','-1'))>=0]
    active=[v.get('id') for v in final_nodes if v.get('state').split()[1]!=PENDING]
    pending=[v.get('id') for v in final_nodes if v.get('state').split()[1]==PENDING]
    flat=prefix+completed+active+pending
    checks['all_demand_disjoint_native_accounting']=len(flat)==len(set(flat)) and sorted(flat)==sorted(original_ids)
    claimed=json.loads((directory/'demand_accounting.json').read_text())
    for key,values in [('original_ids',original_ids),('prefix_completed',prefix),('resumed_completed',completed),('final_active',active),('final_pending',pending)]:
        checks['accounting_'+key]=claimed.get(key)==sorted(values)
    checks['accounting_native_clock']=claimed.get('native_final_time_s')==stop_s
    expected_holds=[]
    if events:
        raw=ET.parse(baseline/'state1800.xml').getroot()
        expected=ET.parse(directory/'resume_state.xml').getroot()
        routes={n.get('id'):n.get('edges').split() for n in raw.findall('route')}
        originals={n.get('id'):n for n in raw.findall('vehicle')}
        for event in events:
            if 'road_edge' not in event:continue
            checks['road_event_at_checkpoint']=event['effective_s']==1800
            for vehicle in expected.findall('vehicle'):
                before=originals[vehicle.get('id')];route=routes[before.get('route')]
                if before.get('state').split()[1]==PENDING and event['road_edge'] in (route[0],route[-1]):
                    expected_holds.append({'vehicle_id':before.get('id'),'event_id':event['event_id'],'effective_s':event['effective_s'],'original_requested_depart_s':float(before.get('depart')),'commanded_depart_s':5401,'original_route':route,'original_origin':route[0],'original_destination':route[-1]})
                    vehicle.set('depart','5401.00')
        actual=ET.parse(directory/'event_state.xml').getroot()
        checks['event_state_only_eligible_native_pending_departures']=tree(expected)==tree(actual)
        actions=json.loads((directory/'event_actions.json').read_text())
        checks['exact_event_hold_ledger']=actions=={'schema':'campus-response.pending-holds/v1','holds':expected_holds}
        held={h['vehicle_id'] for h in expected_holds}
        checks['held_native_pending_not_completed']=held.issubset(pending) and held.isdisjoint(prefix+completed+active) and all(float(v.get('depart'))==5401 for v in final_nodes if v.get('id') in held)
        final_routes={n.get('id'):n.get('edges').split() for n in final.findall('route')}
        checks['held_original_type_and_route']=all(v.get('type')==originals[v.get('id')].get('type') and final_routes[v.get('route')]==routes[originals[v.get('id')].get('route')] for v in final_nodes if v.get('id') in held)
    checks['accounting_held_ids']=claimed.get('held_ids')==sorted(h['vehicle_id'] for h in expected_holds)
    return checks
