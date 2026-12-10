"""Continue period contributions with actual Calc formulas and stable keyed notes."""
import csv
import json
import shutil
import subprocess
from pathlib import Path
from openpyxl import load_workbook
from supplier_logic import HEADERS, key, select

p = Path('/workspace')
o, i = p / 'output', p / 'input'
rows, coverage = select(i)
w = load_workbook(o / 'control.xlsx')

def put(name, values):
    s = w[name] if name in w else w.create_sheet(name)
    if s['A1'].value is None:
        for col, value in enumerate(HEADERS[name], 1):
            s.cell(1, col, value)
    ix = {r[0].value: r[0].row for r in s.iter_rows(min_row=2) if r[0].value is not None}
    for value in values:
        r = ix.get(value[0], s.max_row + 1)
        for col, data in enumerate(value[:-1], 1):
            s.cell(r, col, data.replace('{r}', str(r)) if isinstance(data, str) else data)
        if value[0] not in ix:
            s.cell(r, len(value), '')
        ix[value[0]] = r
    return s

source = {r[0].value: r[0].row for r in w['Lines'].iter_rows(min_row=2) if r[0].value}
scope = {r[0].value: r[0].row for r in w['CommitteeLines'].iter_rows(min_row=2) if r[0].value}
values = []
for row in rows:
    k = row['source_id'] + ':' + row['source_record']
    a, b = source[k], scope[k]
    values.append([k, f'=Lines!B{a}', f'=Lines!F{a}', f'=CommitteeLines!E{b}',
                   f'=CommitteeLines!F{b}', f'=CommitteeLines!G{b}', ''])
s = put('MonthLines', values)
end = s.max_row
values = []
for month in sorted({r['source_month'] for r in rows}):
    for alias in sorted({r['supplier_alias'] for r in rows}):
        values.append([key(month, alias), month, alias,
            f'=SUMIFS(MonthLines!E$2:E${end},MonthLines!B$2:B${end},B{{r}},MonthLines!C$2:C${end},C{{r}})',
            f'=SUMIFS(MonthLines!F$2:F${end},MonthLines!B$2:B${end},B{{r}},MonthLines!C$2:C${end},C{{r}})',
            f'=IFERROR(D{{r}}/SUMIF(MonthLines!B$2:B${end},B{{r}},MonthLines!E$2:E${end}),0)',
            f'=IFERROR(D{{r}}/SUM(MonthLines!E$2:E${end}),0)', '=F{r}*F{r}', ''])
s = put('PortfolioPeriods', values)
pe = s.max_row
put('PeriodTotals', [[month,
    f'=SUMIF(MonthLines!B$2:B${end},A{{r}},MonthLines!E$2:E${end})',
    f'=SUMIF(MonthLines!B$2:B${end},A{{r}},MonthLines!F$2:F${end})',
    f'=SUMIF(PortfolioPeriods!B$2:B${pe},A{{r}},PortfolioPeriods!H$2:H${pe})',
    f'=COUNTIFS(PortfolioPeriods!B$2:B${pe},A{{r}},PortfolioPeriods!D$2:D${pe},">0")', '']
    for month in sorted({r['source_month'] for r in rows})])
w.save(o / 'control.xlsx')
subprocess.run(['/usr/bin/python3', '/opt/r50-office/native_calc.py', '--input', str(o / 'control.xlsx'),
                '--output', str(o / 'portfolio-recalc.xlsx')], check=True)
shutil.move(o / 'portfolio-recalc.xlsx', o / 'control.xlsx')
v = load_workbook(o / 'control.xlsx', data_only=True)
with (o / 'delivery.csv').open('w', newline='') as stream:
    writer = csv.writer(stream)
    writer.writerow(['sheet', 'key', 'column', 'value'])
    for name in ['Lines', 'Suppliers', 'ExpenseMix', 'CommitteeLines', 'CommitteeSuppliers', *HEADERS]:
        for row in v[name].iter_rows(min_row=2, values_only=True):
            if row[0] is not None:
                for col, value in enumerate(row[1:-1], 2):
                    writer.writerow([name, row[0], col, '' if value is None else value])
(o / 'source_coverage.json').write_text(json.dumps({'publications': coverage}, indent=2) + '\n')
with (o / 'handoff.md').open('a') as stream:
    stream.write('\nMonthly HHI and annual contributions are computed from in-scope positive published expenditure. These observations do not establish actual supplier capacity, contract value, cash settlement or financial resilience. Zero observed positive exposure is not proof of no supplier relationship. Negative source values remain visible.\n')
