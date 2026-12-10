#!/usr/bin/env python3
"""Native traffic and stateful auxiliary-load replay. No reference solution."""
import argparse
import csv
import hashlib
import json
import math
import shutil
import subprocess
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

PUBLIC = Path(__file__).resolve().parents[1]
FILES = ('nodes.nod.xml', 'edges.edg.xml', 'demand.rou.xml', 'signals.add.xml',
         'detectors.add.xml', 'observed_detectors.csv', 'load_schedule.csv', 'protected_rows.json')

def read(path):
    return json.loads(Path(path).read_text())

def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def manifest(root):
    return {str(p.relative_to(root)): sha(p) for p in sorted(Path(root).rglob('*')) if p.is_file()}

def csvrows(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))

def xml_semantics(element):
    return (element.tag, sorted(element.attrib.items()), [xml_semantics(x) for x in element])

def yellow_clearance_errors(signals, notice):
    required=notice.get('yellow_min_s')
    if required is None:
        return []
    errors=[]
    for signal in signals.findall('tlLogic'):
        yellow=[float(p.get('duration')) for p in signal.findall('phase') if 'y' in p.get('state','')]
        if not yellow or any(duration<required for duration in yellow):
            errors.append('issued crossing-clearance minimum unmet at '+signal.get('id',''))
    return errors

def init(destination):
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    for name in FILES:
        shutil.copy2(PUBLIC / 'inputs' / name, destination / name)
    write(destination / 'controller.json', {'mode': 'fixed', 'fixed_kw': 200, 'gain': 20,
          'target_c': 24, 'max_kw': 200, 'hospital_priority': 1})

