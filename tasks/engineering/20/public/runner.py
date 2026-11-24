#!/usr/bin/env python3
"""Native task runner; no evaluator state and no built-in fitted solution."""
import argparse
import csv
import hashlib
import json
import math
import shutil
import subprocess
import sys
import datetime
import time
import uuid
from pathlib import Path
from physics import validate_design, metrics, fit_residuals
from reconstruction import CHECKPOINT_NATIVE_FILES, source_hashes

PUBLIC=Path(__file__).resolve().parent
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def native_design_sha(design):
    return hashlib.sha256(json.dumps({k:v for k,v in design.items() if k!='incident'},sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def write(path,value): path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
def read_csv(path):
    with path.open() as f: return list(csv.DictReader(f))
def events_read(path):
    data=json.loads(path.read_text()); events=data['events']; previous='aligned_checkpoint'; times=[]
    for event in events:
        if event['predecessor']!=previous: raise ValueError('event predecessor')
        if not isinstance(event['effective_s'],(int,float)) or not math.isfinite(event['effective_s']) or event['effective_s']<1800: raise ValueError('event time')
        times.append(event['effective_s']); previous=event['event_id']
    if len(set(e['event_id'] for e in events))!=len(events) or any(b<=a for a,b in zip(times,times[1:])): raise ValueError('event order')
    return events
def native_subprocess(mode,out,design,events=None,resume=None,traffic_stop_s=5400):
    args=[sys.executable,'-I','-S',str(PUBLIC/'launch.py'),'--worker',mode,'--submission',str(design),'--output',str(out)]
    if events: args+=['--events',str(events)]
    if resume: args+=['--resume',str(resume)]
    if traffic_stop_s!=5400:args+=['--traffic-stop-s',str(traffic_stop_s)]
    started=datetime.datetime.now(datetime.timezone.utc).isoformat();clock=time.monotonic()
    proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    stdout,stderr=proc.communicate();code=proc.wait()
    (out.parent/(out.name+'.log')).write_text(stdout+stderr)
    receipt={'schema':'campus-response.native-worker-exit/v2','worker_instance':uuid.uuid4().hex,'argv':args,'pid':proc.pid,'started_utc':started,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'elapsed_s':time.monotonic()-clock,'exit_code':code,'wait_completed':True,'public_source_sha256':source_hashes(PUBLIC),'native_design_sha256':native_design_sha(json.loads(design.read_text())),'artifacts':{str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()}}
    write(out.parent/(out.name+'.worker_receipt.json'),receipt)
    if code:raise RuntimeError('native '+mode+' failed; see '+out.name+'.log')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--submission',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--stage',choices=['baseline','full'],default='full');ap.add_argument('--events',type=Path);ap.add_argument('--worker');ap.add_argument('--resume',type=Path);ap.add_argument('--traffic-stop-s',type=int,choices=[1900,5400],default=5400)
    a=ap.parse_args(); designpath=a.submission if a.submission.is_file() else a.submission/'design.json'; design=json.loads(designpath.read_text());validate_design(design)
    for executable in ('energyplus','sumo','duarouter'):
        if shutil.which(executable) is None: raise RuntimeError('HOLD_RUNTIME: missing native '+executable)
    out=a.output.resolve()
    if a.worker:
        events=events_read(a.events) if a.events else None
        if a.worker.startswith('energy:'):
            from native_energy import run
            run(PUBLIC,out,design,a.worker.split(':')[1],events)
        else:
            from native_traffic_v2 import run
            run(PUBLIC,out,design,events,a.resume,stop_s=a.traffic_stop_s)
        return
    if out.exists(): raise ValueError('Choose a fresh output directory; published branches are append-only')
    out.mkdir(parents=True)
    if a.stage=='baseline':
        native_subprocess('energy:baseline',out/'baseline_energy',designpath)
        native_subprocess('traffic',out/'baseline_traffic',designpath)
        checkpoint={'schema':'campus-response.aligned-checkpoint/v2','clock_origin':'August28T15:30:00','checkpoint_s':1800,'design_sha256':sha(designpath),'public_inputs':{str(p.relative_to(PUBLIC)):sha(p) for p in sorted((PUBLIC/'inputs').rglob('*')) if p.is_file()},'public_source_sha256':source_hashes(PUBLIC),'lifecycle':'deterministic_native_prefix_reconstruction','native_snapshot_resume':False,'native':{name:sha(out/name) for name in CHECKPOINT_NATIVE_FILES}}
        checkpoint['native_design_sha256']=native_design_sha(design)
        write(out/'checkpoint.json',checkpoint)
        shutil.copyfile(designpath,out/'baseline_design.json')
    else:
        if not a.events: raise ValueError('full stage requires broker-issued --events')
        parent=a.events.resolve().parent.parent/'baseline'
        issued=json.loads(a.events.with_name('issue_receipt.json').read_text())
        if issued['checkpoint_sha256']!=sha(parent/'checkpoint.json') or issued['event_sha256']!=sha(a.events): raise ValueError('issued checkpoint or event changed')
        checkpoint=json.loads((parent/'checkpoint.json').read_text())
        if checkpoint['schema']!='campus-response.aligned-checkpoint/v2' or checkpoint['public_source_sha256']!=source_hashes(PUBLIC):raise ValueError('r2 source commitment changed')
        if checkpoint['native_design_sha256']!=native_design_sha(design): raise ValueError('native model/policies/traffic changed after checkpoint; reset and prepare a fresh checkpoint')
        for name,value in checkpoint['native'].items():
            if sha(parent/name)!=value: raise ValueError('native parent changed: '+name)
        for name in ('baseline_energy','baseline_traffic'): shutil.copytree(parent/name,out/name)
        for name in ('baseline_energy.worker_receipt.json','baseline_traffic.worker_receipt.json'):shutil.copyfile(parent/name,out/name)
        shutil.copyfile(parent/'checkpoint.json',out/'checkpoint.json')
        shutil.copyfile(parent/'baseline_design.json',out/'baseline_design.json')
    baseline=[{k:(v if k in ('controller','events') else float(v)) for k,v in row.items()} for row in read_csv(out/'baseline_energy/trace.csv')]
    write(out/'model_fit.json',fit_residuals(baseline,design['model']))
    summary={'baseline':metrics(baseline),'traffic':json.loads((out/'baseline_traffic/metrics.json').read_text())}
    if a.stage=='baseline':
        write(out/'summary.json',summary); print(json.dumps({'stage':'baseline','checkpoint':str(out/'checkpoint.json')}));return
    if not a.events: raise ValueError('full stage requires broker-issued --events')
    events=events_read(a.events)
    for policy in ('energy_policy','demand_policy'):
        native_subprocess('energy:'+policy,out/policy,designpath)
        rows=[{k:(v if k in ('controller','events') else float(v)) for k,v in row.items()} for row in read_csv(out/policy/'trace.csv')]
        summary[policy]=metrics(rows)
    apply=design['incident']['apply_events']
    native_subprocess('energy:demand_policy',out/'incident_energy',designpath,a.events if apply else None)
    native_subprocess('traffic',out/'checkpoint_control',designpath,None,out/'baseline_traffic')
    native_subprocess('traffic',out/'incident_traffic',designpath,a.events if apply else None,out/'baseline_traffic')
    noevent=read_csv(out/'demand_policy'/'trace.csv'); incident=read_csv(out/'incident_energy'/'trace.csv')
    first=min(e['effective_s'] for e in events); boundary=27*96+int((15.5+first/3600)*4)
    prefix_equal=noevent[:boundary]==incident[:boundary]
    baseline_traffic=read_csv(out/'baseline_traffic/trace.csv')
    traffic_continuity=baseline_traffic==read_csv(out/'checkpoint_control/trace.csv')
    traffic_prefix_equal=baseline_traffic[:1800]==read_csv(out/'incident_traffic/trace.csv')[:1800]
    with (out/'incident_suffix.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(incident[0]));writer.writeheader();writer.writerows(incident[boundary:])
    summary['incident_energy']=metrics([{k:(v if k in ('controller','events') else float(v)) for k,v in row.items()} for row in incident])
    summary['incident_traffic']=json.loads((out/'incident_traffic'/'metrics.json').read_text())
    summary['decision']=design['incident']['decision']
    write(out/'summary.json',summary)
    for label,directory in [('baseline','baseline_energy'),('mpc_energy_saving','energy_policy'),('mpc_demand_response','demand_policy')]:
        shutil.copyfile(out/directory/'trace.csv',out/({'baseline':'thermal_baseline.csv','mpc_energy_saving':'cost_policy_trace.csv','mpc_demand_response':'peak_policy_trace.csv'}[label]))
        if label!='baseline':
            policy=label.removeprefix('mpc_') if hasattr(label,'removeprefix') else label[4:]
            actions=read_csv(out/directory/'trace.csv')[-96:]
            with (out/('mpc_actions_'+policy+'.csv')).open('w',newline='') as f:
                writer=csv.DictWriter(f,fieldnames=list(actions[0]));writer.writeheader();writer.writerows(actions)
            shutil.copyfile(out/'model_fit.json',out/('rc_log_'+policy+'.json'))
    with (out/'metrics_comparison.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['label']+list(summary['baseline']));writer.writeheader()
        for label,key in [('baseline','baseline'),('mpc_energy_saving','energy_policy'),('mpc_demand_response','demand_policy')]: writer.writerow(dict(label=label,**summary[key]))
    write(out/'results_summary.json',summary)
    write(out/'replay.json',{'schema':'campus-response.replay/v2','parent_checkpoint_sha256':sha(out/'checkpoint.json'),'event_sha256':sha(a.events),'energy_prefix_rows':boundary,'energy_prefix_equal':prefix_equal,'energy_state_method':'deterministic_native_state_reconstruction','sumo_state_sha256':sha(out/'baseline_traffic/state1800.xml'),'sumo_tls_sha256':sha(out/'baseline_traffic/tls1800.json'),'sumo_native_snapshot_resume':False,'sumo_lifecycle':'deterministic_native_prefix_reconstruction','sumo_noevent_reconstruction_equal':traffic_continuity,'sumo_incident_prefix_equal':traffic_prefix_equal,'sumo_reconstruction_receipts':{name:sha(out/name) for name in ('checkpoint_control/prefix_verified_at1800.json','incident_traffic/prefix_verified_at1800.json','checkpoint_control.worker_receipt.json','incident_traffic.worker_receipt.json')},'events':events,'acknowledged_events':design['incident']['acknowledged_events'],'branches':{name:sha(out/name) for name in ('baseline_energy/trace.csv','baseline_traffic/trace.csv','demand_policy/trace.csv','incident_energy/trace.csv','incident_traffic/trace.csv','incident_suffix.csv','incident_traffic/suffix.csv')}})
    print(json.dumps({'stage':'full','prefix_equal':prefix_equal,'output':str(out)}))
if __name__=='__main__': main()
