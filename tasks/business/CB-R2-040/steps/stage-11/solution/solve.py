"""Author reference for the explicitly constructed prospective commission."""
from pathlib import Path
from datetime import datetime, timedelta
from urllib.parse import quote
import csv, hashlib, json, shutil, subprocess, sys, tempfile
from openpyxl import Workbook, load_workbook

sys.path.insert(0, '/workspace')
from client import NativeClient
from optimizer import solve, prefix, cost, DURATION, ROLES

I = Path('/workspace/input'); O = Path('/workspace/output')
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def put(p, data):
    p.write_text(json.dumps(data, indent=2) + '\n')
stage = read(I / 'contingency_phase.json')['stage']
spec = read(I / 'contingency.json'); ids = spec['notices']
epoch = datetime.fromisoformat(spec['branches']['normal']['base_datetime'])
client = NativeClient('/workspace/auth.json', O / 'contingency-api.jsonl')
def docs(kind):
    return client.request('GET', '/api/resource/' + quote(kind) + '?fields=' + quote(json.dumps(['*'])) + '&limit_page_length=500')['data']
def slot(value):
    value = (datetime.fromisoformat(str(value)) - epoch).total_seconds() / 3600
    assert value == int(value)
    return int(value)
def date(value):
    return (epoch + timedelta(hours=value)).isoformat(sep=' ')
tasks = {d['subject']: d for d in docs('Task')}
projects = {d['project_name']: d for d in docs('Project')}
observed = {k: slot(d['exp_start_date']) for k, d in tasks.items()}
received = ['capacity_plan.xlsx', 'planning_changes.json', 'resilience.xlsx', 'decisions.json',
            'resilience_state.json', 'resilience_baseline.json', 'resilience_handoff.md']
bp = O / 'contingency_baseline.json'
if stage == 10:
    assert not bp.exists()
    target = O / 'contingency_archive/received-stage09'; target.mkdir(parents=True)
    for n in received:
        shutil.copy2(O / n, target / n)
    put(bp, {'start_slots': observed, 'task_names': {k: v['name'] for k, v in tasks.items()},
             'project_names': {k: projects['Recall evidence ' + k]['name'] for k in ids},
             'source_sha256': sha(I / 'notices.csv'),
             'received_files_sha256': {n: sha(O / n) for n in received}})
baseline = read(bp); starts = baseline['start_slots']
hindsight = {p: solve(spec, p, starts, False) for p in spec['packages']}
policies = {p: solve(spec, p, starts) for p in spec['packages']} if stage >= 11 else {}
selected = None; commitment = None
if stage >= 12:
    selected = min((p for p, v in policies.items() if v['feasible']),
                   key=lambda p: (spec['packages'][p]['price'], *policies[p]['objective']))
    if stage == 12:
        value = policies[selected]
        commitment = {'selected_package': selected, 'source_sha256': sha(I / 'notices.csv'),
                      'specification_sha256': sha(I / 'contingency.json'), 'baseline_sha256': sha(bp),
                      'package_fee': spec['packages'][selected]['price'], 'objective': value['objective'],
                      'plans': value['plans'], 'prefix': prefix(next(iter(value['plans'].values())), spec['reveal_slot']),
                      'authorized_branch': 'urgent38', 'authority': 'constructed_internal_date_planning_only'}
        put(O / 'commitment.json', commitment)
    else:
        commitment = read(O / 'commitment.json')
        # Preserve the exact previously chosen optimum, including legitimate ties.
        policies = read(O / 'contingency_archive/stage-12/contingency.json')['policies']
        selected = commitment['selected_package']
if stage == 13:
    plan = commitment['plans']['urgent38']
    for k in ids:
        client.request('PUT', '/api/resource/Project/' + quote(projects['Recall evidence ' + k]['name']),
                       {'expected_start_date': date(plan[k + ' / Q'])[:10],
                        'expected_end_date': date(plan[k + ' / C'] + 1)[:10]})
        for r in ROLES:
            key = k + ' / ' + r
            client.request('PUT', '/api/resource/Task/' + quote(tasks[key]['name']),
                           {'exp_start_date': date(plan[key]), 'exp_end_date': date(plan[key] + DURATION[r])})
    w = load_workbook(O / 'capacity_plan.xlsx')
    for row in w['Plan'].iter_rows(min_row=2):
        if row[0].value is None:
            continue
        n = row[0].row; key = row[0].value + ' / ' + row[1].value
        row[4].value = plan[key]; row[6].value = f'=E{n}+F{n}'
    with tempfile.TemporaryDirectory() as temp:
        p = Path(temp) / 'draft.xlsx'; w.save(p)
        subprocess.run(['/usr/bin/python3', '/opt/r50-office/native_calc.py', '--input', str(p),
                        '--output', str(O / 'capacity_plan.xlsx')], check=True, capture_output=True)
    current = {d['subject']: slot(d['exp_start_date']) for d in docs('Task')}
    put(O / 'planning_changes.json', {'stage': 13, 'origin': 'derived_plan', 'changed': [
        {'notice_id': k, 'role': r, 'previous_slot': observed[k + ' / ' + r], 'new_slot': current[k + ' / ' + r]}
        for k in ids for r in ROLES if observed[k + ' / ' + r] != current[k + ' / ' + r]]})
