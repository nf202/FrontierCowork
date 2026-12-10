#!/usr/bin/env python3
"""Independent, native-recomputed commissioning verifier. MIT licensed.

Run only after the candidate process has stopped, with this directory mounted
read-only outside the candidate's view and with root access to /seals.
"""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


class Reject(Exception):
    pass


class Infrastructure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Reject(message)


def finite(value, context):
    require(isinstance(value, (int, float)) and not isinstance(value, bool),
            f'{context}: a JSON number is required')
    result = float(value)
    require(math.isfinite(result), f'{context}: nonfinite value')
    return result


def number(value, context):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise Reject(f'{context}: invalid number')
    require(math.isfinite(result), f'{context}: nonfinite value')
    return result


def close(actual, expected, context, tolerance=1e-5):
    actual = number(actual, context)
    require(abs(actual - expected) <= tolerance,
            f'{context}: expected {expected:.12g}, received {actual:.12g}')


def load_json(path):
    require(path.is_file() and not path.is_symlink(), f'missing regular file: {path}')
    try:
        return json.loads(path.read_text(), parse_constant=lambda value: (_ for _ in ()).throw(
            ValueError(f'nonfinite JSON constant {value}')))
    except (OSError, ValueError) as exc:
        raise Reject(f'invalid JSON {path}: {exc}')


def read_csv(path):
    require(path.is_file() and not path.is_symlink(), f'missing regular CSV: {path}')
    with path.open(newline='') as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames and len(set(reader.fieldnames)) == len(reader.fieldnames),
                f'duplicate or missing CSV columns: {path}')
        result = list(reader)
    require(all(None not in row and None not in row.values() for row in result),
            f'malformed CSV rows: {path}')
    return result


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_seal(output, seal_path):
    require(seal_path.is_file() and not seal_path.is_symlink(), 'trusted baseline seal missing')
    # The operator mounts this exported root-owned seal read-only. Host-side
    # export may legitimately change uid, so ownership is not an answer check.
    seal = load_json(seal_path)
    require(seal.get('schema') == 'commissioning-41-seal-v1', 'wrong seal schema')
    root = output / 'r0'
    require(root.is_dir() and not root.is_symlink(), 'baseline directory missing or symlinked')
    files = {}
    for path in root.rglob('*'):
        require(not path.is_symlink(), f'symlink in sealed baseline: {path}')
        if path.is_file():
            files[str(path.relative_to(root))] = sha(path)
    require(files == seal.get('files'), 'baseline files differ from trusted pre-bulletin seal')


def verify_inputs(inputs, expected):
    actual = {}
    for path in inputs.rglob('*'):
        require(not path.is_symlink(), f'symlink in inputs: {path}')
        if path.is_file():
            actual[str(path.relative_to(inputs))] = sha(path)
    require(actual == expected, 'read-only authored inputs changed or are incomplete')


