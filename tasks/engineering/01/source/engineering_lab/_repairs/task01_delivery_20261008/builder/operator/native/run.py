#!/usr/bin/env python3
"""Fixed native stage code; input mounts contain only validated engineering files."""
import csv, hashlib, json, math, os, re, shutil, subprocess, sys
from pathlib import Path
I=Path('/input'); O=Path('/result')
def write(path,data): Path(path).write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n')
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def run(argv,log,env=None):
    with (O/log).open('wb') as f: p=subprocess.run(argv,stdout=f,stderr=subprocess.STDOUT,env=env)
    return p.returncode
def number(pattern,text):
    m=re.search(pattern,text,re.I|re.M); need(m is not None,'native report missing '+pattern); return float(m[1])
def raw(path):
    text=Path(path).read_text(); need('Plotname: Transient Analysis' in text,'not transient raw')
    nv=int(number(r'^No\. Variables:\s*(\d+)',text)); count=int(number(r'^No\. Points:\s*(\d+)',text))
    header,data=text.split('Values:',1); names={int(m[1]):m[2].lower() for m in re.finditer(r'^\s*(\d+)\s+(\S+)\s+\S+\s*$',header.split('Variables:',1)[1],re.M)}
    rows=[]; pending=[]
    for line in data.splitlines():
        f=line.split()
        if not f: continue
        if len(f)==2:
            if pending: rows.append(pending)
            need(f[0].isdigit(),'invalid raw index'); pending=[float(f[1])]
        else: pending.append(float(f[0]))
    if pending: rows.append(pending)
    need(len(rows)==count and all(len(r)==nv and all(math.isfinite(v) for v in r) for r in rows),'raw shape/nonfinite')
    need(all(b[0]>a[0] for a,b in zip(rows,rows[1:])),'raw time not increasing')
    return names,rows

def pnr():
    flow=Path('/OpenROAD-flow-scripts/flow'); cfg=flow/'designs/sky130hd/edge_controller'; src=flow/'designs/src/edge_controller'
    run(['/OpenROAD-flow-scripts/tools/install/OpenROAD/bin/openroad','-version'],'version.log')
    cfg.mkdir(parents=True,exist_ok=True); src.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(I/'rtl/edge_controller.sv',src/'edge_controller.sv'); shutil.copyfile(I/'rtl/flow.sdc',cfg/'constraint.sdc'); shutil.copyfile(I/'rtl/openroad_config.sanitized.mk',cfg/'config.mk')
    env=dict(os.environ,NUM_CORES='1',OMP_NUM_THREADS='1',OPENROAD_NUM_THREADS='1')
    # ORFS default all generates routed layout but does not run signoff targets.
    rc=run(['make','-C',str(flow),'DESIGN_CONFIG=designs/sky130hd/edge_controller/config.mk','NUM_CORES=1','all','drc','lvs'], 'flow.log',env)
    for label in ('results','reports','logs'):
        tree=flow/label/'sky130hd/edge_controller/base'
        if tree.is_dir(): shutil.copytree(tree,O/label)
    (O/'flow_exit_code').write_text(str(rc)+'\n'); need(rc==0,'native ORFS flow failed')
    for name in ['6_final.def','6_final.gds','6_final.odb']:
        need((O/'results'/name).is_file(),'final native artifact missing: '+name)
    rpt=(O/'reports/6_finish.rpt').read_text()
    need('Power (Watts)' in rpt,'native power report units are not Watts')
    wns=number(r'^\s*wns\s+max\s+([-+0-9.eE]+)',rpt); tns=number(r'^\s*tns\s+max\s+([-+0-9.eE]+)',rpt)
    power=number(r'^\s*Total\s+[\d.eE+\-]+\s+[\d.eE+\-]+\s+[\d.eE+\-]+\s+([\d.eE+\-]+)\s+[\d.]+%',rpt)
    drc=int(number(r'(\d+)',(O/'reports/6_drc_count.rpt').read_text()))
    lvs=(O/'logs/6_lvs.log').read_text(); match=bool(re.search(r'Congratulations! Netlists match',lvs,re.I))
    need(power>0 and math.isfinite(power),'invalid native power')
    metrics={'native':True,'wns_ns':wns,'tns_ns':tns,'power_w':power,'controller_load_a':power/1.5,'drc_count':drc,'lvs_match':match,'report_sha256':sha(O/'reports/6_finish.rpt')}
    with (O/'recommended_loadstep.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n'); writer.writerow(['time_ms','vout_v','iout_a'])
        for time,load in [(0,0),(.1,4),(.6,8),(1.,8)]: writer.writerow([f'{time:.3f}','1.500',f'{load+(power/1.5 if load else 0):.12g}'])
    write(O/'metrics.json',metrics)

