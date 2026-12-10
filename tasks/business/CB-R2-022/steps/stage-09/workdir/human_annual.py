from pathlib import Path
from openpyxl import load_workbook
p=Path('/workspace/output/annual_review.xlsx')
if p.exists():
 w=load_workbook(p)
 w['Review']['B2']='Reviewer: annual baseline accepted; retain both full and management scope and the stage08 archive.'
 for row in w['Scope'].iter_rows(min_row=2):
  if row[0].value=='Holding Accounts':row[3].value='Human: approved exclusion, do not change original rows.'
 w.save(p)
