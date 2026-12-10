#!/usr/bin/env python3
"""Evaluator-owned contract, snapshots and fresh native SUMO execution."""
import csv, hashlib, json, math, os, shutil, subprocess, tempfile
from pathlib import Path
import xml.etree.ElementTree as ET

REQUIRED=('alignment.FCStd','alignment.step','profile.csv','nodes.nod.xml','edges.edg.xml','connections.con.xml','demand.rou.xml','detectors.add.xml','signals.add.xml')

def need(ok,message):
    if not ok: raise ValueError(message)

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def open_dir(path):
    path=Path(path).absolute(); fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY)
    try:
        for part in path.parts[1:]:
            new=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd); os.close(fd); fd=new
        return fd
    except Exception:
        os.close(fd); raise

def read_flat(root,names):
    import stat
    fd=open_dir(root); result={}
    try:
        for name in names:
            f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
            with os.fdopen(f,'rb') as stream:
                st=os.fstat(stream.fileno()); need(stat.S_ISREG(st.st_mode) and st.st_size<20_000_000,'candidate file type/size limit')
                result[name]=stream.read(20_000_001); need(len(result[name])<20_000_000,'candidate changed during read')
        return result
    finally: os.close(fd)

def hashes(root): return {n:hashlib.sha256(b).hexdigest() for n,b in read_flat(root,REQUIRED).items()}
def rows(path):
    with Path(path).open() as f: return list(csv.DictReader(f))
def num(x):
    v=float(x); need(math.isfinite(v),'nonfinite numeric value'); return v

def snapshot(source,target):
    need(source.is_dir() and not source.is_symlink(),'candidate must be a real directory')
    # Only contract-named flat files enter the native sandbox. Extra paths are ignored.
    target.mkdir(mode=0o700)
    for name,data in read_flat(source,REQUIRED).items(): (target/name).write_bytes(data)
    return hashes(target)

XML_ATTRS={
 'nodes':set(),'node':{'id','x','y','z','type','tl'},
 'edges':set(),'edge':{'id','from','to','numLanes','speed','priority','allow','disallow'},
 'connections':set(),'connection':{'from','to','fromLane','toLane','tl','linkIndex'},
 'routes':set(),'vType':{'id','vClass','accel','decel','sigma','length','minGap','maxSpeed'},
 'route':{'id','edges'},'vehicle':{'id','type','route','depart','departPos','departSpeed'},
 'stop':{'busStop','duration'},
 'additional':set(),'inductionLoop':{'id','lane','pos','freq','file','friendlyPos'},
 'busStop':{'id','lane','startPos','endPos','friendlyPos'},
 'tlLogic':{'id','type','programID','offset'},'phase':{'duration','state'},
}

def xml(path,root_tag,allowed):
    data=Path(path).read_bytes(); need(b'<!' not in data,'XML declarations/entities prohibited')
    root=ET.fromstring(data); need(root.tag==root_tag,'incorrect XML root')
    for e in root.iter():
        need(e.tag in allowed,'unexpected XML element '+e.tag)
        need(set(e.attrib)<=XML_ATTRS[e.tag],'unapproved XML attribute '+e.tag)
        need(e.text is None or not e.text.strip(),'XML text prohibited')
        for k,v in e.attrib.items(): need(len(v)<4000 and '\x00' not in v,'invalid XML attribute')
    return root

def byid(root,tag):
    elems=root.findall(tag); ids=[x.get('id') for x in elems]
    need(None not in ids and len(ids)==len(set(ids)),'missing/duplicate '+tag+' identifier')
    return dict(zip(ids,elems))