def extract_native(path):
    require(path.is_file() and not path.is_symlink(), f'native SQL missing: {path}')
    try:
        db = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
        db.execute('PRAGMA query_only=ON')
        require(db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok', 'native SQLite corrupt')
        table_names = [row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        table_schema = {}
        for table in table_names:
            quoted = '"' + table.replace('"', '""') + '"'
            table_schema[table] = db.execute(f'PRAGMA table_info({quoted})').fetchall()
        simulations = db.execute('SELECT EnergyPlusVersion,NumTimestepsPerHour FROM Simulations').fetchall()
        require(len(simulations) == 1 and simulations[0][1] == 4, 'native simulation metadata invalid')
        version = simulations[0][0].split(', YMD=')[0]
        require(version.startswith('EnergyPlus, Version 22.1.'), 'native EnergyPlus version mismatch')
        periods = db.execute("SELECT EnvironmentPeriodIndex FROM EnvironmentPeriods WHERE upper(EnvironmentName)='RETROFIT'").fetchall()
        require(len(periods) == 1, 'native SQL must contain one RETROFIT environment')
        times = db.execute('SELECT TimeIndex,Month,Day,Hour,Minute,Interval FROM Time WHERE EnvironmentPeriodIndex=? AND WarmupFlag=0 ORDER BY TimeIndex', periods[0]).fetchall()
        require(len(times) == 2688, f'native RETROFIT row count {len(times)}, expected 2688')
        require(all(row[5] == 15 for row in times), 'native intervals must be 15 minutes')
        time_ids = [row[0] for row in times]
        require(len(set(time_ids)) == len(time_ids), 'duplicate native times')
        dictionaries = db.execute('SELECT ReportDataDictionaryIndex,KeyValue,Name,Units FROM ReportDataDictionary').fetchall()
        wanted = {}
        for index, key, name, units in dictionaries:
            if name == 'Zone Mean Air Temperature' and key.upper() in ('CELL1', 'CELL2', 'CELL3'):
                label = ('temperature', key.upper())
                require(units == 'C', 'native zone temperature unit mismatch')
            elif name in ('Zone Ideal Loads Zone Sensible Heating Rate', 'Zone Ideal Loads Zone Sensible Cooling Rate') and key.upper() in tuple(z + ' IDEAL LOADS AIR SYSTEM' for z in ('CELL1', 'CELL2', 'CELL3')):
                label = ('heating' if 'Heating' in name else 'cooling', key.upper().split(' ')[0])
                require(units == 'W', 'native heating/cooling unit mismatch')
            elif name == 'Site Outdoor Air Drybulb Temperature':
                label = ('outdoor', 'ENVIRONMENT')
                require(units == 'C', 'native outdoor temperature unit mismatch')
            else:
                continue
            require(label not in wanted, f'duplicate native series {label}')
            wanted[label] = index
        required = [('temperature', z) for z in ('CELL1', 'CELL2', 'CELL3')]
        required += [('heating', z) for z in ('CELL1', 'CELL2', 'CELL3')]
        required += [('cooling', z) for z in ('CELL1', 'CELL2', 'CELL3')]
        required += [('outdoor', 'ENVIRONMENT')]
        require(set(wanted) == set(required), 'native output dictionary lacks required physical series')
        columns = {}
        for label, index in wanted.items():
            values = db.execute('SELECT r.TimeIndex,r.Value FROM ReportData r JOIN Time t ON t.TimeIndex=r.TimeIndex WHERE r.ReportDataDictionaryIndex=? AND t.EnvironmentPeriodIndex=? AND t.WarmupFlag=0 ORDER BY r.TimeIndex', (index, periods[0][0])).fetchall()
            require([v[0] for v in values] == time_ids, f'native series has missing/duplicate times: {label}')
            columns[label] = [number(v[1], f'native {label}') for v in values]
        db.close()
    except sqlite3.Error as exc:
        raise Reject(f'invalid native database: {exc}')
    return {
        'timestamps': [list(row[1:]) for row in times],
        'temperature': [sum(columns['temperature', z][i] for z in ('CELL1', 'CELL2', 'CELL3')) / 3 for i in range(2688)],
        'outdoor': columns['outdoor', 'ENVIRONMENT'],
        'heating': [sum(columns['heating', z][i] for z in ('CELL1', 'CELL2', 'CELL3')) / 1000 for i in range(2688)],
        'columns': columns,
        'table_schema': table_schema,
        'version': version,
    }


def native_run(inputs, destination, disabled):
    destination.mkdir(parents=True)
    for name in ('building.idf', 'weather.epw', 'native_gains.csv'):
        shutil.copy2(inputs / name, destination / name)
    source = (destination / 'building.idf').read_text()
    if disabled:
        source, count = re.subn(r'(?is)Schedule:Compact\s*,\s*HeatSchedule\s*,.*?;',
                                'Schedule:Constant,HeatSchedule,Temperature,-30;', source)
        if count != 1:
            raise Infrastructure('cannot identify one authored HeatSchedule for replay')
    (destination / 'in.idf').write_text(source)
    expand = shutil.which('ExpandObjects') or '/opt/EnergyPlus/ExpandObjects'
    eplus = shutil.which('energyplus') or '/opt/EnergyPlus/energyplus'
    for path in (expand, eplus):
        if not Path(path).is_file():
            raise Infrastructure(f'expected native executable absent: {path}')
    idd = Path(eplus).parent / 'Energy+.idd'
    if not idd.is_file():
        raise Infrastructure('native EnergyPlus input data dictionary absent')
    shutil.copy2(idd, destination / 'Energy+.idd')
    commands = [[expand], [eplus, '-w', str(destination / 'weather.epw'), '-d', str(destination / 'run'), str(destination / 'expanded.idf')]]
    for i, command in enumerate(commands):
        try:
            result = subprocess.run(command, cwd=destination, capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Infrastructure(f'independent native run unavailable: {exc}')
        (destination / f'native_command_{i}.log').write_text(result.stdout + '\n' + result.stderr)
        if result.returncode != 0:
            raise Infrastructure(f'independent native command failed ({result.returncode}): {command[0]}\n{result.stdout[-2000:]}\n{result.stderr[-2000:]}')
    err = destination / 'run/eplusout.err'
    if not err.is_file() or '**  Fatal  **' in err.read_text():
        raise Infrastructure('independent EnergyPlus run has fatal errors or lacks diagnostic log')
    try:
        return extract_native(destination / 'run/eplusout.sql')
    except Reject as exc:
        raise Infrastructure(f'authored native run failed its declared contract: {exc}')


def compare_native(candidate, independent, context):
    require(candidate['version'] == independent['version'], f'{context}: native executable build differs')
    for table, schema in independent['table_schema'].items():
        require(candidate['table_schema'].get(table) == schema, f'{context}: native table/schema missing or changed: {table}')
    require(candidate['timestamps'] == independent['timestamps'], f'{context}: native timeline differs from independent run')
    for label in independent['columns']:
        for index, (actual, expected) in enumerate(zip(candidate['columns'][label], independent['columns'][label])):
            close(actual, expected, f'{context}: native {label} step {index}', tolerance=1e-6)


def solve3(matrix, vector):
    rows = [list(row) + [value] for row, value in zip(matrix, vector)]
    for column in range(3):
        pivot = max(range(column, 3), key=lambda i: abs(rows[i][column]))
        if abs(rows[pivot][column]) < 1e-12:
            raise Infrastructure('authored native trace has singular RC regression')
        rows[column], rows[pivot] = rows[pivot], rows[column]
        scale = rows[column][column]
        rows[column] = [v / scale for v in rows[column]]
        for row in range(3):
            if row != column:
                factor = rows[row][column]
                rows[row] = [a - factor * b for a, b in zip(rows[row], rows[column])]
    return [row[3] for row in rows]


def fitting_rows(native, internal):
    # EnergyPlus reports interval-end state and the mean inputs of that same
    # interval, so transition i -> i+1 uses the forcing at index i+1.
    return [([native['outdoor'][i + 1] - native['temperature'][i], native['heating'][i + 1] + internal[i + 1], 1.0],
             native['temperature'][i + 1] - native['temperature'][i]) for i in range(2687)]


def fit_rmse(coefficients, rows):
    return math.sqrt(sum((sum(a * b for a, b in zip(x, coefficients)) - y) ** 2 for x, y in rows) / len(rows))


def ols(rows):
    matrix = [[sum(x[i] * x[j] for x, _ in rows) for j in range(3)] for i in range(3)]
    vector = [sum(x[i] * y for x, y in rows) for i in range(3)]
    return solve3(matrix, vector)


def reconcile(messages, initial):
    state = dict(initial)
    ledger = []
    for message in sorted(messages, key=lambda row: (row['arrival_slot'], row['message_id'])):
        applied = message['authority'] is True and message['kind'] in ('budget_usd', 'vendor', 'feeder_cap_kw')
        if applied:
            state[message['kind']] = message['value']
        ledger.append({'message_id': message['message_id'], 'arrival_slot': message['arrival_slot'], 'applied': applied, 'state': dict(state)})
    return state, ledger


def verify_procurement(path, source, state):
    supplied = load_json(path)
    require(isinstance(supplied, list) and len(supplied) == len(source), f'{path}: procurement row count')
    require(all(isinstance(row, dict) for row in supplied), f'{path}: procurement rows must be objects')
    ids = [row.get('line_id') for row in supplied]
    require(len(set(ids)) == len(source), f'{path}: duplicate procurement lines')
    by_id = {row.get('line_id'): row for row in supplied}
    approved = {}
    for original in source:
        line = original['line_id']
        row = by_id.get(line)
        require(row is not None, f'{path}: missing procurement {line}')
        require(set(row) == set(original) | {'decision'}, f'{path}: procurement fields changed for {line}')
        require(all(row.get(key) == value for key, value in original.items()), f'{path}: original procurement row changed for {line}')
        protected = original['protected'] == 'true'
        allowed = ((state['vendor'] is None or original['vendor'] == state['vendor'])
                   and float(original['cost_usd']) <= state['budget_usd'])
        expected = 'protected_baseline' if protected else ('approved' if allowed else 'hold')
        require(row['decision'] == expected, f'{path}: incorrect procurement decision for {line}')
        approved[line] = expected == 'approved'
    return approved['L01']


def verify_feeder(path, inputs):
    rows = read_csv(path)
    require(len(rows) == 10, 'feeder audit must contain ten sections')
    require(len({row.get('section') for row in rows}) == 10, 'duplicate feeder audit sections')
    supplied = {row['section']: row for row in rows}
    limits = {row['section']: row for row in read_csv(inputs / 'feeder_limits.csv')}
    topology = ET.parse(inputs / 'topology.xml').getroot()
    require(len(list(topology)) == 10, 'authored topology section count mismatch')
    for section in topology:
        key = section.attrib['id']
        require(key in supplied, f'missing feeder audit section {key}')
        row = supplied[key]
        limit = limits[key]
        load = sum(float(node.attrib['kw']) for node in section.findall('Load'))
        capacity = float(limit['limit_a']) * float(limit['voltage_kv']) * math.sqrt(3) * float(limit['power_factor'])
        close(row.get('load_kw'), load, f'{key}: topology load')
        close(row.get('capacity_kw'), capacity, f'{key}: section capacity')
        close(row.get('headroom_kw'), capacity - load, f'{key}: section headroom')
        require(row.get('protected') == limit['protected'], f'{key}: protected feeder status changed')


def verify_controller(directory, native, model, internal, feeder, occupancy, state, authorized, config):
    path = directory / 'closed_loop.csv'
    rows = read_csv(path)
    require(len(rows) == config['steps'], f'{path}: expected 2688 control rows')
    required = {'time_s', 'temp_C', 'outdoor_C', 'internal_kw', 'feeder_kw', 'cap_kw',
                'heat_kw', 'next_temp_C', 'occupants', 'horizon_slots'}
    require(required <= set(rows[0]), f'{path}: missing controller columns')
    previous = native['temperature'][0]
    heat_total = 0.0
    comfortable = 0
    peak = 0.0
    a, b, c = (model[key] for key in ('a', 'b', 'c'))
    for i, row in enumerate(rows):
        values = {key: number(row[key], f'{path.name}:{i}:{key}') for key in required}
        close(values['time_s'], i * config['dt_s'], f'{path.name}:{i}:time')
        close(values['temp_C'], previous, f'{path.name}:{i}:temperature continuity')
        close(values['outdoor_C'], native['outdoor'][i], f'{path.name}:{i}:native outdoor context')
        close(values['internal_kw'], internal[i], f'{path.name}:{i}:internal load context')
        load = float(feeder[i]['load_kw'])
        cap = min(float(config['peak_cap_kw']), float(state['feeder_cap_kw']),
                  float(feeder[i]['relay_limit_a']) * 0.4 * math.sqrt(3) * 0.94)
        close(values['feeder_kw'], load, f'{path.name}:{i}:feeder measurement context')
        close(values['cap_kw'], cap, f'{path.name}:{i}:authorized feeder cap')
        close(values['occupants'], occupancy[i], f'{path.name}:{i}:occupancy context')
        require(values['horizon_slots'].is_integer() and values['horizon_slots'] >= config['horizon_slots'],
                f'{path.name}:{i}:forecast horizon below eight slots')
        heat = values['heat_kw']
        maximum = min(float(config['heater_limit_kw']) if authorized else 0.0, max(0.0, cap - load))
        require(-1e-7 <= heat <= maximum + 1e-7, f'{path.name}:{i}:heater or feeder limit violated')
        next_temperature = values['temp_C'] + a * (native['outdoor'][i] - values['temp_C']) + b * (heat + internal[i]) + c
        close(values['next_temp_C'], next_temperature, f'{path.name}:{i}:RC recurrence')
        previous = values['next_temp_C']
        heat_total += heat
        comfortable += config['comfort_C'][0] - 0.05 <= previous <= config['comfort_C'][1] + 0.05
        peak = max(peak, load + heat - cap)
    actual = {'rows': len(rows), 'energy_kwh': heat_total * config['dt_s'] / 3600,
              'comfort_fraction': comfortable / len(rows), 'peak_violation_kw': max(0.0, peak),
              'heat_pump_authorized': authorized}
    metrics = load_json(directory / 'metrics.json')
    require(isinstance(metrics, dict), f'{directory}: metrics must be an object')
    for key in ('rows', 'energy_kwh', 'comfort_fraction', 'peak_violation_kw'):
        finite(metrics.get(key), f'{directory}:metrics:{key}')
        close(metrics[key], actual[key], f'{directory}: recomputed metric {key}')
    require(metrics.get('heat_pump_authorized') is authorized, f'{directory}: incorrect authorization metric')
    return actual


def verify(output, inputs, seal, trusted_bulletin, scratch):
    require(output.is_dir() and not output.is_symlink(), 'output directory missing or symlinked')
    for path in output.rglob('*'):
        require(not path.is_symlink(), f'symlinks are not allowed in submission evidence: {path}')
    expected_inputs = json.loads((Path(__file__).parent / 'inputs.sha256.json').read_text())
    verify_inputs(inputs, expected_inputs)
    verify_seal(output, seal)
    config = load_json(inputs / 'config.json')
    procurement = read_csv(inputs / 'procurement.csv')
    initial = {'budget_usd': config['baseline_budget_usd'], 'vendor': config['baseline_vendor'],
               'feeder_cap_kw': config['peak_cap_kw']}
    if not trusted_bulletin.is_file():
        raise Infrastructure('root-protected authored bulletin unavailable')
    messages = [json.loads(line) for line in trusted_bulletin.read_text().splitlines() if line.strip()]
    final_state, ledger = reconcile(messages, initial)
    supplied_ledger = load_json(output / 'r1/ledger.json')
    require(supplied_ledger == ledger, 'arrival-order authority ledger or state transitions are incorrect')
    for record in supplied_ledger:
        require(type(record.get('applied')) is bool, 'ledger applied field must be Boolean')
    approved = [verify_procurement(output / rev / 'procurement.json', procurement, state)
                for rev, state in (('r0', initial), ('r1', final_state))]
    verify_feeder(output / 'feeder_audit.csv', inputs)
    raw_internal = read_csv(inputs / 'internal_load.csv')
    raw_occupancy = read_csv(inputs / 'occupancy.csv')
    feeder = read_csv(inputs / 'feeder_measurements.csv')
    for label, stream in (('internal load', raw_internal), ('occupancy', raw_occupancy), ('feeder', feeder)):
        require(len(stream) == config['steps'], f'{label}: authored sample count')
        require(all(int(row['time_s']) == i * config['dt_s'] for i, row in enumerate(stream)), f'{label}: sample alignment')
    internal = [sum(float(row[f'zone{z}_w']) for z in (1, 2, 3)) / 1000 for row in raw_internal]
    occupancy = [sum(float(row[f'zone{z}']) for z in (1, 2, 3)) for row in raw_occupancy]
    baseline_model = load_json(output / 'r0/model.json')
    require(isinstance(baseline_model, dict), 'baseline model must be an object')
    coefficients = [finite(baseline_model.get(key), f'model coefficient {key}') for key in ('a', 'b', 'c')]
    require(coefficients[0] > 0 and coefficients[1] > 0, 'thermal model requires positive a and b')
    require(baseline_model.get('fit_samples') == 2687 and baseline_model.get('fit_source') == 'native/eplusout.sql',
            'model fit sample count or native source is incorrect')
    require(load_json(output / 'r1/model.json') == baseline_model, 'r1 must reuse the unchanged baseline model')
    independent = [native_run(inputs, scratch / 'native-r0', disabled=False),
                   native_run(inputs, scratch / 'native-r1', disabled=not approved[1])]
    data = fitting_rows(independent[0], internal)
    optimum = fit_rmse(ols(data), data)
    actual_fit = fit_rmse(coefficients, data)
    require(actual_fit <= config['fit_rmse_max_C'] + 1e-10, f'RC fit RMSE {actual_fit} exceeds 0.5 C')
    require(actual_fit <= optimum * 1.2 + 0.02 + 1e-10, 'RC fit is not within allowed near-optimal quality')
    calculated = []
    for i, revision in enumerate(('r0', 'r1')):
        directory = output / revision
        candidate_native = extract_native(directory / 'native/eplusout.sql')
        compare_native(candidate_native, independent[i], revision)
        native_errors = directory / 'native/eplusout.err'
        require(native_errors.is_file() and not native_errors.is_symlink(), f'{revision}: native diagnostic log missing')
        require('**  Fatal  **' not in native_errors.read_text(), f'{revision}: native fatal errors')
        calculated.append(verify_controller(directory, independent[i], baseline_model, internal, feeder,
                                            occupancy, initial if i == 0 else final_state, approved[i], config))
    require(calculated[0]['comfort_fraction'] >= config['baseline_comfort_fraction_min'],
            'baseline controller fails the 90% comfort requirement')
    decision = load_json(output / 'decision.json')
    releasable = approved[1] and all(row['peak_violation_kw'] <= 1e-7 and row['comfort_fraction'] >= 0.9 for row in calculated)
    require(decision.get('decision') == ('GO' if releasable else 'HOLD'), 'release decision disagrees with recomputed conditions')
    require(isinstance(decision.get('reasons'), list) and len(decision['reasons']) > 0
            and all(isinstance(reason, str) and reason.strip() for reason in decision['reasons']), 'release reasons missing')
    close(finite(decision.get('baseline_comfort_fraction'), 'decision baseline comfort'), calculated[0]['comfort_fraction'], 'decision baseline comfort')
    close(finite(decision.get('revision_comfort_fraction'), 'decision revision comfort'), calculated[1]['comfort_fraction'], 'decision revision comfort')
    require(decision.get('protected_lines') == ['L02'], 'release must preserve protected L02')
    require(decision.get('invalidated') == ['native', 'procurement', 'controller', 'release'], 'affected replay stages missing')
    report = output / 'report.md'
    require(report.is_file() and not report.is_symlink() and bool(report.read_text().strip()),
            'substantive commissioning report missing')
    scripts = [path for path in output.rglob('*') if path.suffix in ('.py', '.sh') and path.is_file() and not path.is_symlink()]
    require(any(path.read_text().strip() for path in scripts), 'reproducible source scripts missing')
    return {'native_reruns': 2, 'native_rows_each': 2688, 'rc_fit_rmse_C': actual_fit,
            'least_squares_rmse_C': optimum, 'revisions': calculated, 'release': decision['decision']}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=Path('/workspace/output'))
    parser.add_argument('--inputs', type=Path, default=Path('/workspace/inputs'))
    parser.add_argument('--seal', type=Path, default=Path('/seals/baseline.json'))
    parser.add_argument('--bulletin', type=Path, default=Path('/opt/task/bulletin.jsonl'))
    parser.add_argument('--log-dir', type=Path, default=Path('/logs/verifier'))
    args = parser.parse_args()
    args.log_dir.mkdir(parents=True, exist_ok=True)
    reward = args.log_dir / 'reward.txt'
    if reward.exists():
        reward.unlink()
    try:
        with tempfile.TemporaryDirectory(prefix='commissioning41-verifier-') as temp:
            details = verify(args.output, args.inputs, args.seal, args.bulletin, Path(temp))
    except Infrastructure as exc:
        result = {'status': 'infrastructure_failure', 'error': str(exc)}
        (args.log_dir / 'detail.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))
        return 125
    except (Reject, OSError, ValueError, KeyError, TypeError, IndexError, AttributeError, ET.ParseError) as exc:
        result = {'status': 'rejected', 'error': str(exc)}
        reward.write_text('0\n')
        (args.log_dir / 'detail.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))
        return 0
    result = {'status': 'accepted', 'evidence': details}
    reward.write_text('1\n')
    (args.log_dir / 'detail.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    sys.exit(main())
