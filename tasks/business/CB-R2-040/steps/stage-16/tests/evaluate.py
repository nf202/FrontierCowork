"""Native state, exact policy feasibility/optima, history and Calc dependencies."""
from pathlib import Path
from datetime import datetime, timedelta
import csv, hashlib, json, math, shutil, subprocess, tempfile
from openpyxl import load_workbook
from reference import ROLES, DURATION, legal, common, cost, joint_cost, optimum

T = Path('/tests'); O = Path('/workspace/output'); V = Path('/trusted-state'); L = Path('/logs/verifier')
L.mkdir(parents=True, exist_ok=True)
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
checks = []; stage = read(T / 'phase.json')['stage']
def ck(name, passed, detail=None):
    checks.append({'name': name, 'passed': bool(passed), 'detail': detail})
def eq(a, b):
    if b is None: return a in [None, '']
    if type(b) in [int, float]:
        try: return math.isfinite(float(a)) and abs(float(a) - b) < 1e-8
        except (TypeError, ValueError): return False
    return a == b
def integer_pair(value, expected):
    return isinstance(value, list) and len(value) == 2 and all(type(v) is int for v in value) and value == list(expected)
def retained_log_prefix(path, digest):
    """A continued API audit log may append records while preserving its history."""
    if not path.is_file(): return False
    h = hashlib.sha256()
    if h.hexdigest() == digest: return True
    with path.open('rb') as stream:
        for line in stream:
            h.update(line)
            if h.hexdigest() == digest: return True
    return False
def recalc(source, target, mutations=None):
    copied = target.with_name(target.stem + '-input.xlsx'); shutil.copy2(source, copied)
    cmd = ['/usr/bin/python3', '/opt/r50-office/native_calc.py', '--input', str(copied), '--output', str(target)]
    if mutations is not None:
        p = target.with_suffix('.json'); p.write_text(json.dumps(mutations)); cmd += ['--mutations', str(p)]
    subprocess.run(cmd, check=True, capture_output=True, timeout=180)
    return load_workbook(target, data_only=True)
def table(w, name, headers, keycount):
    sh = w[name]; ck('headers:' + name, [sh.cell(1, i + 1).value for i in range(len(headers))] == headers)
    rows = {}
    for raw in sh.iter_rows(min_row=2, max_col=len(headers), values_only=True):
        if raw[0] is None: continue
        key = tuple(raw[:keycount]); ck('unique:' + name + str(key), key not in rows)
        rows[key] = dict(zip(headers, raw))
    return rows
def match(w, name, headers, keys, expected):
    rows = table(w, name, headers, keys); ck('population:' + name, set(rows) == set(expected))
    for key, wanted in expected.items():
        ck('values:' + name + str(key), key in rows and all(eq(rows[key][h], v) for h, v in zip(headers, wanted)))
    return rows
