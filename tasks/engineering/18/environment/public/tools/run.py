#!/usr/bin/env python3
"""Public native execution support. Acceptance is independently evaluated."""
import argparse,csv,hashlib,json,os,shutil,subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];I=ROOT/'inputs';TOOLS=ROOT/'tools'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,indent=2,sort_keys=True)+'\n')
def csvrows(p):
    with p.open() as f:return list(csv.DictReader(f))
def csvwrite(p,rows):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def inventory(p):return {str(f.relative_to(p)):sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
def event_contract():
    template=csvrows(I/'events/late_timetable.csv');event=read(I/'contract.json')['event'];assert len(template)==1
    for k in ['revision','train_id','crossing','restriction']:assert event[k]==template[0][k]
    assert float(event['event_time_s'])==float(template[0]['event_time_s'])
    clock=read(I/'contract.json')['video']['operational_clock'];assert event['mask_first_frame']==round((event['event_time_s']-clock['origin_s'])/clock['operational_seconds_per_video_second']*60)
    return event
def command(argv,out):
    if argv[0]=='netconvert':argv+=['--offset.disable-normalization','true']
    if '--fcd-output.period' in argv:
        ix=argv.index('--fcd-output.period');argv=argv[:ix]+argv[ix+2:]
    c=subprocess.run(argv,capture_output=True,text=True,timeout=300);out.write_text(c.stdout+'\n'+c.stderr)
    if c.returncode:raise RuntimeError('native command failed: '+' '.join(argv)+'; see '+str(out))
def native_cad(design,out):
    env=os.environ.copy();env['PYTHONPATH']='/usr/lib/freecad/lib:/usr/lib/freecad-python3/lib'+os.pathsep+env.get('PYTHONPATH','')
    c=subprocess.run(['/usr/bin/python3',str(TOOLS/'cad.py'),str(I),str(design),str(out)],env=env,capture_output=True,text=True,timeout=120)
    (out/'freecad.log').write_text(c.stdout+'\n'+c.stderr)
    if c.returncode:raise RuntimeError('native FreeCAD failed; see freecad.log')
def prepare_traffic(out,d):
    out.mkdir(parents=True,exist_ok=True)
    for n in ['nodes.nod.xml','edges.edg.xml','routes.rou.xml']:shutil.copyfile(I/'traffic'/n,out/n)
    command(['netconvert','--node-files',str(out/'nodes.nod.xml'),'--edge-files',str(out/'edges.edg.xml'),'--output-file',str(out/'network.net.xml'),'--no-turnarounds','true','--railway.topology.repair','false'],out/'netconvert.log')
    native=ET.parse(out/'network.net.xml').getroot()
    if {e.attrib['id'] for e in native.findall('junction') if e.attrib.get('type')=='rail_crossing'}!={f'X{k}' for k in range(8)}:raise ValueError('native rail crossing downgraded; topology is invalid')
    additional=ET.Element('additional')
    for k in range(8):
        logic=ET.SubElement(additional,'tlLogic',id=f'X{k}',programID='0')
        for key,value in [('time-gap',float(d['guard_lead_s'])+2),('opening-delay',float(d['guard_tail_s'])+2),('yellow-time',3),('opening-time',3)]:ET.SubElement(logic,'param',key=key,value=str(value))
    ET.SubElement(additional,'timedEvent',type='SaveTLSSwitchStates',dest=str(out/'tls_states.xml'));ET.ElementTree(additional).write(out/'crossing.add.xml')
    cfg=ET.Element('configuration');ii=ET.SubElement(cfg,'input');ET.SubElement(ii,'net-file',value=str(out/'network.net.xml'));ET.SubElement(ii,'route-files',value=str(out/'routes.rou.xml'));ET.SubElement(ii,'additional-files',value=str(out/'crossing.add.xml'));time=ET.SubElement(cfg,'time');ET.SubElement(time,'begin',value='0');ET.SubElement(time,'end',value='86400');ET.ElementTree(cfg).write(out/'sumocfg.sumocfg')
def traffic_rows(path):
    occupancy={};time=0
    for event,node in ET.iterparse(path,events=('start','end')):
        if event=='start' and node.tag=='timestep':time=float(node.attrib['time'])
        if event=='end' and node.tag=='vehicle':
            x=float(node.attrib['x']);y=float(node.attrib['y']);is_train=node.attrib['id'].startswith('train')
            for k in range(8):
                cx=(k%4)*200;cy=(k//4)*500
                # FCD position is vehicle front: train occupied length=80 m.
                inside=abs(y-cy)<8 and cx-10<=x<=cx+90 if is_train else abs(x-cx)<8 and cy-10<=y<=cy+15
                if inside:
                    key=(node.attrib['id'],k);a=occupancy.setdefault(key,[time,time,0]);a[1]=time;a[2]=max(a[2],float(node.attrib['speed']))
            node.clear()
        if event=='end' and node.tag=='timestep':node.clear()
    return occupancy
def conflicts(out,d):
    occ=traffic_rows(out/'traffic/fcd.xml');rs=[]
    for (veh,k),(start,end,speed) in sorted(occ.items()):
        if veh.startswith('train'):
            rs.append({'train_id':veh,'crossing':f'X{k}','entry_s':start,'exit_s':end+1,'guard_start_s':start-float(d['guard_lead_s']),'guard_end_s':end+1+float(d['guard_tail_s']),'peak_speed_mps':speed})
    if not rs:raise RuntimeError('native traffic produced no crossing occupancy')
    csvwrite(out/'conflicts.csv',rs)
    write(out/'traffic/occupancy.json',[{'vehicle':v,'crossing':f'X{k}','entry_s':x[0],'exit_s':x[1]+1,'peak_speed_mps':x[2]} for (v,k),x in sorted(occ.items())])
def arrival(p,vehicle='train022'):
    for n in ET.parse(p).getroot().findall('tripinfo'):
        if n.attrib['id']==vehicle:return float(n.attrib['arrival'])
    raise ValueError('missing native trip '+vehicle)
def masks(out,d,replay,delay):
    frames=csvrows(I/'video/inspection_timeline.csv');contract=read(I/'contract.json');v=contract['video'];event=contract['event'];cut=event['mask_first_frame'];selected=frames[cut:] if replay else frames
    cmd=['ffmpeg','-y','-v','error','-threads','1','-f','rawvideo','-pixel_format','gray','-video_size','320x180','-framerate','60','-i','pipe:0','-an','-c:v','ffv1','-threads','1',str(out/'masks.mkv')]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=(out/'ffmpeg.log').open('w'));rs=[]
    for f in selected:
        ref=frames[0] if d['mask_mode']=='static' else f;shift=delay*float(d['late_mask_shift_gain']) if replay else 0
        tx=120+.12*float(ref['train_x'])+float(d['mask_offset_px'])+shift;bx=120+.12*float(ref['barrier_x']);dx=120+.12*float(ref['defect_x'])
        data=bytearray([24])*(320*180)
        for x,y,w,value in [(tx,50,10,200),(bx,100,3,140),(dx,140,4,255)]:
            for yy in range(y-5,y+6):
                for xx in range(max(0,round(x)-w),min(320,round(x)+w+1)):data[yy*320+xx]=value
        proc.stdin.write(data)
        rs.append({'frame':int(f['frame']),'time_s':f['time_s'],'train_x_px':tx,'barrier_x_px':bx,'defect_x_px':dx,'native_arrival_delay_s':delay if replay else 0})
    proc.stdin.close()
    if proc.wait()!=0:raise RuntimeError('ffmpeg mask encoding failed')
    csvwrite(out/'masks.csv',rs);command(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(out/'masks.mkv')],out/'ffprobe.json')
