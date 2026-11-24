from pathlib import Path
from openpyxl import load_workbook
p=Path('/workspace/output/history_budget.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B2']='Finance reviewer: preserve the old budget study and approved native schedule; revised pricing only changes this unexecuted comparison.';w.save(p)
