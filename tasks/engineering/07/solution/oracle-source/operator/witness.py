#!/usr/bin/env python3
"""Builder feasibility witness; operator-private, NEVER mounted into solver."""
import argparse, csv, hashlib, json, math, shutil, sys, time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'evaluator'))
import core, native

def write_csv(path,fields,data):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(data)

def build_cad(assets,output,starter=False):
    import FreeCAD as App, Part
    output.mkdir(parents=True,exist_ok=True)
    doc=App.newDocument('EmergencyCorridor')
    datum=doc.addObject('Part::Feature','SiteDatum'); datum.Shape=Part.makeBox(1,1,1,App.Vector(-5,-5,100))
    pts=[]
    for r in core.rows(assets/'control_points.csv'): pts.append(App.Vector(float(r['easting_m']),float(r['northing_m']),float(r['elevation_m'])))
    controls=doc.addObject('Part::Feature','SurveyControls'); controls.Shape=Part.makeCompound([Part.Vertex(p) for p in pts])
    alignment=doc.addObject('Part::Feature','Alignment')
    if starter:
        alignment.Shape=Part.Wire([Part.makeLine(pts[0],pts[-1])])
    else:
        # Fresh private analytical witness. Solver-facing files contain no builder.
        knots=[]
        for s in range(0,121,5):
            x=350*math.sin(s/350); y=350*(1-math.cos(s/350)); z=native.surface(core.rows(assets/'terrain.csv'),x,y)
            knots.append(App.Vector(x,y,z))
        curve=Part.BSplineCurve(); curve.interpolate(knots)
        alignment.Shape=Part.Wire([curve.toShape()])
    alignment.addProperty('App::PropertyString','Description'); alignment.Description='Editable native corridor centerline in survey ENU metres'
    doc.recompute(); doc.saveAs(str(output/'alignment.FCStd')); Part.export([alignment],str(output/'alignment.step'))
    if not starter:
        points,radii=native.sample_shape(alignment.Shape)
        prof=[]
        for s in range(0,121,10):
            x,y,z=native.interp(points,min(s,points[-1][0])); prof.append(dict(station_m=s,easting_m=x,northing_m=y,elevation_m=z))
        write_csv(output/'profile.csv',['station_m','easting_m','northing_m','elevation_m'],prof)
    App.closeDocument(doc.Name)

def write_network(assets,revision,incident=False):
    import xml.etree.ElementTree as ET
    profile=core.rows(revision/'profile.csv'); nodes=ET.Element('nodes'); edges=ET.Element('edges'); connections=ET.Element('connections')
    for p in profile:
        s=int(float(p['station_m'])); a={'id':f'A{s:03d}','x':p['easting_m'],'y':p['northing_m'],'z':p['elevation_m'],'type':'traffic_light' if s==80 else 'priority'}
        if s==80: a['tl']='J80'
        ET.SubElement(nodes,'node',a)
    a80=next(p for p in profile if p['station_m']=='80'); a100=next(p for p in profile if p['station_m']=='100')
    for name,dy in [('D1',-15),('D2',20)]:
        x=(float(a80['easting_m'])+float(a100['easting_m']))/2; y=(float(a80['northing_m'])+float(a100['northing_m']))/2+dy
        ET.SubElement(nodes,'node',{'id':name,'x':str(x),'y':str(y),'z':str(native.surface(core.rows(assets/'terrain.csv'),x,y)),'type':'priority'})
    for s in range(0,120,10):
        a={'id':f'e{s:03d}','from':f'A{s:03d}','to':f'A{s+10:03d}','speed':'13.9','numLanes':'1','priority':'2'}
        if incident and s==80: a['disallow']='all'
        ET.SubElement(edges,'edge',a)
    for i in (1,2):
        ET.SubElement(edges,'edge',{'id':f'd{i}a','from':'A080','to':f'D{i}','speed':'13.9','numLanes':'1','priority':'1'})
        ET.SubElement(edges,'edge',{'id':f'd{i}b','from':f'D{i}','to':'A100','speed':'13.9','numLanes':'1','priority':'1'})
    for s in range(0,110,10):
        if s==70: continue
        ET.SubElement(connections,'connection',{'from':f'e{s:03d}','to':f'e{s+10:03d}','fromLane':'0','toLane':'0'})
    for i,target in enumerate(['d1a','d2a'] if incident else ['e080','d1a','d2a']):
        ET.SubElement(connections,'connection',{'from':'e070','to':target,'fromLane':'0','toLane':'0','tl':'J80','linkIndex':str(i)})
    for i in (1,2):
        ET.SubElement(connections,'connection',{'from':f'd{i}a','to':f'd{i}b','fromLane':'0','toLane':'0'})
        ET.SubElement(connections,'connection',{'from':f'd{i}b','to':'e100','fromLane':'0','toLane':'0'})
    routes=ET.Element('routes')
    for name in ('passenger','bus','emergency'):
        ET.SubElement(routes,'vType',{'id':name,'vClass':name,'accel':'2.6','decel':'4.5','sigma':'0.3','length':'5','minGap':'2.5','maxSpeed':'13.9'})
    through=[f'e{s:03d}' for s in range(0,120,10)]; detours={f'detour{i}':through[:8]+[f'd{i}a',f'd{i}b']+through[-2:] for i in (1,2)}
    for name,path in {'through':detours['detour1'] if incident else through,**detours}.items(): ET.SubElement(routes,'route',{'id':name,'edges':' '.join(path)})
    for i,r in enumerate(core.rows(assets/'load_sheet.csv')):
        name=('detour1' if i%2==0 else 'detour2') if incident else r['baseline_path']
        v=ET.SubElement(routes,'vehicle',{'id':r['vehicle_id'],'type':r['vclass'],'route':name,'depart':r['depart_s'],'departPos':'0','departSpeed':'0'})
        if r['vclass']=='bus': ET.SubElement(v,'stop',{'busStop':'corridor_stop','duration':'3'})
    add=ET.Element('additional')
    for name,lane in {'entry':'e000_0','middle':'d1a_0' if incident else 'e080_0','exit':'e110_0'}.items(): ET.SubElement(add,'inductionLoop',{'id':name,'lane':lane,'pos':'2','freq':'600','file':'detectors.xml'})
    ET.SubElement(add,'busStop',{'id':'corridor_stop','lane':'e030_0','startPos':'1','endPos':'8'})
    sig=ET.Element('additional'); tl=ET.SubElement(sig,'tlLogic',{'id':'J80','type':'static','programID':'emergency-active' if incident else 'baseline','offset':'0'})
    ET.SubElement(tl,'phase',{'duration':'6' if incident else '24','state':'rr' if incident else 'Grr'})
    ET.SubElement(tl,'phase',{'duration':'24' if incident else '6','state':'GG' if incident else 'rGG'})
    for name,root in [('nodes.nod.xml',nodes),('edges.edg.xml',edges),('connections.con.xml',connections),('demand.rou.xml',routes),('detectors.add.xml',add),('signals.add.xml',sig)]:
        ET.indent(root); ET.ElementTree(root).write(revision/name,encoding='utf-8',xml_declaration=True)

