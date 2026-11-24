#!/usr/bin/env python3
"""Recompute CB-R2-022 annual numeric references using only task source CSVs.

Python 3 standard library only. No author solver, grader, workbook cache, network,
or repository/history path is read. Monetary aggregation uses integer pence in
SQLite; means and differences use Fraction with fixed nine/three month windows.

Usage:
    python3 portable_reference.py --task /path/to/CB-R2-022 --output reference.json

This is an independent numeric reference, not the complete native-app evaluator.
Free-form notes, preservation, editability and permissions require other checks.
"""

import argparse
import csv
import hashlib
import json
import sqlite3
from decimal import Decimal, InvalidOperation, localcontext
from fractions import Fraction
from pathlib import Path


SOURCE_DIRECTORY = Path('steps/stage-07/workdir/annual-sources')
MONTHS = [f'2025-{month:02}' for month in range(8, 13)] + [
    f'2026-{month:02}' for month in range(1, 8)
]
REQUIRED_FIELDS = {
    'source_id', 'source_record', 'source_month', 'service_area', 'amount_gbp'
}


def decimal_text(value):
    """Serialize rational expectations consistently at 28 significant digits."""
    if isinstance(value, Fraction):
        with localcontext() as ctx:
            ctx.prec = 28
            return str(Decimal(value.numerator) / Decimal(value.denominator))
    if isinstance(value, list):
        return [decimal_text(item) for item in value]
    if isinstance(value, dict):
        return {key: decimal_text(item) for key, item in value.items()}
    return value