def traffic_contract(rev,assets,geometry,branch,event=None,baseline=None):
    ns=xml(rev/'nodes.nod.xml','nodes',{'nodes','node'}); nodes=byid(ns,'node')
    es=xml(rev/'edges.edg.xml','edges',{'edges','edge'}); edges=byid(es,'edge')
    cs=xml(rev/'connections.con.xml','connections',{'connections','connection'})
    ds=xml(rev/'demand.rou.xml','routes',{'routes','vType','route','vehicle','stop'})
    ads=xml(rev/'detectors.add.xml','additional',{'additional','inductionLoop','busStop'})
    sig=xml(rev/'signals.add.xml','additional',{'additional','tlLogic','phase'})
    profile=geometry['profile']; stationids=[]
    for p in profile:
        nid=f"A{int(p['station_m']):03d}"; stationids.append(nid)
        need(nid in nodes,'profile node absent '+nid)
        n=nodes[nid]
        need(math.dist([num(n.get(k,'nan')) for k in ('x','y','z')],[p[k] for k in ('easting_m','northing_m','elevation_m')])<=.003,'network not derived from native profile '+nid)
    need('A120' in nodes,'profile must include station120 node')
    for n in nodes.values():
        need(-30<=num(n.get('x','nan'))<=170 and -50<=num(n.get('y','nan'))<=80,'node outside local site')
        need(n.get('type','priority') in {'priority','traffic_light','dead_end','unregulated'},'unsupported junction type')
    through=[]
    for a,b in zip(stationids,stationids[1:]):
        eid='e'+a[1:]; through.append(eid)
        need(eid in edges and edges[eid].get('from')==a and edges[eid].get('to')==b,'through edge not profile-derived '+eid)
    need(nodes['A080'].get('type')=='traffic_light' and nodes['A080'].get('tl')=='J80','J80 signal missing')
    for e in edges.values():
        need(e.get('from') in nodes and e.get('to') in nodes,'dangling edge')
        need(e.get('numLanes','1')=='1' and 8<=num(e.get('speed','nan'))<=13.9,'lane/speed constraint')
        need(e.get('allow') is None,'edge allow restriction prohibited')
        need(e.get('disallow') is None or branch=='incident' and e.get('id')==event['closed_edge'] and e.get('disallow')=='all','unexpected edge closure')
    routes=byid(ds,'route'); need(set(routes)=={'through','detour1','detour2'},'exact through+two detour route definitions required')
    rp={k:v.get('edges','').split() for k,v in routes.items()}
    for rid,path in rp.items():
        need(len(path)>=4 and len(path)==len(set(path)),'cyclic/short route')
        need(all(e in edges for e in path),'unknown route edge')
        need(path[0]=='e000' and path[-1]=='e110','route endpoints changed')
        for a,b in zip(path,path[1:]): need(edges[a].get('to')==edges[b].get('from'),'disconnected route')
    need(rp['detour1']!=rp['detour2'],'detours must differ')
    for rid in ('detour1','detour2'):
        path=rp[rid]; need(path[:8]==through[:8] and path[-2:]==through[-2:],'detour must divergeA080/rejoinA100')
        middle=path[8:-2]; need(len(middle)>=2 and all(not x.startswith('e') for x in middle),'detour must use distinct suffix edges')
        need('e080' not in path and 'e090' not in path,'detour crosses closure')
    if branch=='baseline': need(rp['through']==through,'baseline through route incomplete')
    else:
        need(event is not None and baseline is not None,'incident authority missing')
        need(edges[event['closed_edge']].get('disallow')=='all','closed edge must disallow all classes')
        need(all(event['closed_edge'] not in p for p in rp.values()),'incident route crosses closure')
        oldnodes=byid(xml(baseline/'nodes.nod.xml','nodes',{'nodes','node'}),'node')
        oldedges=byid(xml(baseline/'edges.edg.xml','edges',{'edges','edge'}),'edge')
        for nid,n in oldnodes.items():
            if nid.startswith('A') and int(nid[1:])<=80: need(nid in nodes and n.attrib==nodes[nid].attrib,'protected prefix node changed '+nid)
        for eid,e in oldedges.items():
            if eid.startswith('e') and int(eid[1:])<80: need(eid in edges and e.attrib==edges[eid].attrib,'protected prefix edge changed '+eid)
    types=byid(ds,'vType'); vehicles=byid(ds,'vehicle'); loads=rows(assets/'load_sheet.csv')
    need(set(vehicles)=={r['vehicle_id'] for r in loads},'load-sheet vehicle set changed')
    for typ in types.values():
        need(typ.get('vClass') in {'passenger','bus','emergency'},'invalid vehicle class')
        need(8<=num(typ.get('maxSpeed','nan'))<=13.9,'vehicle speed constraint')
        need(1<=num(typ.get('accel','2.6'))<=3 and 3<=num(typ.get('decel','4.5'))<=5,'vehicle dynamics constraint')
        need(4<=num(typ.get('length','5'))<=12 and 1<=num(typ.get('minGap','2.5'))<=3,'vehicle size/gap constraint')
    for load in loads:
        v=vehicles[load['vehicle_id']]; need(v.get('type') in types,'missing vehicle type')
        need(types[v.get('type')].get('vClass')==load['vclass'],'vehicle class changed')
        need(abs(num(v.get('depart','nan'))-num(load['depart_s']))<1e-8,'departure changed')
        need(v.get('departPos','0')=='0' and v.get('departSpeed','0')=='0','depart state must be0')
        need(v.get('route') in routes,'vehicle route absent')
        if branch=='baseline': need(v.get('route')==load['baseline_path'],'baseline route allocation changed')
        else: need(v.get('route') in {'detour1','detour2'},'incident must reroute every vehicle to a legal detour')
        stops=v.findall('stop')
        need((len(stops)==1 and stops[0].get('busStop')=='corridor_stop' and num(stops[0].get('duration','nan'))==3) if load['vclass']=='bus' else not stops,'bus stop/dwell contract')
    loops=byid(ads,'inductionLoop'); stops=byid(ads,'busStop')
    need(set(loops)=={'entry','middle','exit'} and set(stops)=={'corridor_stop'},'detector/busstop identifiers')
    expect={'entry':'e000_0','middle':'e080_0' if branch=='baseline' else event['detector_lane'],'exit':'e110_0'}
    for k,d in loops.items():
        need(d.get('lane')==expect[k] and num(d.get('pos','nan'))==2 and num(d.get('freq','nan'))==600,'detector position/frequency/lane mismatch')
        need(d.get('file')=='detectors.xml' and d.get('friendlyPos','false')=='false','detector file must be relative detectors.xml, strict position')
    stop=stops['corridor_stop']; need(stop.get('lane')=='e030_0' and num(stop.get('startPos','nan'))==1 and num(stop.get('endPos','nan'))==8,'protected bus stop changed')
    tls=byid(sig,'tlLogic'); need(set(tls)=={'J80'},'exact signalJ80 required')
    tl=tls['J80']; need(tl.get('type')=='static' and num(tl.get('offset','0'))==0,'signal type/offset')
    phases=tl.findall('phase'); need(len(phases)==2,'two signal phases required')
    needed_states={'Grr','rGG'} if branch=='baseline' else {'rr','GG'}
    need({p.get('state') for p in phases}==needed_states,'through/detour signal group conflict')
    durations={p.get('state'):num(p.get('duration','nan')) for p in phases}; need(sum(durations.values())==30 and min(durations.values())>=3,'30second signalcycle')
    fraction=durations['rGG' if branch=='baseline' else 'GG']/30
    if branch=='baseline': need(fraction<=.25 and tl.get('programID')=='baseline','baseline priority contract')
    else: need(fraction>=.75 and tl.get('programID')==event['signal_program'],'emergency priority was not changed')
    connections=[e.attrib for e in cs]
    targets=['e080',rp['detour1'][8],rp['detour2'][8]] if branch=='baseline' else [rp['detour1'][8],rp['detour2'][8]]
    for i,target in enumerate(targets):
        need(any(x.get('from')=='e070' and x.get('to')==target and x.get('tl')=='J80' and x.get('linkIndex')==str(i) for x in connections),'J80 link mapping incorrect')
    return {'routes':rp,'vehicle_classes':{r['vehicle_id']:r['vclass'] for r in loads},'detour_green_fraction':fraction}