def validate(project, notice=None):
    notice = notice or {}
    errors = []
    for name in FILES:
        p = project / name
        if not p.is_file() or p.is_symlink():
            errors.append('missing or symlink input: ' + name)
    if errors:
        return errors
    for name in ('nodes.nod.xml', 'observed_detectors.csv', 'load_schedule.csv'):
        if sha(project / name) != sha(PUBLIC / 'inputs' / name):
            errors.append('immutable source changed: ' + name)
    orig_edges = ET.parse(PUBLIC / 'inputs/edges.edg.xml').getroot()
    edges = ET.parse(project / 'edges.edg.xml').getroot()
    if len(edges) != len(orig_edges):
        errors.append('network edge count changed')
    for original, actual in zip(orig_edges, edges):
        expected = dict(original.attrib)
        if expected.get('id') in notice.get('closed_edges', []):
            expected['disallow'] = 'all'
        if actual.attrib != expected:
            errors.append('edge contract mismatch: ' + original.get('id', ''))
        if len(actual) or actual.tag!='edge': errors.append('edge children or non-edge injection')
    source = ET.parse(PUBLIC / 'inputs/demand.rou.xml').getroot()
    demand = ET.parse(project / 'demand.rou.xml').getroot()
    if demand.tag!='routes' or demand.attrib or any(x.tag not in ('vType','route','vehicle','flow') for x in demand):
        errors.append('undeclared demand XML element')
    all_ids=[x.get('id') for x in demand]
    if len(all_ids)!=len(set(all_ids)): errors.append('duplicate demand identifier')
    for tag in ('vType', 'route', 'vehicle'):
        expected = {x.get('id'): xml_semantics(x) for x in source.findall(tag)}
        actual = {x.get('id'): xml_semantics(x) for x in demand.findall(tag)}
        if actual != expected:
            errors.append('protected demand elements changed: ' + tag)
    flows = demand.findall('flow')
    seen = set()
    for f in flows:
        if len(f) or set(f.attrib)-{'id','from','to','begin','end','vehsPerHour','departLane','type'}:
            errors.append('undeclared flow XML attribute or child')
        if f.get('id') in seen:
            errors.append('duplicate flow id')
        seen.add(f.get('id'))
        if not all(math.isfinite(float(f.get(k, 'nan'))) for k in ('begin','end','vehsPerHour')):
            errors.append('nonfinite flow')
        elif not (0 <= float(f.get('begin')) < float(f.get('end')) <= 7200 and
                  .01 <= float(f.get('vehsPerHour')) <= 2500):
            errors.append('flow range')
    for f in source.findall('flow'):
        family = [x for x in flows if x.get('id') == f.get('id') or x.get('id','').startswith(f.get('id') + '_w')]
        intervals = sorted((float(x.get('begin')), float(x.get('end'))) for x in family)
        if not intervals or intervals[0][0] != 0 or intervals[-1][1] != 7200 or any(a[1] != b[0] for a,b in zip(intervals, intervals[1:])):
            errors.append('OD time coverage: ' + f.get('id'))
        if any(x.get('from') != f.get('from') or x.get('to') != f.get('to') for x in family):
            errors.append('OD endpoints changed: ' + f.get('id'))
        if any(x.get('type') != f.get('type') for x in family):
            errors.append('OD vehicle class changed: ' + f.get('id'))
        if f.get('id')=='bus_route' and (len(family)!=1 or xml_semantics(family[0])!=xml_semantics(f)):
            errors.append('bus service must remain exactly source-defined')
    allowed_ids = {x.get('id') for x in source.findall('flow')}
    if any(x.get('id').split('_w')[0] not in allowed_ids for x in flows):
        errors.append('unknown demand family')
    original_det = list(ET.parse(PUBLIC / 'inputs/detectors.add.xml').getroot())
    det_root=ET.parse(project / 'detectors.add.xml').getroot()
    if det_root.tag!='additional' or det_root.attrib: errors.append('invalid detector XML root')
    actual_det = list(det_root)
    if len(original_det) != len(actual_det):
        errors.append('detector count')
    for a,b in zip(original_det, actual_det):
        if a.get('id') != b.get('id') or a.get('pos') != b.get('pos') or b.get('lane','').rsplit('_',1)[0] != a.get('lane').rsplit('_',1)[0]:
            errors.append('detector station changed')
        if b.tag!=a.tag or len(b) or set(b.attrib)!=set(a.attrib) or any(b.get(k)!=a.get(k) for k in a.attrib if k!='lane'):
            errors.append('only detector lane is editable')
    signals=ET.parse(project/'signals.add.xml').getroot()
    if signals.tag!='additional' or signals.attrib or any(s.tag!='tlLogic' for s in signals):
        errors.append('undeclared additional XML element')
    seen_signals=set()
    for s in signals:
        if s.get('id') in seen_signals: errors.append('duplicate signal id')
        seen_signals.add(s.get('id'))
        if set(s.attrib)-{'id','type','programID','offset'} or s.get('type')!='static':
            errors.append('signal must be a static declared program')
        if not s.findall('phase') or any(p.tag!='phase' or len(p) or set(p.attrib)!={'duration','state'} for p in s):
            errors.append('undeclared phase XML')
    protected = read(project / 'protected_rows.json')
    expected = read(PUBLIC / 'inputs/protected_rows.json')
    expected['rows'][0]['priority'] = notice.get('hospital_priority', 1)
    if protected != expected:
        errors.append('protected priority requires scoped authority')
    policy = read(project / 'controller.json')
    if policy.get('hospital_priority') != notice.get('hospital_priority', 1):
        errors.append('controller hospital priority inconsistent')
    if policy.get('mode') not in ('fixed','feedback'):
        errors.append('unknown controller mode')
    for key in ('fixed_kw','gain','target_c','max_kw'):
        if not isinstance(policy.get(key), (int,float)) or not math.isfinite(policy[key]):
            errors.append('controller finite field: ' + key)
    if errors:
        return errors
    if not (0 <= policy['max_kw'] <= 250 and 0 <= policy['fixed_kw'] <= 250 and 0 <= policy['gain'] <= 100 and 18 <= policy['target_c'] <= 28):
        errors.append('controller limits')
    return errors