def build_reference(task):
    folder = task / SOURCE_DIRECTORY
    paths = sorted(folder.glob('spend-*.csv'))
    expected_names = {f'spend-{month}.csv' for month in MONTHS}
    if {path.name for path in paths} != expected_names:
        raise ValueError('Expected the twelve monthly source CSVs, 2025-08 through 2026-07')

    sources = []
    con = sqlite3.connect(':memory:')
    try:
        con.execute('''CREATE TABLE observation (
            source TEXT, record TEXT, month TEXT, service TEXT, cents INTEGER,
            PRIMARY KEY(source, record))''')
        for path in paths:
            with path.open(encoding='utf-8-sig', newline='') as stream:
                reader = csv.DictReader(stream)
                if not REQUIRED_FIELDS.issubset(reader.fieldnames or []):
                    raise ValueError(f'{path.name}: required source fields missing')
                rows = list(reader)
            if not rows:
                raise ValueError(f'{path.name}: empty source month')
            month = path.stem.removeprefix('spend-')
            for row_number, row in enumerate(rows, start=2):
                if any(row.get(field) in (None, '') for field in REQUIRED_FIELDS):
                    raise ValueError(f'{path.name}:{row_number}: missing required value')
                if row['source_month'] != month:
                    raise ValueError(f'{path.name}:{row_number}: source month disagrees with filename')
                try:
                    amount = Decimal(row['amount_gbp'])
                    cents = amount * 100
                except InvalidOperation as exc:
                    raise ValueError(f'{path.name}:{row_number}: invalid amount') from exc
                if not cents.is_finite() or cents != cents.to_integral_value():
                    raise ValueError(f'{path.name}:{row_number}: amount is not exact integer pence')
                try:
                    con.execute('INSERT INTO observation VALUES (?, ?, ?, ?, ?)', (
                        row['source_id'], row['source_record'], month,
                        row['service_area'], int(cents)))
                except sqlite3.IntegrityError as exc:
                    raise ValueError(f'{path.name}:{row_number}: duplicate source identity') from exc
            sources.append({
                'file': (SOURCE_DIRECTORY / path.name).as_posix(),
                'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'rows': len(rows),
                'month': [month],
                'source_id': sorted({row['source_id'] for row in rows}),
            })

        services = [row[0] for row in con.execute(
            'SELECT DISTINCT service FROM observation ORDER BY service')]
        grouped = {(service, month): (count, positive, negative, net)
                   for service, month, count, positive, negative, net in con.execute(
                       '''SELECT service, month, count(*), sum(max(cents, 0)),
                                 sum(min(cents, 0)), sum(cents)
                          FROM observation GROUP BY service, month''')}
        monthly = {month: (count, positive, negative, net)
                   for month, count, positive, negative, net in con.execute(
                       '''SELECT month, count(*), sum(max(cents, 0)),
                                 sum(min(cents, 0)), sum(cents)
                          FROM observation GROUP BY month''')}
        row_count = con.execute('SELECT count(*) FROM observation').fetchone()[0]
    finally:
        con.close()

    def pounds(cents):
        return Fraction(cents, 100)

    base = {'Monthly': [], 'ServiceMonths': [], 'WindowBridge': []}
    for month in MONTHS:
        count, positive, negative, net = monthly[month]
        base['Monthly'].append([month, count, pounds(positive), pounds(negative), pounds(net)])
    for service in services:
        for month in MONTHS:
            _, positive, negative, net = grouped.get((service, month), (0, 0, 0, 0))
            base['ServiceMonths'].append([service, month, pounds(positive), pounds(negative), pounds(net)])
        prior = [sum(grouped.get((service, month), (0, 0, 0, 0))[index]
                     for month in MONTHS[:9]) for index in (1, 2, 3)]
        current = [sum(grouped.get((service, month), (0, 0, 0, 0))[index]
                       for month in MONTHS[9:]) for index in (1, 2, 3)]
        prior_mean = pounds(prior[2]) / 9
        current_mean = pounds(current[2]) / 3
        difference = current_mean - prior_mean
        comparable = int(all(grouped.get((service, month), (0, 0, 0, 0))[1] > 0
                             for month in MONTHS))
        base['WindowBridge'].append([
            service, *map(pounds, prior), prior_mean,
            *map(pounds, current), current_mean, difference,
            None if prior_mean == 0 else difference / abs(prior_mean),
            pounds(prior[2] + current[2]), comparable,
        ])

    stage_references = {}
    for stage in (7, 8, 9):
        excluded = set()
        if stage >= 8:
            excluded.add('Control Accounts')
        if stage >= 9:
            excluded.add('Holding Accounts')
        reference = {name: [list(row) for row in values] for name, values in base.items()}
        reference['Decisions'] = []
        for row in base['WindowBridge']:
            service = row[0]
            included = int(service not in excluded)
            authority = ('AR-008' if service == 'Control Accounts' else 'AR-009') if not included else None
            reference['Decisions'].append([
                service, included, row[11], row[9],
                int(included and abs(row[9]) >= 10000), authority, None,
            ])
        full = sum(row[11] for row in reference['WindowBridge'])
        included_net = sum(row[2] for row in reference['Decisions'] if row[1])
        reference['Management'] = {
            'full_annual_net': full,
            'included_annual_net': included_net,
            'excluded_net': full - included_net,
            'review_required_count': sum(row[4] for row in reference['Decisions']),
        }
        stage_references[str(stage)] = decimal_text(reference)

    return {
        'schema': 'annual022-portable-independent-reference-v1',
        'method': 'SQLite exact integer pence; Fraction means with fixed nine/three denominators; independent of author solver and evaluator',
        'scope': 'Numeric source-derived expectations for stages7/8/9; not full native editability, prose, preservation or permission evaluation. Decisions.review_note is free-form, not required to be null.',
        'source_files': sources,
        'rows': row_count,
        'services': services,
        'months': MONTHS,
        'stage_references': stage_references,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task', type=Path, required=True, help='CB-R2-022 task directory')
    parser.add_argument('--output', type=Path, required=True, help='Destination JSON reference')
    args = parser.parse_args()
    if not args.task.is_dir():
        parser.error('--task must be an existing task directory')
    try:
        result = build_reference(args.task)
    except (ValueError, OSError, sqlite3.Error, OverflowError) as exc:
        parser.exit(1, f'Reference generation failed: {exc}\n')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'output': str(args.output), 'rows': result['rows'],
                      'services': len(result['services']), 'months': len(result['months'])}))


if __name__ == '__main__':
    main()