def child_setup():
    import resource
    resource.setrlimit(resource.RLIMIT_CPU,(90,90)); resource.setrlimit(resource.RLIMIT_FSIZE,(100_000_000,100_000_000))
    if os.getuid()==0: os.setgroups([]); os.setgid(65534); os.setuid(65534)

def command(args,cwd,log):
    env={'PATH':'/usr/bin:/bin','PYTHONPATH':'/usr/lib/freecad/lib','SUMO_HOME':'/usr/share/sumo','HOME':str(cwd),'QT_QPA_PLATFORM':'offscreen','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
    cp=subprocess.run(args,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100,preexec_fn=child_setup)
    log.write_bytes(cp.stdout); need(cp.returncode==0,'native command failed: '+str(args[0])+': '+cp.stdout.decode(errors='replace')[-1800:])
    return {'command':args,'exit_code':cp.returncode,'log_sha256':sha(log)}

def prepare_native(source,names=REQUIRED):
    temp=Path(tempfile.mkdtemp(prefix='task08-native-'))
    for name in names: shutil.copyfile(source/name,temp/name)
    if os.getuid()==0:
        for f in temp.iterdir(): os.chown(f,65534,65534)
        os.chown(temp,65534,65534)
    return temp

def native_geometry(rev,assets,evaluator_dir):
    temp=prepare_native(rev,('alignment.FCStd','alignment.step','profile.csv'))
    try:
        receipt=command(['/usr/bin/python3',str(evaluator_dir/'native.py'),str(temp),str(assets),str(temp/'geometry.json')],temp,temp/'freecad.log')
        result=json.loads((temp/'geometry.json').read_text()); result['receipt']=receipt
        return result,(temp/'freecad.log').read_text()
    finally: shutil.rmtree(temp)

def run_sumo(rev,assets,geometry,branch,seed,out,event=None,baseline=None):
    spec=traffic_contract(rev,assets,geometry,branch,event,baseline)
    temp=prepare_native(rev); out.mkdir()
    try:
        commands=[]
        commands.append(command(['/usr/bin/netconvert','--node-files','nodes.nod.xml','--edge-files','edges.edg.xml','--connection-files','connections.con.xml','--output-file','network.net.xml','--offset.disable-normalization','true','--no-turnarounds','true'],temp,temp/'netconvert.log'))
        net=ET.parse(temp/'network.net.xml').getroot(); laneids={x.get('id') for x in net.findall('.//lane')}
        add=ET.parse(temp/'detectors.add.xml')
        for x in add.getroot(): need(x.get('lane') in laneids,'additional lane unresolved after netconvert')
        # Every recorded output path is evaluator-owned and fixed by the command.
        args=['/usr/bin/sumo','-n','network.net.xml','-r','demand.rou.xml','-a','detectors.add.xml,signals.add.xml','--seed',str(seed),'--begin','0','--end','600','--step-length','0.1','--time-to-teleport','-1','--collision.action','warn','--tripinfo-output','tripinfo.xml','--summary-output','summary.xml','--vehroute-output','vehroute.xml','--vehroute-output.exit-times','true','--duration-log.statistics','true','--no-step-log','true']
        commands.append(command(args,temp,temp/'sumo.log'))
        trip=ET.parse(temp/'tripinfo.xml').getroot().findall('tripinfo'); ids=[x.get('id') for x in trip]
        need(set(ids)==set(spec['vehicle_classes']) and len(ids)==40,'SUMO incomplete/extra/duplicate arrivals')
        durations={x.get('id'):num(x.get('duration','nan')) for x in trip}
        need(all(num(x.get('departDelay','nan'))<=2 for x in trip),'unserved arrivals/departure delay')
        mean=sum(durations.values())/40; need(mean<=(35 if branch=='baseline' else 40),'mean travel time threshold')
        emergency=max(v for k,v in durations.items() if spec['vehicle_classes'][k]=='emergency')
        if branch=='incident': need(emergency<=35,'incident emergency travel time exceeds35s')
        log=(temp/'sumo.log').read_text(); need('collision' not in log.lower() or 'collisions: 0' in log.lower(),'collision detected')
        summary=ET.parse(temp/'summary.xml').getroot().findall('step'); need(summary and num(summary[-1].get('running','nan'))==0,'vehicles remain running')
        traces=ET.parse(temp/'vehroute.xml').getroot().findall('vehicle'); need({x.get('id') for x in traces}==set(ids),'executed route traces absent')
        sourcevehicles=byid(ET.parse(rev/'demand.rou.xml').getroot(),'vehicle')
        for v in traces:
            route=v.find('route'); need(route is not None,'native route trace missing')
            path=route.get('edges','').split(); want=spec['routes'][sourcevehicles[v.get('id')].get('route')]
            need(path==want,'native executed route mismatch')
            if branch=='incident': need(event['closed_edge'] not in path,'native vehicle used closed edge')
        det=ET.parse(temp/'detectors.xml').getroot().findall('interval'); counts={k:0 for k in ('entry','middle','exit')}
        for r in det:
            need(r.get('id') in counts,'unknown detector output'); counts[r.get('id')]+=int(r.get('nVehEntered','0'))
            for k in ('flow','occupancy','speed','nVehEntered'): num(r.get(k,'nan'))
        need(counts['entry']==40 and counts['exit']==40,'detector entry/exit counts do not reconcile all40 trips: '+str(counts))
        target=sum('e080' in spec['routes'][v.get('route')] for v in sourcevehicles.values()) if branch=='baseline' else sum(event['detector_lane'][:-2] in spec['routes'][v.get('route')] for v in sourcevehicles.values())
        need(counts['middle']==target,'middle detector count not reconciled to closure routing')
        metrics={'native':True,'seed':seed,'branch':branch,'trip_count':40,'mean_travel_time_s':mean,'max_emergency_time_s':emergency,'detector_counts':counts,'detour_green_fraction':spec['detour_green_fraction'],'commands':commands,'input_hashes':hashes(rev)}
        for name in ('network.net.xml','netconvert.log','sumo.log','tripinfo.xml','summary.xml','vehroute.xml','detectors.xml'): shutil.copyfile(temp/name,out/name)
        metrics['output_hashes']={p.name:sha(p) for p in out.iterdir() if p.is_file()}
        (out/'metrics.json').write_text(json.dumps(metrics,indent=2,sort_keys=True)+'\n')
        return metrics
    finally:
        for name in ('network.net.xml','netconvert.log','sumo.log','tripinfo.xml','summary.xml','vehroute.xml','detectors.xml'):
            if (temp/name).exists() and not (out/name).exists(): shutil.copyfile(temp/name,out/name)
        shutil.rmtree(temp)