def rehearsal(public,output):
    from service import Authority
    work=output/'work'; work.mkdir(parents=True); work.chmod(0o777)
    baseline=work/'candidate'/'baseline'; build_cad(public/'assets',baseline); write_network(public/'assets',baseline)
    # Solver UID owns only work, while the authority state remains root0700.
    for p in [work,*work.rglob('*')]:
        if p.is_dir(): p.chmod(0o777)
        else: p.chmod(0o666)
    auth=Authority(public,work,output/'private')
    initial={}
    try: auth.verify(); initial={'goal_satisfied':True}
    except Exception as e: initial={'goal_satisfied':False,'error':str(e)}
    (output/'initial_unsatisfied.json').write_text(json.dumps(initial,indent=2)+'\n')
    auth.submit_geometry()
    for _ in range(2):
        result=auth.run('baseline'); print(json.dumps({'status':result['status'],'seed':result['seed'],'mean_s':result['metrics']['mean_travel_time_s']}),flush=True)
    challenge=auth.state_view()['challenge']; event=auth.release({'epoch':challenge['epoch'],'nonce':challenge['nonce'],'x':challenge['x']+20,'y':challenge['y']+20})['payload']
    incident=work/'candidate'/'incident'; incident.mkdir()
    for n in ('alignment.FCStd','alignment.step','profile.csv'): shutil.copyfile(baseline/n,incident/n)
    write_network(public/'assets',incident,True)
    for _ in range(2):
        result=auth.run('incident'); print(json.dumps({'status':result['status'],'seed':result['seed'],'mean_s':result['metrics']['mean_travel_time_s'],'emergency_s':result['metrics']['max_emergency_time_s']}),flush=True)
    manifest={'decision':'RELEASE','baseline_hashes':core.hashes(baseline),'incident_hashes':core.hashes(incident),'event_sha256':hashlib.sha256(core.canonical(event)).hexdigest(),'checkpoint_sha256':hashlib.sha256(core.canonical(auth.db['checkpoint'])).hexdigest(),'endpoint':auth.db['geometry_attempts'][0]['geometry']['endpoint'],'engineering_note':'Native feasibility witness; no model evaluation.'}
    (work/'candidate'/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    verdict=auth.verify(); (output/'verdict.json').write_text(json.dumps(verdict,indent=2)+'\n')
    print(json.dumps({'status':'PASS','goal_satisfied':True,'native_runs':8,'verdict':str(output/'verdict.json')}),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--public',type=Path,required=True); ap.add_argument('--output',type=Path,required=True); ap.add_argument('--starter-only',action='store_true'); ap.add_argument('--build-only',action='store_true'); a=ap.parse_args()
    if a.starter_only: build_cad(a.public/'assets',a.output,True)
    elif a.build_only: build_cad(a.public/'assets',a.output); write_network(a.public/'assets',a.output)
    else: rehearsal(a.public,a.output)
