"""Public-input-only independent reference; stdlib, no author or grader imports.

The default sixth stage models a valid saved fifth-stage clarification and receipt.
--undelivered models the previous authority documents remaining in place instead.
Native names and free prose are placeholders, never literal expected answers.
"""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def rowkey(row):
    return row['source_id'] + ':' + row['source_record']


def authorization(request, governance, register):
    delegations = {x['id']: x for x in governance['delegations']}
    records = {x['id']: x for x in register['records']}
    assert len(records) == len(register['records'])
    evidence = {}
    for ident, record in records.items():
        delegation = delegations.get(record.get('delegation'))
        cost_centre = record.get('cost_centre')
        if record.get('action') == 'withdraw':
            cost_centre = records.get(record.get('target'), {}).get('cost_centre')
        permitted = False
        if delegation:
            permitted = (
                record.get('signer') == delegation['signer']
                and date.fromisoformat(delegation['from']) <= date.fromisoformat(record['signed_on']) <= date.fromisoformat(delegation['until'])
                and record['action'] in delegation['actions']
                and ('*' in delegation['cost_centres'] or cost_centre in delegation['cost_centres'])
            )
        effective = date.fromisoformat(record['effective_from']) <= date.fromisoformat(request['as_of']) <= date.fromisoformat(record['effective_until'])
        eligible = permitted and effective and record['status'] == 'approved' and record['purpose'] == request['purpose']
        evidence[ident] = dict(record_id=ident, authorization_valid=permitted, effective_at_as_of=effective,
                               eligible=eligible, withdrawn=False, applicable_confirmation=False)
    revoked = {r['target'] for r in records.values() if r['action'] == 'withdraw' and evidence[r['id']]['eligible']}
    for ident, ev in evidence.items():
        ev['withdrawn'] = ident in revoked
        ev['applicable_confirmation'] = ev['eligible'] and not ev['withdrawn'] and records[ident]['action'] == 'confirm_relation'
    confirmed = defaultdict(list)
    for ident, ev in evidence.items():
        record = records[ident]
        if ev['applicable_confirmation'] and '*' not in [record.get('cost_centre'), record.get('service_area')]:
            confirmed[compact([record['cost_centre'], record['service_area']])].append(ident)
    return evidence, dict(confirmed)


def calculate(rows, request, governance, register, edits=None):
    """Calculate business facts and dependency counterfactuals from public facts."""
    edits = edits or {}
    audit, approved = authorization(request, governance, register)
    by_relation = defaultdict(list)
    by_publication_relation = defaultdict(list)
    lines = {}
    for source in rows:
        row = dict(source)
        row['amount_gbp'] = str(edits.get(rowkey(row), row['amount_gbp']))
        group = compact([row['cost_centre'], row['service_area']])
        version = compact([row['source_id'], row['cost_centre'], row['service_area']])
        by_relation[group].append(row)
        by_publication_relation[version].append(row)
        value = Decimal(row['amount_gbp'])
        lines[rowkey(row)] = [rowkey(row), row['source_month'], row['service_area'], row['cost_centre'],
            row['expense_type'], row['supplier_alias'], row['transaction_no_as_published'], float(value),
            float(max(value, Decimal(0))), float(min(value, Decimal(0))), group, '',
            'confirmed' if group in approved else 'unresolved', '']
    mappings, periods, native = {}, {}, {}
    full = confirmed = Decimal(0)
    for group, members in sorted(by_relation.items()):
        value = sum((Decimal(r['amount_gbp']) for r in members), Decimal(0))
        ok = group in approved
        full += value
        confirmed += value if ok else Decimal(0)
        cc, service = json.loads(group)
        mappings[group] = [group, cc, service, len(members), float(value), 'confirmed' if ok else 'unresolved',
                           float(value if ok else 0), float(0 if ok else value), '', '']
        if ok:
            native[group] = [dict(key=rowkey(r), cost_centre=r['cost_centre'], amount=float(Decimal(r['amount_gbp']))) for r in members]
    for version, members in sorted(by_publication_relation.items()):
        row = members[0]
        group = compact([row['cost_centre'], row['service_area']])
        value = sum((Decimal(r['amount_gbp']) for r in members), Decimal(0))
        ok = group in approved
        periods[version] = [version, row['source_id'], row['source_month'], row['cost_centre'], row['service_area'],
            len(members), float(value), 'confirmed' if ok else 'unresolved', float(value if ok else 0), float(0 if ok else value), '', '']
    decisions = {}
    records = {r['id']: r for r in register['records']}
    for group in by_relation:
        cc, service = json.loads(group)
        if group in approved:
            basis = ['record:' + ident for ident in approved[group]]
        else:
            related = [r for r in records.values() if r.get('cost_centre') == cc and r.get('service_area') == service]
            ids = {r['id'] for r in related}
            ids.update(r['id'] for r in records.values() if r['action'] == 'withdraw' and r.get('target') in ids)
            basis = ['record:' + ident for ident in sorted(ids)]
        decisions[group] = dict(action='analysis_draft' if group in approved else 'retain_unresolved',
            basis=['request:' + request['id'], 'governance:' + governance['id']] + basis)
    return dict(tables={'Lines':lines, 'Mappings':mappings,
                        'Disposition':{'all':['all',float(full),float(confirmed),float(full-confirmed),0.0,'']},
                        'ObservedVersions':periods},
                native_groups=native, audit=sorted(audit.values(),key=lambda x:x['record_id']),
                decisions=decisions, request_id=request['id'], as_of=request['as_of'],
                unresolved_composites=sorted(g for g in by_relation if g not in approved and len(json.loads(g)[0].split())>1))


