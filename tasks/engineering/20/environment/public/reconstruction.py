"""Versioned disk commitments for deterministic native prefix reconstruction."""
import csv
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
CHECKPOINT_NATIVE_FILES=(
    'baseline_energy/trace.csv','baseline_energy/eplusout.eso','baseline_energy/eplusout.err',
    'baseline_traffic/tripinfo.xml','baseline_traffic/state1800.xml','baseline_traffic/tls1800.json',
    'baseline_traffic/trace.csv','baseline_traffic/vehicle_states.xml.gz','baseline_traffic/demand_manifest.json',
    'baseline_traffic/demand_accounting.json','baseline_traffic/final_state.xml','baseline_traffic/state_receipt.json',
    'baseline_traffic/reconstruction_commitment.json','baseline_energy.worker_receipt.json','baseline_traffic.worker_receipt.json')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def native_design(design):return {k:v for k,v in design.items() if k!='incident'}
def source_hashes(public):return {str(p.relative_to(public)):sha(p) for p in sorted(public.rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
def xml_tree(node):return (node.tag,tuple(sorted(node.attrib.items())),node.text,node.tail,tuple(xml_tree(c) for c in node))
def write(path,value):path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
def bind(directory,public,design):
    names=('trace.csv','vehicle_states.xml.gz','state1800.xml','tls1800.json','demand_manifest.json','routes.xml','vtypes.xml','signals.xml')
    value={'schema':'campus-response.native-reconstruction/v2','checkpoint_s':1800,'seed':73,
           'native_design_sha256':canonical(native_design(design)),'public_source_sha256':source_hashes(public),
           'files':{name:sha(directory/name) for name in names},'snapshot_role':'diagnostic_only_not_restart_state'}
    write(directory/'reconstruction_commitment.json',value)
    return value
def verify_reference(directory,public,design):
    value=json.loads((directory/'reconstruction_commitment.json').read_text())
    if value['schema']!='campus-response.native-reconstruction/v2' or value['checkpoint_s']!=1800 or value['seed']!=73:raise ValueError('reconstruction schema/clock/seed')
    if value['native_design_sha256']!=canonical(native_design(design)) or value['public_source_sha256']!=source_hashes(public):raise ValueError('reconstruction source or native design changed')
    required={'trace.csv','vehicle_states.xml.gz','state1800.xml','tls1800.json','demand_manifest.json','routes.xml','vtypes.xml','signals.xml'}
    if set(value.get('files',{}))!=required:raise ValueError('reconstruction artifact key set')
    for name,digest in value['files'].items():
        if Path(name).name!=name or sha(directory/name)!=digest:raise ValueError('reconstruction artifact changed')
    with (directory/'trace.csv').open() as f:prefix=list(csv.DictReader(f))[:1800]
    clocks=[float(r['time_s']) for r in prefix]
    if len(prefix)!=1800 or any(not math.isfinite(t) or not t.is_integer() for t in clocks) or clocks!=list(range(1,1801)):raise ValueError('committed native prefix clock')
    return prefix
def verify_boundary(out,reference,checked_rows):
    if checked_rows!=1800:raise ValueError('prefix has not been fully checked')
    checks={'clock1800_native_state_semantics':xml_tree(ET.parse(out/'state1800.xml').getroot())==xml_tree(ET.parse(reference/'state1800.xml').getroot()),
            'native_tls':json.loads((out/'tls1800.json').read_text())==json.loads((reference/'tls1800.json').read_text()),
            'prefix_rows_checked_before_event':checked_rows}
    if not checks['clock1800_native_state_semantics'] or not checks['native_tls']:raise ValueError('native reconstruction checkpoint mismatch')
    receipt={'schema':'campus-response.prefix-verified/v2','clock_s':1800,'parent_commitment_sha256':sha(reference/'reconstruction_commitment.json'),'parent_trace_sha256':sha(reference/'trace.csv'),'checks':checks}
    write(out/'prefix_verified_at1800.json',receipt)
    return receipt
