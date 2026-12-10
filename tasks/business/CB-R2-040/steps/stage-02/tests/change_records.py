"""Check the complete planning delta against trusted state plus declared feedback.

The prior stage snapshot precedes the stage-two human booking. Apply only that
controller's declared date update when reconstructing the solver's starting state.
Never use a solver-written trace or change log as the authoritative prior state.
"""
from datetime import datetime
import math


def check_change_records(change, policy, current, previous):
    checks = []

    def ck(name, passed, detail=None):
        checks.append({'id': name, 'passed': bool(passed), 'detail': detail})

    stage = policy['stage']
    ck('change_record_checkpoint_identity', previous.get('task_id') == 'CB-R2-040')
    changed = change if isinstance(change, list) else change.get('changed') if isinstance(change, dict) else None
    fields = {'notice_id', 'role', 'previous_slot', 'new_slot'}
    shape = isinstance(changed, list) and all(
        isinstance(item, dict) and fields <= set(item)
        and isinstance(item['notice_id'], str) and isinstance(item['role'], str)
        for item in changed
    )
    ck('change_record_shape', shape)
    if not shape:
        return checks
    keys = [item['notice_id'] + ' / ' + item['role'] for item in changed]
    ck('change_record_known_unique', len(keys) == len(set(keys)) and all(k in current for k in keys))
    def integer_number(value):
        return type(value) in (int, float) and math.isfinite(value) and value == int(value)

    ck('change_record_slots_valid', all(
        integer_number(item['previous_slot']) and integer_number(item['new_slot'])
        and 0 <= item['previous_slot'] < policy['horizon']
        and 0 <= item['new_slot'] < policy['horizon']
        and item['previous_slot'] != item['new_slot']
        for item in changed
    ))
    ck('change_record_matches_current', all(
        key in current and item['new_slot'] == current[key]
        for key, item in zip(keys, changed)
    ))
    tasks = previous.get('doctypes', {}).get('Task', [])
    base = datetime.fromisoformat(policy['base_datetime'])
    before = {}
    for task in tasks:
        value = (datetime.fromisoformat(str(task['exp_start_date'])) - base).total_seconds() / 3600
        if not value.is_integer():
            raise ValueError('Nonintegral slot in trusted prior state')
        before[task['subject']] = int(value)
    ck('change_record_checkpoint_tasks', len(tasks) == len(before) and set(before) == set(current))
    # This is the exact, public setup action, not a general interpretation of locks.
    updates = policy.get('controller_start_updates', {})
    ck('change_record_controller_updates', set(updates) <= set(before) and (stage == 2 or not updates))
    before.update(updates)
    ck('change_record_matches_previous', all(
        key in before and item['previous_slot'] == before[key]
        for key, item in zip(keys, changed)
    ))
    expected = {key for key in current if before.get(key) != current[key]}
    ck('change_record_complete_delta', set(keys) == expected,
       {'expected_changes': len(expected), 'reported_changes': len(keys)})
    return checks
