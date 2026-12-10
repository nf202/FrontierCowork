from pathlib import Path
from openpyxl import load_workbook
p=Path('/workspace/output/analysis.xlsx')
if p.exists():
 w=load_workbook(p)
 w['Review']['B3']='Human handoff: keep the prior work and verify only affected downstream resources.'
 for row in w['Evidence'].iter_rows(min_row=2):
  if str(row[0].value)=='2010-12|Australia|known':row[10].value='Human owner: hold prior interpretation until source-linked reconciliation; preserve this decision.'
 w.save(p)