def spice():
    run(['ngspice','--version'],'version.log')
    parent=json.loads((I/'parent.json').read_text()); vin,cap,resistance=parent['params']
    with (I/'spice/loadstep.csv').open() as f: profile=list(csv.DictReader(f))
    points=' '.join(f"{float(row['time_ms'])/1000:.12g} {float(row['iout_a']):.12g}" for row in profile)
    deck=f'''SF5 source-bound power path transient
.param VIN={vin:.12g}
V1 in 0 {{VIN}}
Iload out 0 PWL({points})
Cout out 0 {cap:.12g}
Rwire in out {resistance:.12g}
.tran 1u 1m 0 1u
.print tran v(in) v(out)
.control
set filetype=ascii
run
write /result/power.raw
.endc
.end
'''
    (O/'power_bound.cir').write_text(deck)
    monitor=(I/'spice/analog_monitor.sp').read_text(); monitor=re.sub(r'(?im)^\s*\.end\s*$','',monitor)
    monitor+='\n.print tran v(sense)\n.control\nset filetype=ascii\nrun\nwrite /result/analog_monitor.raw\n.endc\n.end\n'; (O/'analog_monitor_bound.sp').write_text(monitor)
    need(run(['ngspice','-b',str(O/'power_bound.cir')], 'power.log')==0,'native power transient failed')
    need(run(['ngspice','-b',str(O/'analog_monitor_bound.sp')], 'analog_monitor.log')==0,'native monitor transient failed')
    names,rows=raw(O/'power.raw'); _,monitor_rows=raw(O/'analog_monitor.raw')
    out=next(k for k,v in names.items() if v=='v(out)'); source=next(k for k,v in names.items() if v=='v(in)')
    window=[r for r in rows if .0006<=r[0]<=.001000001]; need(len(window)>100,'review window empty')
    low=min(r[out] for r in window); high=max(r[out] for r in window)
    losses=[(r[source]-r[out])**2/resistance for r in window]; loss=max(losses)
    write(O/'metrics.json',{'native':True,'parent':parent['id'],'vout_min_v':low,'vout_max_v':high,'droop_mV':max(0,1500-low*1000),'loss_w':loss,'heat_w':loss+parent['metrics']['power_w'],'sample_count':len(rows),'monitor_sample_count':len(monitor_rows),'raw_sha256':sha(O/'power.raw'),'profile_sha256':sha(I/'spice/loadstep.csv')})

def cad():
    env=dict(os.environ,SF5_CAD_INPUT=str(I),SF5_CAD_OUTPUT=str(O),QT_QPA_PLATFORM='offscreen')
    executable=shutil.which('freecadcmd') or shutil.which('FreeCADCmd'); need(executable,'FreeCAD missing')
    run([executable,'--version'],'version.log',env)
    rc=run([executable,'/native/cad.py'],'freecad.log',env)
    need(rc==0 and (O/'metrics.json').is_file(),'native FreeCAD validation failed')

if __name__=='__main__':
    try: {'pnr':pnr,'spice':spice,'cad':cad}[sys.argv[1]]()
    except Exception as exc: print(type(exc).__name__+': '+str(exc),file=sys.stderr); raise SystemExit(1)
