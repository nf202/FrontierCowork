from pathlib import Path
from openpyxl import load_workbook
p=Path('/workspace/output/control.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B4']='Reviewer: earlier source facts and signed notes remain in force.';w.save(p)
