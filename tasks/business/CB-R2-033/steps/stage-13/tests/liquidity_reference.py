"""Verifier arithmetic: independent of workbook formulas and reference B."""
from fractions import Fraction

LEDGER = ['commitment_id', 'status', 'amount_musd', 'effective_date', 'release_date']
DAILY = ['target_date', 'mode', 'nominal', 'closing_musd', 'reserved_musd',
         'available_musd', 'lower_musd', 'available_lower_musd', 'floor_musd', 'gap_musd', 'liquidity_ok']
DECISION = ['mode', 'nominal', 'statistical_status', 'breach_count', 'minimum_available_musd',
            'minimum_available_lower_musd', 'final_status']


def derive(ledger, bands, scope, statistical=None):
    ids = [r['commitment_id'] for r in ledger]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError('unique_nonempty_ledger')
    for r in ledger:
        if r['status'] not in scope['status_included'] or float(r['amount_musd']) < 0:
            raise ValueError('invalid_commitment')
        if r['effective_date'] >= r['release_date']:
            raise ValueError('invalid_effective_interval')
    rows = []
    for b in bands:
        d = b['target_date']
        reserved = sum(Fraction(str(r['amount_musd'])) for r in ledger
                       if scope['status_included'][r['status']] and r['effective_date'] <= d < r['release_date'])
        closing, lower, floor = (Fraction(str(v)) for v in [b['actual_musd'], b['lower_musd'], scope['floor_musd']])
        available, adjusted = closing-reserved, lower-reserved
        rows.append(dict(zip(DAILY, [d, b['mode'], float(b['nominal']), float(closing), float(reserved),
            float(available), float(lower), float(adjusted), float(floor), float(min(available, adjusted)-floor),
            int(min(available, adjusted) >= floor)])))
    decisions = []
    for s in statistical or []:
        group = [r for r in rows if r['mode'] == s['mode'] and r['nominal'] == float(s['nominal'])]
        n = sum(1-r['liquidity_ok'] for r in group)
        status = 'statistical_review' if s['status'] != 'meets_screen' else 'liquidity_blocked' if n else 'further_internal_validation'
        decisions.append(dict(zip(DECISION, [s['mode'], float(s['nominal']), s['status'], n,
            min(r['available_musd'] for r in group), min(r['available_lower_musd'] for r in group), status])))
    return rows, decisions
