"""Portable independent scope reference. Reads public materials only."""
from pathlib import Path
import argparse
import csv
import json


def derive(task):
    result = {}
    for step in sorted((task / 'steps').iterdir()):
        inputs = step / 'workdir'
        request = json.loads((inputs / 'scope_request.json').read_text())
        governance = json.loads((inputs / 'governance.json').read_text())
        records = json.loads((inputs / 'decision_register.json').read_text())['records']
        with (inputs / 'spend.csv').open() as stream:
            source = list(csv.DictReader(stream))
        delegations = {row['id']: row for row in governance['delegations']}
        valid, rejected = [], {}
        mapping = request['kind'] == 'mapping'
        for row in records:
            delegation = delegations.get(row['delegation'], {})
            reasons = []
            if row['status'] != 'approved':
                reasons.append('not_approved')
            if row['purpose'] != request['purpose']:
                reasons.append('wrong_purpose')
            if not row['effective_from'] <= request['as_of'] <= row['effective_until']:
                reasons.append('not_effective')
            if delegation.get('signer') != row['signer'] or not (
                delegation.get('from', '9999') <= row['signed_on'] <= delegation.get('until', '0000')
            ):
                reasons.append('signature_authority')
            if row['action'] not in delegation.get('actions', []):
                reasons.append('action_not_delegated')
            if mapping and row['action'] == 'confirm_relation' and (
                '*' not in delegation.get('cost_centres', [])
                and row['cost_centre'] not in delegation.get('cost_centres', [])
            ):
                reasons.append('outside_delegated_cost_centre')
            if reasons:
                rejected[row['id']] = reasons
            else:
                valid.append(row)
        withdrawn = {row['target'] for row in valid if row['action'] == 'withdraw'}
        active = [row for row in valid if row['id'] not in withdrawn and row['action'] != 'withdraw']
        decisions = {}
        if mapping:
            pairs = {(row['cost_centre'], row['service_area']) for row in source}
            for centre, service in sorted(pairs):
                matching = [row for row in active if row['action'] == 'confirm_relation'
                            and row.get('cost_centre') == centre and row.get('service_area') == service]
                key = json.dumps([centre, service], ensure_ascii=False, separators=(',', ':'))
                decisions[key] = {
                    'action': 'analysis_draft' if matching else 'retain_unresolved',
                    'supporting_records': [row['id'] for row in matching],
                }
        else:
            for row in source:
                family = governance['expense_families'].get(row['expense_type'], 'other')
                matching = [rule for rule in active if all(
                    '*' in rule[field] or value in rule[field]
                    for field, value in [('services', row['service_area']),
                                         ('families', family), ('aliases', row['supplier_alias'])]
                ) and ('expense' not in rule or rule['expense'] == row['expense_type'])]
                included = any(rule['action'] == 'include' for rule in matching)
                excluded = any(rule['action'] == 'exclude' for rule in matching)
                decisions[row['source_id'] + ':' + row['source_record']] = {
                    'action': 'include' if included and not excluded else 'exclude',
                    'supporting_records': [rule['id'] for rule in matching],
                }
        result[step.name] = {
            'request_id': request['id'], 'as_of': request['as_of'], 'kind': request['kind'],
            'governance_id': governance['id'], 'withdrawn': sorted(withdrawn),
            'rejected_records': rejected, 'decisions': decisions,
        }
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    arguments = parser.parse_args()
    arguments.output.write_text(json.dumps(derive(arguments.task), ensure_ascii=False, indent=2))
