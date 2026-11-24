"""Author derivation of observed expenditure concentration, not supplier capacity."""
import collections
import csv
import hashlib
import json
from decimal import Decimal
from pathlib import Path

HEADERS = {
    'MonthLines': ['source_key', 'source_month', 'supplier_alias', 'in_scope', 'scoped_positive_gbp', 'scoped_net_gbp', 'review_note'],
    'PortfolioPeriods': ['period_key', 'source_month', 'supplier_alias', 'scoped_positive_gbp', 'scoped_net_gbp', 'month_share', 'annual_contribution', 'share_squared', 'review_note'],
    'PeriodTotals': ['source_month', 'scoped_positive_gbp', 'scoped_net_gbp', 'concentration_hhi', 'active_aliases', 'review_note'],
}

def key(*values):
    return json.dumps(values, ensure_ascii=False, separators=(',', ':'))

def select(folder):
    folder = Path(folder)
    old = list(csv.DictReader((folder / 'spend.csv').open()))
    aliases = {r['supplier_alias'] for r in old}
    selected = {r['source_id'] + ':' + r['source_record']: r for r in old}
    coverage = []
    for file in sorted((folder / 'months').glob('*.csv')):
        full = list(csv.DictReader(file.open()))
        rows = [r for r in full if r['supplier_alias'] in aliases]
        for row in rows:
            k = row['source_id'] + ':' + row['source_record']
            if k in selected:
                assert row == selected[k]
            selected[k] = row
        coverage.append(dict(file=file.name, sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                             source_id=full[0]['source_id'], source_month=full[0]['source_month'],
                             population_rows=len(full), selected_rows=len(rows)))
    return sorted(selected.values(), key=lambda r: (r['source_id'], int(r['source_record']))), coverage

def tables(rows, include, edits=None, scope_edits=None):
    edits = edits or {}
    scope_edits = scope_edits or {}
    line_table = {}
    amounts = collections.defaultdict(lambda: [Decimal(0), Decimal(0)])
    for row in rows:
        k = row['source_id'] + ':' + row['source_record']
        amount = edits.get(k, Decimal(row['amount_gbp']))
        scope = scope_edits.get(k, int(k in include))
        pos, net = max(amount, Decimal(0)) * scope, amount * scope
        line_table[k] = [k, row['source_month'], row['supplier_alias'], scope, float(pos), float(net), '']
        pair = (row['source_month'], row['supplier_alias'])
        amounts[pair][0] += pos
        amounts[pair][1] += net
    months = sorted({r['source_month'] for r in rows})
    aliases = sorted({r['supplier_alias'] for r in rows})
    annual = sum(v[0] for v in amounts.values())
    periods, totals = {}, {}
    for month in months:
        month_total = sum(amounts[(month, alias)][0] for alias in aliases)
        month_net = sum(amounts[(month, alias)][1] for alias in aliases)
        hhi = Decimal(0)
        active = 0
        for alias in aliases:
            pos, net = amounts[(month, alias)]
            share = pos / month_total if month_total else Decimal(0)
            contribution = pos / annual if annual else Decimal(0)
            hhi += share * share
            active += int(pos > 0)
            k = key(month, alias)
            periods[k] = [k, month, alias, float(pos), float(net), float(share), float(contribution), float(share * share), '']
        totals[month] = [month, float(month_total), float(month_net), float(hhi), active, '']
    return {'MonthLines': line_table, 'PortfolioPeriods': periods, 'PeriodTotals': totals}
