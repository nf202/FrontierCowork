"""Independent historical receipts engine. No workbook imports or cached answers."""
from datetime import date, timedelta
from decimal import Decimal, localcontext
import json
from pathlib import Path

D = Decimal

def evaluate(inputs):
    """Evaluate the public JSON contract; decimal amounts are serialized as strings."""
    with localcontext() as ctx:
        ctx.prec = 60
        return _evaluate(inputs)


def _evaluate(x):
    cert = date.fromisoformat(x['settings']['certification_date'])
    if cert != date(2025, 1, 10):
        raise ValueError('This authored close supports only 2025-01-10 certification.')
    threshold = D(x['settings']['review_threshold'])
    periods = x['periods']
    by_id = {p['period_id']: p for p in periods}
    if len(by_id) != len(periods):
        raise ValueError('Duplicate period_id')
    for table, key in [('entities','entity_id'),('returns','return_id'),('books','book_id'),('divisions','division_id'),('division_receipts','receipt_id')]:
        if len({r[key] for r in x[table]}) != len(x[table]):
            raise ValueError('Duplicate '+key)
    entity_ids = {e['entity_id'] for e in x['entities']}
    division_ids = {d['division_id'] for d in x['divisions']}
    if threshold < 0 or not threshold.is_finite():
        raise ValueError('review_threshold must be finite and nonnegative')
    for table in ('returns', 'books'):
        if any(r['period_id'] not in by_id for r in x[table]):
            raise ValueError('Unknown period reference')
    versions = [(r['period_id'], int(r['version'])) for r in x['returns']]
    if len(set(versions)) != len(versions) or any(v < 1 for _, v in versions):
        raise ValueError('Version numbers must be positive and unique within period')
    if len({b['period_id'] for b in x['books']}) != len(x['books']):
        raise ValueError('At most one books record per period')
    if any(p['entity_id'] not in entity_ids or p['start'] > p['end'] for p in periods):
        raise ValueError('Invalid period entity or dates')
    if any(d['owner_id'] not in entity_ids for d in x['divisions']) or any(r['division_id'] not in division_ids for r in x['division_receipts']):
        raise ValueError('Invalid division reference')
    for table in ('returns', 'books', 'division_receipts'):
        for r in x[table]:
            for k in ('income', 'cogs', 'net_capital', 'remitted_taxes', 'interaffiliate', 'agency_collections'):
                if not D(r[k]).is_finite():
                    raise ValueError('Amounts must be finite decimal values')
    completed = {e['entity_id']: [p for p in periods if p['entity_id'] == e['entity_id'] and p['kind'] == 'TAX_YEAR' and date.fromisoformat(p['end']) < cert] for e in x['entities']}
    selected = {}
    rout = []
    for p in periods:
        eligible = [r for r in x['returns'] if r['period_id'] == p['period_id'] and r['properly_filed'] == 'YES' and r['filed'] and date.fromisoformat(r['filed']) <= cert]
        if eligible:
            selected[p['period_id']] = max(eligible, key=lambda r: (r['filed'], int(r['version'])))
    def net(r):
        return D(r['income']) + D(r['cogs']) - sum((D(r[k]) for k in ('net_capital','remitted_taxes','interaffiliate','agency_collections')), D(0))
    for r in x['returns']:
        if r['properly_filed'] != 'YES' or not r['filed']:
            reason = 'NOT_PROPERLY_FILED'
        elif date.fromisoformat(r['filed']) > cert:
            reason = 'LATE_IGNORED'
        elif selected.get(r['period_id'], {}).get('return_id') == r['return_id']:
            reason = 'SELECTED'
        else:
            reason = 'SUPERSEDED'
        rout.append({'return_id': r['return_id'], 'net_receipts': str(net(r)), 'status': reason})
    dout = []
    division_map = {d['division_id']: d for d in x['divisions']}
    for r in x['division_receipts']:
        d = division_map[r['division_id']]
        dt = date.fromisoformat(r['date'])
        p = next((p for p in periods if p['entity_id'] == d['owner_id'] and date.fromisoformat(p['start']) <= dt <= date.fromisoformat(p['end'])), None)
        eligible = dt >= date.fromisoformat(d['acquired']) and dt < cert
        dout.append({'receipt_id': r['receipt_id'], 'period_id': p['period_id'] if p else '', 'net_receipts': str(net(r)), 'eligible': int(eligible), 'status': ('POSTACQUISITION' if p else 'OUTSIDE_OWNER_PERIODS') if eligible else 'PREACQUISITION_OR_FUTURE'})
    pout = []
    for p in periods:
        eid = p['entity_id']
        mature = len(completed[eid]) >= 5
        chosen = sorted(completed[eid], key=lambda z: z['end'], reverse=True)[:5]
        needed = p in chosen if mature else date.fromisoformat(p['end']) < cert
        r = selected.get(p['period_id'])
        b = next((b for b in x['books'] if b['period_id'] == p['period_id'] and b['evidence'] == 'AVAILABLE'), None)
        source = r or b
        source_status = 'RETURN' if r else ('BOOKS' if b else 'MISSING')
        weeks_ok = abs(D((date.fromisoformat(p['end']) - date.fromisoformat(p['start'])).days + 1) - D(p['weeks']) * 7) < D('0.00000001') and D(p['weeks']) > 0
        add = sum((D(o['net_receipts']) for o in dout if o['period_id'] == p['period_id'] and o['eligible']), D(0))
        base = net(source) if source else D(0)
        removed = D(source['division_embedded']) if source else D(0)
        evidence = 'OK'
        if not weeks_ok or p['close_status'] != 'CLOSED' or source is None or (p['kind'] == 'TAX_YEAR' and r is None):
            evidence = 'REVIEW_REQUIRED'
        pout.append({'period_id': p['period_id'], 'required': int(needed), 'source': source_status,
                     'selected_version': r['return_id'] if r else (b['book_id'] if b else ''),
                     'base_receipts': str(base), 'division_removed': str(removed), 'division_added': str(add),
                     'receipts': str(base - removed + add), 'weeks_ok': int(weeks_ok), 'evidence_status': evidence})
    eout = []
    for e in x['entities']:
        eid = e['entity_id']
        ep = [o for o in pout if by_id[o['period_id']]['entity_id'] == eid and o['required']]
        mature = len(completed[eid]) >= 5
        short = any(by_id[o['period_id']]['short'] == 'YES' for o in ep)
        mode = 'FIVE_YEARS' if mature and not short else ('SHORT_WEEKS' if mature else 'YOUNG_WEEKS')
        denom = D(5) if mode == 'FIVE_YEARS' else sum((D(by_id[o['period_id']]['weeks']) for o in ep), D(0))
        factor = D(1) if mode == 'FIVE_YEARS' else D(52)
        numerator = sum((D(o['receipts']) for o in ep), D(0))
        average = numerator * factor / denom if denom > 0 else D(0)
        included = e['role'] == 'PARENT' or (bool(e['affiliation_start']) and date.fromisoformat(e['affiliation_start']) <= cert and (not e['affiliation_end'] or date.fromisoformat(e['affiliation_end']) >= cert))
        reason = 'PARENT' if e['role'] == 'PARENT' else ('ENTIRE_HISTORY' if included else ('FORMER_AFFILIATE' if e['affiliation_end'] and date.fromisoformat(e['affiliation_end']) < cert else 'NOT_YET_AFFILIATED'))
        evidence = e['affiliation_evidence'] != 'CONFIRMED'
        # Coverage checks use actual dates, independently of the workbook.
        ordered = sorted([by_id[o['period_id']] for o in ep], key=lambda p:p['start'])
        coverage = bool(ordered) and all(date.fromisoformat(a['end']) + timedelta(days=1) == date.fromisoformat(b['start']) for a,b in zip(ordered,ordered[1:]))
        if not mature:
            coverage = coverage and ordered[0]['start'] == e['business_start'] and date.fromisoformat(ordered[-1]['end']) == cert-timedelta(days=1)
        if included and (not coverage or denom <= 0 or any(o['evidence_status'] != 'OK' for o in ep)):
            evidence = True
        eout.append({'entity_id': eid, 'included': int(included), 'reason': reason, 'mode': mode,
                     'numerator': str(numerator), 'denominator': str(denom), 'factor': str(factor),
                     'average': str(average), 'contribution': str(average if included else D(0)),
                     'evidence_status': 'REVIEW_REQUIRED' if evidence else 'OK'})
    issues = sum(e['evidence_status'] != 'OK' for e in eout)
    # Unknown division evidence blocks the close, including date/ownership evidence.
    issues += sum(d['evidence'] != 'CONFIRMED' for d in x['divisions'])
    issues += sum(r['evidence'] != 'AVAILABLE' for r in x['division_receipts'])
    total = sum((D(e['contribution']) for e in eout), D(0))
    comparison = 'BELOW' if total < threshold else ('EQUAL' if total == threshold else 'ABOVE')
    status = 'REVIEW_REQUIRED' if issues else ('EXCEEDS_REVIEW_THRESHOLD' if total > threshold else 'WITHIN_REVIEW_THRESHOLD')
    return {'returns': rout, 'division_receipts': dout, 'periods': pout, 'entities': eout,
            'group': {'aggregate': str(total), 'review_threshold': str(threshold), 'comparison': comparison,
                      'issue_count': issues, 'status': status, 'complete': not bool(issues)}}

if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('input', nargs='?', default=str(Path(__file__).with_name('fixture.json')))
    ap.add_argument('--output')
    args = ap.parse_args()
    result = json.dumps(evaluate(json.loads(Path(args.input).read_text())), indent=2)
    if args.output:
        Path(args.output).write_text(result+'\n')
    else:
        print(result)