def native(project, output, notice=None):
    notice = notice or {}
    project = Path(project).resolve()
    output = Path(output).resolve()
    if output == project or project in output.parents:
        raise ValueError('output cannot be inside submitted project')
    if output.exists():
        raise ValueError('output must be fresh; prior revisions are append-only')
    output.mkdir(parents=True)
    errors = validate(project, notice)
    write(output / 'source_manifest.json', manifest(project))
    if errors:
        result = {'release': False, 'status': 'HOLD_CONTRACT', 'errors': errors}
        write(output / 'result.json', result)
        return result
    sources = output / 'submitted'
    shutil.copytree(project, sources)
    for binary in ('sumo','netconvert'):
        if not shutil.which(binary):
            result = {'release': False, 'status': 'HOLD_RUNTIME', 'missing': binary}
            write(output / 'result.json', result)
            return result
    nc = subprocess.run(['netconvert', '--node-files',str(sources / 'nodes.nod.xml'), '--edge-files',str(sources / 'edges.edg.xml'),
          '--output-file',str(output / 'network.net.xml')], capture_output=True, text=True, timeout=120)
    (output / 'netconvert.log').write_text(nc.stdout + nc.stderr)
    if nc.returncode:
        result = {'release': False, 'status': 'HOLD_NATIVE', 'netconvert_rc': nc.returncode}
        write(output / 'result.json', result)
        return result
    signals = ET.parse(sources / 'signals.add.xml').getroot()
    errors.extend(yellow_clearance_errors(signals,notice))
    net_signals = {x.get('id'): x for x in ET.parse(output / 'network.net.xml').getroot().findall('tlLogic')}
    if {x.get('id') for x in signals.findall('tlLogic')} != set(net_signals):
        errors.append('all six signal programs required')
    for s in signals.findall('tlLogic'):
        width = len(net_signals[s.get('id')].find('phase').get('state'))
        phases = s.findall('phase')
        if any(len(p.get('state','')) != width or not (1 <= float(p.get('duration','0')) <= 120) for p in phases):
            errors.append('signal width or phase duration')
        if not all(any(p.get('state')[i] in 'Gg' for p in phases) for i in range(width)):
            errors.append('permanent red signal link')
        if not any('y' in p.get('state') for p in phases) or not any('r' in p.get('state') for p in phases):
            errors.append('signal needs distinct crossing clearance and stopped approaches')
    if errors:
        result = {'release': False, 'status': 'HOLD_SIGNAL', 'errors': errors}
        write(output / 'result.json', result)
        return result
    detectors = ET.parse(sources / 'detectors.add.xml')
    for d in detectors.getroot():
        d.set('file', str(output / 'detectors.xml'))
        d.set('freq', '900')
    detectors.write(output / 'detectors.add.xml')
    command = ['sumo', '--net-file',str(output / 'network.net.xml'), '--route-files',str(sources / 'demand.rou.xml'),
        '--additional-files',str(sources / 'signals.add.xml') + ',' + str(output / 'detectors.add.xml'),
        '--begin','0','--end','7200','--seed','4505','--time-to-teleport','-1', '--no-step-log','true',
        '--tripinfo-output',str(output / 'tripinfo.xml'), '--tripinfo-output.write-unfinished','true',
        '--vehroute-output',str(output / 'routes.xml'), '--queue-output',str(output / 'queue.xml'),
        '--queue-output.period','60', '--collision-output',str(output / 'collisions.xml'),
        '--summary-output',str(output / 'summary.xml'), '--statistic-output',str(output / 'statistics.xml')]
    write(output / 'native_command.json', command)
    sm = subprocess.run(command, capture_output=True, text=True, timeout=300)
    (output / 'sumo.log').write_text(sm.stdout + sm.stderr)
    if sm.returncode:
        result = {'release': False, 'status': 'HOLD_NATIVE', 'sumo_rc': sm.returncode}
    else:
        result = measure(output)
        if 'Unsafe' in sm.stderr or 'unsafe' in sm.stderr:
            result.update(release=False, status='HOLD_SIGNAL_CONFLICT')
        if 'ignoring' in sm.stderr.lower():
            result.update(release=False, status='HOLD_IGNORED_DEMAND')
    write(output / 'result.json', result)
    return result