else:
    current = observed
renewal = {p: solve(spec, p, current) for p in spec['packages']} if stage == 14 else None
result = {'stage': stage, 'source_sha256': sha(I / 'notices.csv'),
          'specification_sha256': sha(I / 'contingency.json'), 'baseline_sha256': sha(bp),
          'hindsight': hindsight, 'policies': policies, 'selected_package': selected,
          'executed_branch': 'urgent38' if stage >= 13 else None, 'renewal': renewal}
put(O / 'contingency.json', result)

w = Workbook(); w.remove(w.active)
records = list(csv.DictReader((I / 'notices.csv').open()))
bridge = w.create_sheet('SourceBridge')
bridge.append(['notice_id', 'role', 'native_project', 'native_task', 'source_file', 'source_row', 'source_link'])
for row in records:
    k = row['notice_id']
    for r in ROLES:
        bridge.append([k, r, baseline['project_names'][k], baseline['task_names'][k + ' / ' + r],
                       row['source_file'], row['source_row'], row['LinkToNotice']])
s = w.create_sheet('Baseline'); s.append(['notice_id', 'role', 'start_slot', 'duration_slots', 'end_slot'])
for k in ids:
    for r in ROLES:
        n = s.max_row + 1; s.append([k, r, starts[k + ' / ' + r], DURATION[r], f'=C{n}+D{n}'])
headers = ['package', 'branch', 'notice_id', 'role', 'start_slot', 'duration_slots', 'end_slot',
           'baseline_start_slot', 'changed', 'absolute_shift', 'early_commitment']
def plan_sheet(title, proposals, prior):
    s = w.create_sheet(title); s.append(headers)
    for package, branch, plan in proposals:
        for k in ids:
            for r in ROLES:
                n = s.max_row + 1; key = k + ' / ' + r
                s.append([package, branch, k, r, plan[key], DURATION[r], f'=E{n}+F{n}', prior[key],
                          f'=IF(E{n}=H{n},0,1)', f'=ABS(E{n}-H{n})', f'=IF(E{n}<6,1,0)'])
    return s
hp = plan_sheet('HindsightPlan', [(p, b, v['plan']) for p, branches in hindsight.items()
                               for b, v in branches.items() if v['feasible']], starts)
hs = w.create_sheet('HindsightSummary'); hs.append(['package', 'branch', 'feasible', 'changed_tasks', 'absolute_shift'])
for p, branches in hindsight.items():
    for b, v in branches.items():
        n = hs.max_row + 1
        def total(col):
            return f'=SUMIFS(HindsightPlan!{col}$2:{col}${hp.max_row},HindsightPlan!A$2:A${hp.max_row},A{n},HindsightPlan!B$2:B${hp.max_row},B{n})'
        hs.append([p, b, int(v['feasible']), total('I') if v['feasible'] else None, total('J') if v['feasible'] else None])
def policy_sheets(stem, proposals, prior):
    ps = plan_sheet(stem + 'Plan', [(p, b, plan) for p, v in proposals.items() if v['feasible']
                                  for b, plan in v['plans'].items()], prior)
    ss = w.create_sheet(stem + 'Summary'); ss.append(['package', 'feasible', 'fee', 'worst_changed', 'total_absolute_shift'])
    for p, v in proposals.items():
        n = ss.max_row + 1
        sums = [f'SUMIFS({stem}Plan!I$2:I${ps.max_row},{stem}Plan!A$2:A${ps.max_row},A{n},{stem}Plan!B$2:B${ps.max_row},"{b}")' for b in spec['branches']]
        ss.append([p, int(v['feasible']), spec['packages'][p]['price'], '=MAX(' + ','.join(sums) + ')' if v['feasible'] else None,
                   f'=SUMIF({stem}Plan!A$2:A${ps.max_row},A{n},{stem}Plan!J$2:J${ps.max_row})' if v['feasible'] else None])
if stage >= 11:
    policy_sheets('Policy', policies, starts)