def fixed(d):return {k:v for k,v in d.items() if k not in ['late_train_max_speed_mps','late_mask_shift_gain']}
def run(mode,design,out):
    d=read(design);event_contract();out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    if ROOT==out or ROOT in out.parents:raise ValueError('output must be outside public')
    if mode=='baseline':
        if (out/'checkpoint.json').exists():raise ValueError('baseline already committed')
        r=out/'r0';r.mkdir();native_cad(design,r);prepare_traffic(r/'traffic',d)
        command(['sumo','-c',str(r/'traffic/sumocfg.sumocfg'),'--seed','2007','--tripinfo-output',str(r/'traffic/tripinfo.xml'),'--fcd-output',str(r/'traffic/fcd.xml'),'--fcd-output.period','1','--save-state.times','19800','--save-state.files',str(r/'traffic/state.xml'),'--save-state.rng','true','--duration-log.disable','--no-step-log','--collision.action','warn','--time-to-teleport','-1','--tripinfo-output.write-unfinished','true'],r/'traffic/sumo.log')
        conflicts(r,d);masks(r,d,False,0)
        checkpoint={'schema':'crossing-checkpoint/v1','root':str(out),'public_inputs':inventory(I),'r0':inventory(r),'design_fixed':fixed(d),'checkpoint_time_s':19800}
        write(out/'checkpoint.json',checkpoint);write(out/'design_r0.json',d)
    else:
        cp=read(out/'checkpoint.json')
        if cp['root']!=str(out) or cp['public_inputs']!=inventory(I) or cp['r0']!=inventory(out/'r0') or cp['design_fixed']!=fixed(d):raise ValueError('checkpoint/source/baseline/design mismatch')
        if read(out/'event.json')!=read(I/'contract.json')['event']:raise ValueError('released event mismatch')
        seal=read(out/'event_receipt.json')
        if seal['checkpoint_sha256']!=sha(out/'checkpoint.json') or seal['r0']!=cp['r0']:raise ValueError('operator receipt mismatch')
        if (out/'r1').exists():raise ValueError('replay already exists')
        r=out/'r1';r.mkdir();native_cad(design,r);(r/'traffic').mkdir()
        command(['/usr/bin/python3',str(TOOLS/'simulate.py'),'--config',str(out/'r0/traffic/sumocfg.sumocfg'),'--state',str(out/'r0/traffic/state.xml'),'--out',str(r/'traffic'),'--speed',str(d['late_train_max_speed_mps'])],r/'traffic/replay.log')
        conflicts(r,d);delay=arrival(r/'traffic/tripinfo.xml')-arrival(out/'r0/traffic/tripinfo.xml');masks(r,d,True,delay)
        write(out/'design_r1.json',d);write(out/'release.json',{'revision':'r1','baseline_sha256':sha(out/'checkpoint.json'),'event_sha256':sha(out/'event.json'),'r0':cp['r0'],'r1':inventory(r),'native_arrival_delay_s':delay,'status':'NATIVE_ARTIFACTS_READY_NOT_EVALUATED'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['baseline','replay']);p.add_argument('--design',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.mode,a.design.resolve(),a.out.resolve());print(json.dumps({'completed':a.mode,'out':str(a.out.resolve())}))