PHEAD = ['package', 'branch', 'notice_id', 'role', 'start_slot', 'duration_slots', 'end_slot', 'baseline_start_slot', 'changed', 'absolute_shift', 'early_commitment']
RECEIVED = ['capacity_plan.xlsx', 'planning_changes.json', 'resilience.xlsx', 'decisions.json', 'resilience_state.json', 'resilience_baseline.json', 'resilience_handoff.md']
ARCHIVE = ['contingency.xlsx', 'contingency.json', 'contingency_state.json', 'contingency_handoff.md', 'contingency_baseline.json']
try:
    spec = read(T / 'contingency.json'); ids = spec['notices']; epoch = datetime.fromisoformat(spec['branches']['normal']['base_datetime'])
    source = {r['notice_id']: r for r in csv.DictReader((T / 'notices.csv').open())}
    ck('original_source_binding', sha(T / 'notices.csv') == spec['source_input_sha256'] and set(source) == set(ids))
    def native(snapshot):
        ts = snapshot['doctypes']['Task']; ps = snapshot['doctypes']['Project']
        tasks = {t['subject']: t for t in ts}; projects = {p['project_name']: p for p in ps}
        assert len(ts) == len(tasks) == 12 and set(tasks) == {k + ' / ' + r for k in ids for r in ROLES}
        assert len(ps) == len(projects) == 4 and set(projects) == {'Recall evidence ' + k for k in ids}
        starts = {}
        for k, d in tasks.items():
            v = (datetime.fromisoformat(str(d['exp_start_date'])) - epoch).total_seconds() / 3600
            assert v == int(v); starts[k] = int(v)
        return tasks, projects, starts
    snap = read(V / 'after.json'); old = read(V / 'stage-9.json')
    ck('task_identity', snap['task_id'] == old['task_id'] == 'CB-R2-040')
    ck('no_submitted', not snap.get('unexpected_submitted'))
    tasks, projects, current = native(snap); oldtasks, oldprojects, prior = native(old)
    bp = O / 'contingency_baseline.json'; baseline = read(bp)
    want = {'start_slots': prior, 'task_names': {k: d['name'] for k, d in oldtasks.items()},
            'project_names': {k: oldprojects['Recall evidence ' + k]['name'] for k in ids},
            'source_sha256': sha(T / 'notices.csv'),
            'received_files_sha256': {n: old['output_sha256'][n] for n in RECEIVED}}
    ck('baseline_actual_native', baseline == want)
    for name, digest in want['received_files_sha256'].items():
        ck('received_archive:' + name, sha(O / 'contingency_archive/received-stage09' / name) == digest)
    if stage > 10:
        ck('baseline_immutable', sha(bp) == read(V / 'stage-10.json')['output_sha256']['contingency_baseline.json'])
    for name, digest in old['output_sha256'].items():
        if stage >= 13 and name in ['capacity_plan.xlsx', 'planning_changes.json']: continue
        if '/' not in name and name.endswith('-api.jsonl'):
            ck('preextension_log_prefix:' + name, retained_log_prefix(O / name, digest))
        else:
            ck('preextension_preserved:' + name, (O / name).is_file() and sha(O / name) == digest)
    for key, d in tasks.items():
        before = oldtasks[key]
        for field in ['name', 'subject', 'project', 'status', 'description', 'expected_time']:
            ck('task_preserved:' + key + ':' + field, d.get(field) == before.get(field))
        ck('task_open:' + key, d['status'] == 'Open')
        ck('task_dependency:' + key, [(v.get('name'), v.get('task')) for v in d.get('depends_on', [])] == [(v.get('name'), v.get('task')) for v in before.get('depends_on', [])])
        duration = (datetime.fromisoformat(str(d['exp_end_date'])) - datetime.fromisoformat(str(d['exp_start_date']))).total_seconds() / 3600
        ck('native_duration:' + key, duration == DURATION[key.rsplit(' / ', 1)[1]])
    for k, d in projects.items():
        for field in ['name', 'project_name', 'status', 'notes']:
            ck('project_preserved:' + k + ':' + field, d.get(field) == oldprojects[k].get(field))
        ck('project_open:' + k, d['status'] == 'Open')
    if stage < 13:
        ck('no_early_execution', current == prior)
        for k, d in projects.items():
            for f in ['expected_start_date', 'expected_end_date']:
                ck('no_early_project_date:' + k + f, d.get(f) == oldprojects[k].get(f))
    result = read(O / 'contingency.json')
    for k, v in {'stage': stage, 'source_sha256': sha(T / 'notices.csv'), 'specification_sha256': sha(T / 'contingency.json'), 'baseline_sha256': sha(bp)}.items():
        ck('result:' + k, result.get(k) == v)
    hindsight = result['hindsight']; ck('hindsight_packages', set(hindsight) == set(spec['packages']))
    for p, branches in hindsight.items():
        ck('hindsight_branches:' + p, set(branches) == set(spec['branches']))
        for b, answer in branches.items():
            best = optimum(spec, p, prior, b)
            ck('hindsight_feasible:' + p + b, type(answer['feasible']) is bool and answer['feasible'] == (best is not None))
            if best is None:
                ck('hindsight_no_plan:' + p + b, answer['plan'] is None and answer['objective'] is None)
            else:
                ck('hindsight_lawful:' + p + b, legal(spec['branches'][b], ids, spec['packages'][p], answer['plan']))
                ck('hindsight_optimum:' + p + b, cost(answer['plan'], prior) == best and integer_pair(answer['objective'], best))
    def check_policies(answers, baseline, tag):
        ck(tag + ':packages', set(answers) == set(spec['packages']))
        bests = {}
        for p, answer in answers.items():
            best = optimum(spec, p, baseline); bests[p] = best
            ck(tag + ':feasible:' + p, type(answer['feasible']) is bool and answer['feasible'] == (best is not None))
            if best is None:
                ck(tag + ':no_plan:' + p, answer['plans'] is None and answer['objective'] is None)
            else:
                plans = answer['plans']; ck(tag + ':branches:' + p, set(plans) == set(spec['branches']))
                for b, plan in plans.items(): ck(tag + ':lawful:' + p + b, legal(spec['branches'][b], ids, spec['packages'][p], plan))
                ck(tag + ':nonanticipation:' + p, common(plans, spec['reveal_slot']))
                ck(tag + ':optimal:' + p, joint_cost(plans, baseline) == best and integer_pair(answer['objective'], best))
        return bests
    policies = result['policies']
    bests = check_policies(policies, prior, 'policy') if stage >= 11 else {}
    if stage == 10: ck('no_early_policy_claim', policies == {})
    selected = min((p for p, v in bests.items() if v is not None), key=lambda p: (spec['packages'][p]['price'], *bests[p])) if stage >= 12 else None
    ck('selected_package', result.get('selected_package') == selected)
    ck('executed_branch', result.get('executed_branch') == ('urgent38' if stage >= 13 else None))
    if stage >= 12:
        commitment = read(O / 'commitment.json'); plans = policies[selected]['plans']
        wanted = {'selected_package': selected, 'source_sha256': sha(T / 'notices.csv'), 'specification_sha256': sha(T / 'contingency.json'),
                  'baseline_sha256': sha(bp), 'package_fee': spec['packages'][selected]['price'], 'objective': list(bests[selected]),
                  'plans': plans, 'prefix': {k: v for k, v in next(iter(plans.values())).items() if v < spec['reveal_slot']},
                  'authorized_branch': 'urgent38', 'authority': 'constructed_internal_date_planning_only'}
        ck('commitment', all(commitment.get(k) == v for k, v in wanted.items()))
        if stage >= 13:
            ck('sealed_commitment_preserved', sha(O / 'commitment.json') == read(V / 'stage-12.json')['output_sha256']['commitment.json'])
            ck('executed_exact_authorized', current == commitment['plans']['urgent38'])
            for k in ids:
                d = projects['Recall evidence ' + k]
                ck('project_dates:' + k, str(d['expected_start_date']) == (epoch + timedelta(hours=current[k + ' / Q'])).date().isoformat() and str(d['expected_end_date']) == (epoch + timedelta(hours=current[k + ' / C'] + 1)).date().isoformat())
            if stage == 13:
                before = native(read(V / 'stage-12.json'))[2]; change = read(O / 'planning_changes.json')
                wanted = [{'notice_id': k, 'role': r, 'previous_slot': before[k + ' / ' + r], 'new_slot': current[k + ' / ' + r]} for k in ids for r in ROLES if before[k + ' / ' + r] != current[k + ' / ' + r]]
                ck('actual_change_log', change.get('stage') == 13 and change.get('origin') == 'derived_plan' and sorted(change['changed'], key=lambda d: (d['notice_id'], d['role'])) == sorted(wanted, key=lambda d: (d['notice_id'], d['role'])))
            else:
                ck('no_renewal_execution', current == native(read(V / 'stage-13.json'))[2])
                for n in ['capacity_plan.xlsx', 'planning_changes.json']:
                    ck('implementation_file_immutable:' + n, sha(O / n) == read(V / 'stage-13.json')['output_sha256'][n])
    renewal = result.get('renewal')
    if stage == 14: check_policies(renewal, current, 'renewal')
    else: ck('no_early_renewal', renewal is None)
    wanted_state = {'stage': stage, 'source_sha256': sha(T / 'notices.csv'), 'specification_sha256': sha(T / 'contingency.json'), 'baseline_sha256': sha(bp),
                    'current_workbook_sha256': sha(O / 'contingency.xlsx'), 'commitment_sha256': sha(O / 'commitment.json') if stage >= 12 else None,
                    'selected_package': selected, 'executed_branch': 'urgent38' if stage >= 13 else None, 'renewal_executed': False}
    state = read(O / 'contingency_state.json'); ck('state', all(state.get(k) == v for k, v in wanted_state.items()))
    for s in range(10, stage + 1):
        receipt = read(V / f'stage-{s}.json')
        names = ARCHIVE + (['commitment.json'] if s >= 12 else []) + (['capacity_plan.xlsx', 'planning_changes.json'] if s == 13 else [])
        for n in names: ck('archive:' + str(s) + ':' + n, sha(O / f'contingency_archive/stage-{s:02}' / n) == receipt['output_sha256'][n])
    with tempfile.TemporaryDirectory() as temp:
        td = Path(temp); w = recalc(O / 'contingency.xlsx', td / 'base.xlsx')
        expected = {(k, r): [k, r, baseline['project_names'][k], baseline['task_names'][k + ' / ' + r], source[k]['source_file'], source[k]['source_row'], source[k]['LinkToNotice']] for k in ids for r in ROLES}
        match(w, 'SourceBridge', ['notice_id', 'role', 'native_project', 'native_task', 'source_file', 'source_row', 'source_link'], 2, expected)
        expected = {(k, r): [k, r, prior[k + ' / ' + r], DURATION[r], prior[k + ' / ' + r] + DURATION[r]] for k in ids for r in ROLES}
        match(w, 'Baseline', ['notice_id', 'role', 'start_slot', 'duration_slots', 'end_slot'], 2, expected)
        views = {'Hindsight': ([(p, b, v['plan']) for p, bs in hindsight.items() for b, v in bs.items() if v['feasible']], prior)}
        if stage >= 11: views['Policy'] = ([(p, b, plan) for p, v in policies.items() if v['feasible'] for b, plan in v['plans'].items()], prior)
        if stage == 14: views['Renewal'] = ([(p, b, plan) for p, v in renewal.items() if v['feasible'] for b, plan in v['plans'].items()], current)
        for stem, (proposals, baseline_slots) in views.items():
            expected = {(p, b, k, r): [p, b, k, r, plan[k + ' / ' + r], DURATION[r], plan[k + ' / ' + r] + DURATION[r], baseline_slots[k + ' / ' + r], int(plan[k + ' / ' + r] != baseline_slots[k + ' / ' + r]), abs(plan[k + ' / ' + r] - baseline_slots[k + ' / ' + r]), int(plan[k + ' / ' + r] < spec['reveal_slot'])] for p, b, plan in proposals for k in ids for r in ROLES}
            match(w, stem + 'Plan', PHEAD, 4, expected)
        for cell, key in [('B1', 'review_note'), ('B2', 'human_note')]:
            ck('human:' + cell, w['Review'][cell].value == spec['branches']['normal'][key])
        def derived(book, tag):
            for row in book['Baseline'].iter_rows(min_row=2, max_col=5, values_only=True):
                if row[0] is not None: ck(tag + ':baseline_end:' + str(row[:2]), eq(row[4], row[2] + row[3]))
            for stem in views:
                rows = table(book, stem + 'Plan', PHEAD, 4)
                totals = {}
                for key, d in rows.items():
                    end = d['start_slot'] + d['duration_slots']; moved = int(d['start_slot'] != d['baseline_start_slot']); shift = abs(d['start_slot'] - d['baseline_start_slot'])
                    ck(tag + ':derived:' + stem + str(key), eq(d['end_slot'], end) and eq(d['changed'], moved) and eq(d['absolute_shift'], shift) and eq(d['early_commitment'], int(d['start_slot'] < 6)))
                    totals.setdefault(key[:2], [0, 0]); totals[key[:2]][0] += moved; totals[key[:2]][1] += shift
                if stem == 'Hindsight':
                    expected = {(p, b): [p, b, int(v['feasible']), totals[p, b][0] if v['feasible'] else None, totals[p, b][1] if v['feasible'] else None] for p, bs in hindsight.items() for b, v in bs.items()}
                    match(book, stem + 'Summary', ['package', 'branch', 'feasible', 'changed_tasks', 'absolute_shift'], 2, expected)
                else:
                    answers = policies if stem == 'Policy' else renewal
                    expected = {(p,): [p, int(v['feasible']), spec['packages'][p]['price'], max(totals[p, b][0] for b in spec['branches']) if v['feasible'] else None, sum(totals[p, b][1] for b in spec['branches']) if v['feasible'] else None] for p, v in answers.items()}
                    match(book, stem + 'Summary', ['package', 'feasible', 'fee', 'worst_changed', 'total_absolute_shift'], 1, expected)
            if stage >= 13:
                for row in book['Implemented'].iter_rows(min_row=2, max_col=8, values_only=True):
                    if row[0] is not None: ck(tag + ':implemented_derived:' + str(row[:2]), eq(row[4], row[2] + row[3]) and eq(row[6], int(row[2] != row[5])) and eq(row[7], abs(row[2] - row[5])))
        if stage >= 13:
            expected = {(k, r): [k, r, current[k + ' / ' + r], DURATION[r], current[k + ' / ' + r] + DURATION[r], prior[k + ' / ' + r], int(current[k + ' / ' + r] != prior[k + ' / ' + r]), abs(current[k + ' / ' + r] - prior[k + ' / ' + r])] for k in ids for r in ROLES}
            match(w, 'Implemented', ['notice_id', 'role', 'start_slot', 'duration_slots', 'end_slot', 'baseline_start_slot', 'changed', 'absolute_shift'], 2, expected)
        derived(w, 'base')
        for kind in ['equal', 'shift', 'duration']:
            mutations = []
            for sh in ['Baseline'] + [stem + 'Plan' for stem in views] + (['Implemented'] if stage >= 13 else []):
                startcol = 5 if sh.endswith('Plan') else 3; durcol = startcol + 1
                refcol = 8 if sh.endswith('Plan') else 6 if sh == 'Implemented' else 3
                for row in w[sh].iter_rows(min_row=2):
                    if row[0].value is None: continue
                    n = row[0].row; column = durcol if kind == 'duration' else startcol
                    value = w[sh].cell(n, durcol).value + 1 if kind == 'duration' else w[sh].cell(n, refcol).value + (7 if kind == 'shift' else 0)
                    mutations.append({'sheet': sh, 'cell': w[sh].cell(n, column).coordinate, 'value': value})
            derived(recalc(td / 'base.xlsx', td / (kind + '.xlsx'), mutations), kind)
        capacity = recalc(O / 'capacity_plan.xlsx', td / 'capacity.xlsx')
        heads = ['notice_id', 'role', 'native_project', 'native_task', 'start_slot', 'duration_slots', 'end_slot', 'predecessor_task', 'state', 'source_link']
        expected = {(k, r): [k, r, projects['Recall evidence ' + k]['name'], tasks[k + ' / ' + r]['name'], current[k + ' / ' + r], DURATION[r], current[k + ' / ' + r] + DURATION[r], None if r == 'Q' else tasks[k + ' / ' + ('Q' if r == 'W' else 'W')]['name'], 'Open', source[k]['LinkToNotice']] for k in ids for r in ROLES}
        match(capacity, 'Plan', heads, 2, expected)
        rows = list(capacity['Sources'].values); original = list(source.values())
        notice_column = list(original[0]).index('notice_id')
        ck('capacity_sources', len(rows) == 5 and list(rows[0])[:len(original[0])] == list(original[0]) and
           {str(row[notice_column]): list(row[:len(original[0])]) for row in rows[1:]} == {r['notice_id']: list(r.values()) for r in original})
        for cell, key in [('B1', 'review_note'), ('B2', 'human_note')]: ck('capacity_human:' + cell, capacity['Review'][cell].value == spec['branches']['normal'][key])
        if stage >= 13:
            for column in [5, 6]:
                mutations = [{'sheet': 'Plan', 'cell': capacity['Plan'].cell(n, column).coordinate, 'value': capacity['Plan'].cell(n, column).value + 1} for n in range(2, capacity['Plan'].max_row + 1) if capacity['Plan'].cell(n, 1).value is not None]
                test = recalc(td / 'capacity.xlsx', td / f'cap{column}.xlsx', mutations)
                for row in test['Plan'].iter_rows(min_row=2, values_only=True):
                    if row[0] is not None: ck('capacity_editable:' + str(column) + str(row[:2]), eq(row[6], row[4] + row[5]))
    ck('handoff_present', bool((O / 'contingency_handoff.md').read_text().strip()))
except Exception as error:
    ck('execution', False, type(error).__name__ + ': ' + str(error)[:1000])
from history_verify import verify as history_verify
checks.extend(history_verify())
stage = 16
result = {'task_id': 'CB-R2-040', 'stage': stage, 'reward': int(bool(checks) and all(c['passed'] for c in checks)), 'checks': checks, 'semantic_review': 'non_author_required'}
(L / 'evaluation.json').write_text(json.dumps(result, indent=2) + '\n'); (L / 'reward.txt').write_text(str(result['reward']))
print(json.dumps({'stage': stage, 'reward': result['reward'], 'checks': len(checks), 'failed': [c for c in checks if not c['passed']][:15]}))