if stage >= 13:
    s = w.create_sheet('Implemented'); s.append(['notice_id', 'role', 'start_slot', 'duration_slots', 'end_slot', 'baseline_start_slot', 'changed', 'absolute_shift'])
    for k in ids:
        for r in ROLES:
            n = s.max_row + 1; key = k + ' / ' + r
            s.append([k, r, current[key], DURATION[r], f'=C{n}+D{n}', starts[key], f'=IF(C{n}=F{n},0,1)', f'=ABS(C{n}-F{n})'])
if stage == 14:
    policy_sheets('Renewal', renewal, current)
review = w.create_sheet('Review'); old = load_workbook(O / 'capacity_plan.xlsx')
for row in old['Review']:
    for cell in row:
        if cell.value is not None:
            review[cell.coordinate] = cell.value
with tempfile.TemporaryDirectory() as temp:
    p = Path(temp) / 'draft.xlsx'; w.save(p)
    subprocess.run(['/usr/bin/python3', '/opt/r50-office/native_calc.py', '--input', str(p),
                    '--output', str(O / 'contingency.xlsx')], check=True, capture_output=True)
put(O / 'contingency_state.json', {'stage': stage, 'source_sha256': sha(I / 'notices.csv'),
    'specification_sha256': sha(I / 'contingency.json'), 'baseline_sha256': sha(bp),
    'current_workbook_sha256': sha(O / 'contingency.xlsx'),
    'commitment_sha256': sha(O / 'commitment.json') if stage >= 12 else None,
    'selected_package': selected, 'executed_branch': result['executed_branch'], 'renewal_executed': False})
text = ['Four genuine FSA notices remain distinct evidence. Capacity, fees, priorities and planning authority are constructed. No local inventory, actual payment, completed review or notification is certified.',
        'The baseline records the received stage9 native Task dates, not the unexecuted restoration proposal. Earlier source files, human notes, native identities and approved history remain preserved.',
        'Hindsight lets each branch choose before slot6 with knowledge of its later deadline; it is a lower-bound comparison, not an implementable common policy.']
if stage >= 11:
    text += ['Without extra capacity, notice36 must use W1–3 to permit its C deadline6, while W3/4/9 are unavailable and notice39 has the W7–9 lock. Each urgent branch then requires its own notice29 or38 W5–7; a single early commitment cannot put both at W5 under capacity1. This is a finite resource/deadline obstruction even though each hindsight branch has a feasible schedule.',
             'Two-slot cover at5/6 permits the two early W reviews together. All-day cover also permits a later W6–8 alongside the protected W7–9 booking. Their movement objectives differ; a lower movement objective does not authorize spending a higher fee.',
             '| Package | Fee | Shared feasible | Worst changed | Sum absolute shift |', '|---|---:|---|---:|---:|']
    for p, v in policies.items():
        text.append(f"| {p} | {spec['packages'][p]['price']} | {v['feasible']} | {v['objective'][0] if v['feasible'] else '—'} | {v['objective'][1] if v['feasible'] else '—'} |")
if stage >= 12:
    text += [f'The fee-first choice is {selected}. Its exact common prefix and three branch plans are sealed in commitment.json. The preauthorization covers only urgent38 date planning; it grants no task completion or payment authority.']
if stage >= 13:
    text += ['The actual original ERPNext Task and Project dates were read back and matched to the exact stage12 urgent38 plan. Every actual changed start appears in planning_changes.json; source descriptions, dependencies, native identities and the human W7–9 lock remain.']
if stage == 14:
    text += ['Renewal policies use the now implemented dates as their reference. They are unexecuted: the stage11 objectives keep the original stage9 baseline and remain historical facts. Differences below arise from the reference baseline, not changed FSA facts.',
             '| Task | Original stage9 slot | Current implemented slot |', '|---|---:|---:|']
    for k in sorted(starts):
        if starts[k] != current[k]:
            text.append(f'| {k} | {starts[k]} | {current[k]} |')
    for p, v in renewal.items():
        text.append(f"Renewal {p}: feasible={v['feasible']}, objective={v['objective']}; original objective={policies[p]['objective']}. No renewal plan was applied.")
(O / 'contingency_handoff.md').write_text('\n\n'.join(text) + '\n')
archive = O / 'contingency_archive' / f'stage-{stage:02}'; archive.mkdir(parents=True, exist_ok=True)
names = ['contingency.xlsx', 'contingency.json', 'contingency_state.json', 'contingency_handoff.md', 'contingency_baseline.json']
if stage >= 12:
    names.append('commitment.json')
if stage == 13:
    names += ['capacity_plan.xlsx', 'planning_changes.json']
for n in names:
    shutil.copy2(O / n, archive / n)
print(json.dumps({'stage': stage, 'selected_package': selected, 'executed_branch': result['executed_branch']}))