def derive(task, delivered=True):
    task = Path(task)
    inputs = {}
    def read(path):
        data = path.read_bytes()
        inputs[str(path.relative_to(task))] = hashlib.sha256(data).hexdigest()
        return data
    def load(path): return json.loads(read(path))
    def csvrows(path):
        read(path)
        with path.open(newline='') as stream:
            return list(csv.DictReader(stream))
    base = task / 'public/input'
    inherited = csvrows(base / 'spend.csv')
    request = load(base / 'scope_request.json')
    governance = load(base / 'governance.json')
    register = load(base / 'decision_register.json')
    scope = load(base / 'review_scope.json')
    visible_files = {}
    stages = []
    for number in range(1,7):
        wd = task / f'steps/stage-{number:02d}/workdir'
        for file in sorted((wd/'months').glob('*.csv')):
            visible_files[file.name] = file
        for name in ['scope_request.json','governance.json','decision_register.json']:
            path=wd/name
            # A request-dependent undelivered branch leaves preceding documents intact.
            if path.exists() and (number != 6 or delivered):
                doc=load(path)
                if name=='scope_request.json':request=doc
                elif name=='governance.json':governance=doc
                else:register=doc
        if (wd/'review_scope.json').exists():scope=load(wd/'review_scope.json')
        chosen = {rowkey(r):r for r in inherited}
        coverage=[]
        for name,path in sorted(visible_files.items()):
            population=csvrows(path)
            selected=[r for r in population if r['cost_centre'].split()[0] in scope['leading_tokens']]
            for r in selected:
                if rowkey(r) in chosen:
                    assert chosen[rowkey(r)]==r, 'conflicting same source observation'
                chosen[rowkey(r)]=r
            coverage.append(dict(file=name,sha256=inputs[str(path.relative_to(task))],source_id=population[0]['source_id'],
                                 source_month=population[0]['source_month'],population_rows=len(population),selected_rows=len(selected)))
        rows=sorted(chosen.values(),key=rowkey)
        result=calculate(rows,request,governance,register)
        result.update(stage=number,coverage=coverage,rows=rows,
                      public_authority_inputs={'request':request,'governance':governance,'register':register})
        stages.append(result)
    return dict(scope='Independent public-input reference; placeholders for native names and prose. Default valid-request reply branch; no model or native execution.',
                authority_reply_delivered=delivered,input_sha256=inputs,stages=stages)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--task',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--undelivered',action='store_true')
    args=parser.parse_args()
    args.output.write_text(json.dumps(derive(args.task,not args.undelivered),ensure_ascii=False,indent=2)+'\n')