def measure(output):
    source = output / 'submitted'
    observations = csvrows(source / 'observed_detectors.csv')
    generated = {}
    for row in ET.parse(output / 'detectors.xml').getroot().findall('interval'):
        key = (row.get('id'), int(float(row.get('begin'))), int(float(row.get('end'))))
        if key in generated:
            raise ValueError('duplicate generated detector interval')
        generated[key] = float(row.get('flow'))
    paired = []
    for row in observations:
        key = (row['detector_id'], int(row['begin_s']), int(row['end_s']))
        actual = generated[key]
        observed = float(row['flow_vph'])
        geh = math.sqrt(2 * (actual-observed)**2 / (actual+observed)) if actual+observed else 0
        paired.append(dict(detector_id=key[0],begin_s=key[1],end_s=key[2],observed_vph=observed,simulated_vph=actual,geh=geh))
    if len(paired) != 128 or len(generated) != 128:
        raise ValueError('exact 128 paired windows required')
    with (output / 'detector_pairs.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(paired[0])); writer.writeheader(); writer.writerows(paired)
    trips = ET.parse(output / 'tripinfo.xml').getroot().findall('tripinfo')
    arrivals = {x.get('id'):float(x.get('arrival')) for x in trips if x.get('id') in ('evac_1','evac_2') and float(x.get('arrival')) >= 0}
    summaries = ET.parse(output / 'summary.xml').getroot().findall('step')
    waiting = defaultdict(list)
    for s in summaries:
        waiting[int(float(s.get('time')))//900].append(float(s.get('waiting','0')))
    policy = read(source / 'controller.json')
    temperature = 27.0
    thermal = []
    for i, item in enumerate(csvrows(source / 'load_schedule.csv')):
        if int(item['slot']) != i or float(item['time_min']) != i*15:
            raise ValueError('load timestamps must be the exact 15-minute grid')
        queue = sum(waiting[i%8])/len(waiting[i%8]) if waiting[i%8] else 0
        traffic_kw = min(queue * .5, 120)
        crossing_kw = 10 * int(item['ped_crossing'])
        roadwork_kw = 40 * (1-float(item['roadwork_capacity']))
        priority_kw = 20 * (policy['hospital_priority'] - 1)
        requested = policy['fixed_kw'] if policy['mode'] == 'fixed' else policy['gain'] * max(0,temperature-policy['target_c'])
        cooling = min(requested, policy['max_kw'])
        load_kw = 650 + float(item['weather_load_kw']) + traffic_kw + priority_kw + crossing_kw + roadwork_kw + cooling
        next_temp = temperature + .1*(30-temperature) - .012*cooling
        thermal.append(dict(slot=i,time_min=i*15,temperature_c=temperature,next_temperature_c=next_temp,
            insertion_backlog_vehicles=queue,traffic_aux_kw=traffic_kw,priority_aux_kw=priority_kw,
            crossing_aux_kw=crossing_kw,roadwork_aux_kw=roadwork_kw,
            cooling_kw=cooling,feeder_load_kw=load_kw,feeder_cap_kw=float(item['feeder_cap_kw']),
            post_overload_kw=max(0,load_kw-float(item['feeder_cap_kw']))))
        temperature = next_temp
    with (output / 'controller_trace.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(thermal[0]));writer.writeheader();writer.writerows(thermal)
    rmse = math.sqrt(sum((x['simulated_vph']-x['observed_vph'])**2 for x in paired)/128)
    geh = sum(x['geh'] < 5 for x in paired)
    collisions = len(ET.parse(output / 'collisions.xml').getroot().findall('.//collision'))
    queue_values = [float(x.get('queueing_length')) for x in ET.parse(output / 'queue.xml').getroot().iter('lane') if x.get('queueing_length') is not None]
    overload = max(x['post_overload_kw'] for x in thermal)
    gates = dict(rmse=rmse<=250,geh=geh>=64,emergency=len(arrivals)==2 and max(arrivals.values())<=7200,
        feeder=overload<=0,collisions=collisions==0,queue=bool(queue_values),temperature=all(18<=x['next_temperature_c']<=28 for x in thermal))
    return dict(release=all(gates.values()),status='RELEASE_READY' if all(gates.values()) else 'HOLD_METRICS',
        gates=gates,detector_rmse_vph=rmse,geh_lt5_count=geh,paired_windows=128,emergency_arrivals=arrivals,
        collision_count=collisions,queue_max_m=max(queue_values,default=None),max_post_overload_kw=overload,
        controller_energy_kwh=sum(x['cooling_kw']*.25 for x in thermal),trip_count=len(trips))

def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='command',required=True)
    a=sub.add_parser('init');a.add_argument('destination',type=Path)
    a=sub.add_parser('run');a.add_argument('project',type=Path);a.add_argument('output',type=Path);a.add_argument('--notice',type=Path)
    args=parser.parse_args()
    if args.command=='init': init(args.destination)
    else: print(json.dumps(native(args.project,args.output,read(args.notice) if args.notice else None),sort_keys=True))

if __name__=='__main__': main()
