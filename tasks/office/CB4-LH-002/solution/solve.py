from pathlib import Path
import os,runpy,openpyxl
from docx import Document
H=Path(__file__).resolve().parent;mode=os.environ.get('CB_CONTROL','reference')
if mode not in ['capacity_equivalent','capacity_wrong','capacity_invalid','memo_capacity_wrong','memo_capacity_invalid']:
 runpy.run_path(str(H/'solve_original.py'),run_name='__main__')
else:
 os.environ['CB_CONTROL']='reference';runpy.run_path(str(H/'solve_original.py'),run_name='__main__');p=Path(os.environ.get('CB_OUTPUT','/workspace/output'));w=openpyxl.load_workbook(p/'programme.xlsx')
 for r in range(2,5):
  old=w['Months'][f'I{r}'].value;expr=old[1:];w['Months'][f'I{r}']='=IF(('+expr+')="OK","WITHIN CAPACITY","OVER CAPACITY")'
 if mode=='capacity_wrong':w['Months']['I2']='OVER CAPACITY'
 if mode=='capacity_invalid':w['Months']['I2']='reviewed'
 w.save(p/'programme.xlsx');d=Document(p/'approval.docx')
 for t in d.tables:
  if [c.text for c in t.rows[0].cells]==['Month','Staff hours','Expense','Remaining budget','Status']:
   for row in t.rows[1:]:row.cells[4].text={'OK':'WITHIN CAPACITY','OVER':'OVER CAPACITY'}[row.cells[4].text]
 if mode in ['memo_capacity_wrong','memo_capacity_invalid']:
  for t in d.tables:
   if [c.text for c in t.rows[0].cells]==['Month','Staff hours','Expense','Remaining budget','Status']:
    t.rows[1].cells[4].text='OVER CAPACITY'if mode=='memo_capacity_wrong'else'reviewed'
 d.save(p/'approval.docx')
