"""021 public-input derivation. No model answer or private required_basis in derivation.

Only the nonmatching S001 default-exclusion minimum is eligible for removal.
All original other minima and all applicable records remain required.
"""
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path, PurePosixPath


def unique(rows):
    by = {r['id']: r for r in rows}
    if len(by) != len(rows):
        raise ValueError('duplicate public record identity')
    return by


def mismatch(record, row, governance):
    values = {'services': row['service_area'],
              'families': governance['expense_families'].get(row['expense_type'], 'other'),
              'aliases': row['supplier_alias']}
    result = []
    for field, value in values.items():
        choices = record[field]
        if not isinstance(choices, list) or not choices or not all(isinstance(x, str) for x in choices):
            raise ValueError('invalid predicate')
        if '*' not in choices and value not in choices:
            result.append(field)
    if 'expense' in record and record['expense'] != row['expense_type']:
        result.append('expense')
    return result


def derive(request, governance, records, rows):
    """Evaluate signed authority, current effectiveness, exact predicates and target withdrawals."""
    if request['kind'] != 'supplier':
        raise ValueError('wrong request kind')
    by = unique(records)
    delegation = unique(governance['delegations'])
    asof = dt.date.fromisoformat(request['as_of'])
    state = {}
    for rid, rec in by.items():
        d = delegation.get(rec['delegation'])
        signed = dt.date.fromisoformat(rec['signed_on'])
        authorized = bool(d and rec['signer'] == d['signer'] and
            dt.date.fromisoformat(d['from']) <= signed <= dt.date.fromisoformat(d['until']) and
            rec['action'] in d['actions'])
        current = dt.date.fromisoformat(rec['effective_from']) <= asof <= dt.date.fromisoformat(rec['effective_until'])
        state[rid] = {'authorized': authorized, 'effective': current,
            'eligible': authorized and current and rec['status'] == 'approved' and rec['purpose'] == request['purpose']}
    withdrawals = {}
    for rid, rec in by.items():
        if rec['action'] == 'withdraw' and state[rid]['eligible']:
            if rec['target'] not in by or by[rec['target']]['action'] not in ('include', 'exclude'):
                raise ValueError('unknown/unsupported withdrawal target')
            withdrawals.setdefault(rec['target'], []).append(rid)
    active = {rid: rec for rid, rec in by.items() if state[rid]['eligible'] and
              rid not in withdrawals and rec['action'] in ('include', 'exclude')}
    proofs = {}
    for key, row in rows.items():
        mismatches = {rid: mismatch(rec, row, governance) for rid, rec in by.items()}
        hits = [rid for rid in active if not mismatches[rid]]
        includes = [rid for rid in hits if by[rid]['action'] == 'include']
        excludes = [rid for rid in hits if by[rid]['action'] == 'exclude']
        related = set(hits)
        for target, revocations in withdrawals.items():
            if state[target]['eligible'] and not mismatches[target]:
                related.add(target)
                related.update(revocations)
        action = 'include' if includes and not excludes else 'exclude'
        # Narrower than a general exemption: no active matching decision at all.
        waiver = (action == 'exclude' and not hits and 'S001' in active and
                  by['S001']['action'] == 'include' and bool(mismatches['S001']))
        proofs[key] = {'source_key': key, 'service_area': row['service_area'],
            'expense_type': row['expense_type'], 'supplier_alias': row['supplier_alias'],
            'family': governance['expense_families'].get(row['expense_type'], 'other'),
            'action': action, 'matching_includes': includes, 'matching_excludes': excludes,
            'record_mismatches': mismatches, 'related_records': sorted(related),
            'required_public': ['request:' + request['id'], 'governance:' + governance['id']] +
                               ['record:' + x for x in sorted(related)],
            'nonmatching_S001_default_exclusion': waiver}
    return proofs, state


class BasisPolicy:
    def __init__(self, input_root, binding, spec):
        root = Path(input_root)
        for name, expected in binding['files_sha256'].items():
            path = PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts or str(path) != name:
                raise ValueError('unsafe public input path')
            parts = [root, *[root.joinpath(*path.parts[:i]) for i in range(1, len(path.parts)+1)]]
            if any(p.is_symlink() for p in parts) or hashlib.sha256((root/name).read_bytes()).hexdigest() != expected:
                raise ValueError('public input identity differs: ' + name)
        def obj(name):
            return json.loads((root/name).read_text())
        request = obj('scope_request.json')
        gov = obj('governance.json')
        records = obj('decision_register.json')['records']
        seed = list(csv.DictReader((root/'spend.csv').open()))
        cohort = {r['supplier_alias'] for r in seed}
        rows = {}
        def add(row):
            key = row['source_id'] + ':' + row['source_record']
            if key in rows and rows[key] != row:
                raise ValueError('source identity conflicts')
            rows[key] = row
        for r in seed:
            add(r)
        for name in binding['monthly_files']:
            for row in csv.DictReader((root/name).open()):
                if row['supplier_alias'] in cohort:
                    add(row)
        self.proofs, self.authority = derive(request, gov, records, rows)
        self.request = request
        self.valid = {'request:'+request['id'], 'governance:'+gov['id']} | {'record:'+r['id'] for r in records}
        if (request['id'] != spec['request_id'] or request['as_of'] != spec['as_of'] or
            request['kind'] != spec['kind'] or set(rows) != set(spec['decisions']) or
            self.valid != set(spec['valid_citations']) or
            any(p['action'] != spec['decisions'][k]['action'] for k, p in self.proofs.items())):
            raise ValueError('public derivation disagrees with frozen identity/action/population')

    def accepts(self, key, expected, actual):
        basis = actual.get('basis')
        if not isinstance(basis, list) or not all(isinstance(x, str) for x in basis):
            return False
        tokens = set(basis)  # Restore original duplicate-insensitive semantics.
        proof = self.proofs[key]
        required = set(expected['required_basis']) | set(proof['required_public'])
        if (proof['nonmatching_S001_default_exclusion'] and actual.get('action') == 'exclude'
            and set(proof['required_public']) <= tokens):
            required.discard('record:S001')
        return (actual.get('action') == proof['action'] and required <= tokens <= self.valid)


def load_policy(spec):
    binding = json.loads(Path('/tests/public-input-binding.json').read_text())
    return BasisPolicy('/workspace/input', binding, spec)
