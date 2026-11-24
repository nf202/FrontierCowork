"""R2 explicitly administrative replacement of eligible undeparted obligations."""
import hashlib
import json
import xml.etree.ElementTree as ET
PENDING='9223372036854775807'
DEFAULT_SETTINGS={'departLane':'first','departPos':'base','departSpeed':'0','arrivalLane':'current','arrivalPos':'max','arrivalSpeed':'current','fromTaz':'','toTaz':'','line':'','personCapacity':0,'personNumber':0}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def unique(nodes,key='id'):
    ids=[n.get(key) for n in nodes]
    if len(ids)!=len(set(ids)):raise ValueError('duplicate native identity')
    return dict(zip(ids,nodes))
def settings_preserved(node,settings):
    # Native snapshot omits default-valued departure/arrival attributes. Compare
    # logical values, while retaining original raw attributes in the ledger.
    return all(str(node.get(key,default))==str(settings[key]) for key,default in DEFAULT_SETTINGS.items())
def plan(snapshot,manifest,routes,event):
    if float(snapshot.get('time'))!=1800 or event.get('effective_s')!=1800:raise ValueError('pending replacement clock')
    vehicles=unique(snapshot.findall('vehicle'))
    native_routes=unique(snapshot.findall('route'))
    originals=unique(routes.findall('vehicle'))
    source={row['native_id']:row for row in manifest['vehicles']}
    if len(source)!=len(manifest['vehicles']) or set(source)!=set(originals):raise ValueError('source mapping duplicate/missing')
    result=[]
    for rid in sorted(vehicles):
        vehicle=vehicles[rid];row=source[rid]
        if vehicle.get('state').split()[1]!=PENDING or event['road_edge'] not in (row['origin'],row['destination']):continue
        route=native_routes[vehicle.get('route')].get('edges').split()
        if route!=row['native_route'] or (route[0],route[-1])!=(row['origin'],row['destination']):raise ValueError('pending source route changed')
        if vehicle.get('type')!=row['source_type'] or float(vehicle.get('depart'))!=row['requested_depart_s']:raise ValueError('pending original type/request changed')
        original=originals[rid]
        allowed={'id','type','depart'}|set(DEFAULT_SETTINGS)
        if set(original.attrib)-allowed:raise ValueError('unsupported original departure/arrival attribute')
        settings={name:original.get(name,default) for name,default in DEFAULT_SETTINGS.items()}
        for name in ('personCapacity','personNumber'):settings[name]=int(settings[name])
        result.append({'vehicle_id':rid,'source_index':row['source_index'],'source_id':row['source_id'],'event_id':event['event_id'],'effective_s':1800,
            'original_requested_depart_s':row['requested_depart_s'],'commanded_depart_s':5401,'original_type':row['source_type'],
            'original_route':route,'original_origin':row['origin'],'original_destination':row['destination'],
            'original_native_attributes':dict(vehicle.attrib),'original_route_vehicle_attributes':dict(original.attrib),
            'chosen_speed_factor':vehicle.get('speedFactor'),'departure_arrival_settings':settings,
            'replacement_route_id':'administrative_hold_'+rid})
    return result
def apply(conn,out,event,remove_reason):
    if conn.simulation.getTime()!=1800:raise ValueError('administrative commands outside event boundary')
    conn.simulation.saveState(str(out/'event_before.xml'))
    before=ET.parse(out/'event_before.xml').getroot()
    manifest=json.loads((out/'demand_manifest.json').read_text())
    holds=plan(before,manifest,ET.parse(out/'routes.xml').getroot(),event)
    commands=[]
    for row in holds:
        rid=row['vehicle_id'];route_id=row['replacement_route_id']
        conn.route.add(route_id,row['original_route'])
        commands.append({'op':'route.add','id':route_id,'edges':row['original_route'],'time_s':conn.simulation.getTime(),'success':True})
        conn.vehicle.remove(rid,reason=remove_reason)
        commands.append({'op':'vehicle.remove_pending','id':rid,'time_s':conn.simulation.getTime(),'success':True})
        conn.vehicle.add(rid,route_id,typeID=row['original_type'],depart='5401',**row['departure_arrival_settings'])
        commands.append({'op':'vehicle.add_same_id','id':rid,'route_id':route_id,'depart_s':5401,'time_s':conn.simulation.getTime(),'success':True})
        conn.vehicle.setSpeedFactor(rid,float(row['chosen_speed_factor']))
        commands.append({'op':'vehicle.setSpeedFactor','id':rid,'value':row['chosen_speed_factor'],'time_s':conn.simulation.getTime(),'success':True})
        if conn.simulation.getTime()!=1800:raise ValueError('simulation stepped during administrative replacement')
    conn.simulation.saveState(str(out/'event_after.xml'))
    after=ET.parse(out/'event_after.xml').getroot()
    old=unique(before.findall('vehicle'));new=unique(after.findall('vehicle'));new_routes=unique(after.findall('route'))
    if float(after.get('time'))!=1800 or set(new)!=set(old):raise ValueError('replacement dropped or added obligations')
    held={row['vehicle_id'] for row in holds}
    for rid,node in new.items():
        if rid not in held and ET.tostring(node)!=ET.tostring(old[rid]):raise ValueError('unrelated native vehicle changed')
    for row in holds:
        node=new[row['vehicle_id']]
        if node.get('state').split()[1]!=PENDING or float(node.get('depart'))!=5401 or node.get('type')!=row['original_type'] or float(node.get('speedFactor'))!=float(row['chosen_speed_factor']) or new_routes[node.get('route')].get('edges').split()!=row['original_route'] or not settings_preserved(node,row['departure_arrival_settings']):raise ValueError('native replacement properties mismatch')
    before_delay=dict(before.find('delay').attrib);after_delay=dict(after.find('delay').attrib)
    if int(after_delay['begin'])-int(before_delay['begin'])!=len(holds) or int(after_delay['end'])-int(before_delay['end'])!=len(holds):raise ValueError('native administrative loaded/ended counter delta')
    ledger={'schema':'campus-response.pending-reschedule/v2','mechanism':'native_pending_object_replacement_same_source_obligation','event':event,'time_before_s':1800,'time_after_s':float(after.get('time')),
        'holds':holds,'commands':commands,'before_sha256':sha(out/'event_before.xml'),'after_sha256':sha(out/'event_after.xml'),
        'native_delay_before':before_delay,'native_delay_after':after_delay,
        'rng_before_sha256':hashlib.sha256(ET.tostring(before.find('rngState'))).hexdigest(),'rng_after_sha256':hashlib.sha256(ET.tostring(after.find('rngState'))).hexdigest(),
        'counter_semantics':'Each replaced undeparted native object increments loaded and ended/discarded; these are not physical arrivals. Discarded increment is source-defined, not a separate queried native counter.',
        'rng_semantics':'Object recreation consumes native constructor random draws; speed factor is restored, RNG draws are not undone.',
        'waiting_semantics':'Native pending object history is replaced; original request and unmet waiting obligation remain immutable in this ledger.'}
    (out/'event_actions.json').write_text(json.dumps(ledger,indent=2)+'\n')
    return holds
