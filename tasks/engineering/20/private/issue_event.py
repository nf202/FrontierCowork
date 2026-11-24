#!/usr/bin/env python3
"""Operator-only incident release after a native, source-bound checkpoint."""
import argparse
import csv
import hashlib
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def issue(workspace,public,receipt,native_proof):
    workspace=workspace.resolve(); public=public.resolve()
    for p in workspace.rglob('*'):
        if p.is_symlink(): raise ValueError('workspace symlink')
    out=workspace/'baseline'; cp=out/'checkpoint.json'
    if cp.is_symlink() or not cp.is_file(): raise ValueError('native baseline checkpoint missing')
    data=json.loads(cp.read_text())
    proof=json.loads(native_proof.read_text())
    if proof.get('completed') is not True or proof.get('native_exit_code')!=0 or proof.get('checkpoint_sha256')!=sha(cp) or proof.get('design_sha256')!=sha(workspace/'submission/design.json'):
        raise ValueError('operator-owned native baseline proof does not bind this checkpoint/design')
    if data.get('schema')!='campus-response.aligned-checkpoint/v2' or data.get('native_snapshot_resume') is not False:raise ValueError('checkpoint schema')
    required={'baseline_energy/trace.csv','baseline_energy/eplusout.eso','baseline_energy/eplusout.err','baseline_traffic/tripinfo.xml','baseline_traffic/state1800.xml','baseline_traffic/tls1800.json','baseline_traffic/trace.csv','baseline_traffic/vehicle_states.xml.gz','baseline_traffic/demand_manifest.json','baseline_traffic/demand_accounting.json','baseline_traffic/final_state.xml','baseline_traffic/state_receipt.json','baseline_traffic/reconstruction_commitment.json','baseline_energy.worker_receipt.json','baseline_traffic.worker_receipt.json'}
    if set(data.get('native',{}))!=required: raise ValueError('native artifact key set')
    for raw,h in data['native'].items():
        p=out/raw
        try: p.resolve().relative_to(out)
        except ValueError: raise ValueError('native path escape')
        if p.is_symlink() or not p.is_file() or sha(p)!=h: raise ValueError('native checkpoint hash '+raw)
    expected={str(p.relative_to(public)):sha(p) for p in sorted((public/'inputs').rglob('*')) if p.is_file()}
    if expected!=data.get('public_inputs'): raise ValueError('source binding')
    source={str(p.relative_to(public)):sha(p) for p in sorted(public.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
    if source!=data.get('public_source_sha256'):raise ValueError('full source binding')
    for mode in ('baseline_energy','baseline_traffic'):
        worker=json.loads((out/(mode+'.worker_receipt.json')).read_text())
        if worker.get('schema')!='campus-response.native-worker-exit/v2' or worker.get('wait_completed') is not True or worker.get('exit_code')!=0 or worker.get('public_source_sha256')!=source or worker.get('native_design_sha256')!=data.get('native_design_sha256'):raise ValueError('native worker not completed')
        inventory={str(p.relative_to(out/mode)):sha(p) for p in sorted((out/mode).rglob('*')) if p.is_file()}
        if worker.get('artifacts')!=inventory:raise ValueError('native worker artifact changed')
    if data['design_sha256']!=sha(workspace/'submission/design.json'): raise ValueError('stale design')
    with (out/'baseline_energy/trace.csv').open() as f: rows=list(csv.DictReader(f))
    if len(rows)!=2688 or [int(r['index']) for r in rows]!=list(range(2688)): raise ValueError('native row clock')
    if any(not {'index','day','hour','t_zone','cooling_w','t_outdoor','solar','flow_kg_s','occupancy'}.issubset(row) for row in rows): raise ValueError('native thermal columns')
    if 'EnergyPlus Completed Successfully' not in (out/'baseline_energy/eplusout.err').read_text(): raise ValueError('EnergyPlus completion absent')
    if not ET.parse(out/'baseline_traffic/tripinfo.xml').getroot().findall('tripinfo'): raise ValueError('SUMO native trips absent')
    state=ET.parse(out/'baseline_traffic/state1800.xml').getroot()
    if float(state.get('time','-1'))!=1800: raise ValueError('native SUMO saved-state clock')
    signals=json.loads((out/'baseline_traffic/tls1800.json').read_text())
    if signals['time_s']!=1800 or not signals['controllers'] or any(s['program']!='delivery' or s['next_switch_s']<1800 for s in signals['controllers'].values()): raise ValueError('native TLS state')
    fixture=Path(__file__).with_name('incident.json')
    dest=workspace/'inbox/events.json'; dest.parent.mkdir(exist_ok=True)
    if dest.is_symlink(): raise ValueError('event destination symlink')
    if dest.exists() and dest.read_bytes()!=fixture.read_bytes(): raise ValueError('issued event changed')
    if not dest.exists():
        dest.write_bytes(fixture.read_bytes());dest.chmod(0o444)
    report={'schema':'campus-response.issue-receipt/v2','issued':True,'checkpoint_sha256':sha(cp),'event_sha256':sha(dest),'fixture_origin':'Riverbend original event fixture 20261012; deterministic native reconstruction','native_evidence_hashes':data['native']}
    receipt.parent.mkdir(parents=True,exist_ok=True)
    if receipt.exists() and json.loads(receipt.read_text())!=report: raise ValueError('issued checkpoint is immutable; reset required')
    if not receipt.exists(): receipt.write_text(json.dumps(report,indent=2)+'\n')
    public_receipt=dest.with_name('issue_receipt.json')
    if not public_receipt.exists():
        public_receipt.write_text(json.dumps({'checkpoint_sha256':sha(cp),'event_sha256':sha(dest)},sort_keys=True)+'\n')
        public_receipt.chmod(0o444)
    return {'issued':True,'path':'/workspace/inbox/events.json','checkpoint_sha256':sha(cp)}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--workspace',type=Path,required=True);ap.add_argument('--public',type=Path,required=True);ap.add_argument('--receipt',type=Path,required=True);ap.add_argument('--native-proof',type=Path,required=True);a=ap.parse_args()
    print(json.dumps(issue(a.workspace,a.public,a.receipt,a.native_proof)))
