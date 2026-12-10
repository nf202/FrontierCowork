from pathlib import Path
from openpyxl import load_workbook
p=Path('/workspace/output/control.xlsx')
if p.exists():
 w=load_workbook(p);w['ScopeReview']['B3']='Human review: preserve the full published evidence separately from the effective internal scope.';w.save(p)
