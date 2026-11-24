from pathlib import Path
import os,runpy,openpyxl
from docx import Document
H=Path(__file__).resolve().parent;mode=os.environ.get('CB_CONTROL','reference')
extra=['semantic_equivalent','share_wrong_magnitude','share_mixed','share_switch','budget_wrong','audit_wrong','record_wrong','ready_wrong','ready_invalid']
if mode not in extra:runpy.run_path(str(H/'solve_original.py'),run_name='__main__')
else:
 os.environ['CB_CONTROL']='reference';runpy.run_path(str(H/'solve_original.py'),run_name='__main__');p=Path(os.environ.get('CB_OUTPUT','/workspace/output'));w=openpyxl.load_workbook(p/'programme.xlsx')
 for r in range(2,6):
  old=w['Company'][f'E{r}'].value;expr=old[1:];w['Company'][f'E{r}']='=1-('+expr+')'
 for r in range(2,14):
  if w['Projects'][f'E{r}'].value in (None,''):w['Projects'][f'E{r}']='none'
  old=w['Projects'][f'L{r}'].value;expr=old[1:]if isinstance(old,str)and old.startswith('=')else str(old);w['Projects'][f'L{r}']='=IF(('+expr+')=1,"Yes","No")'
 for r in range(2,14):
  w['Projects'][f'M{r}']=w['Projects'][f'M{r}'].value.replace(f'L{r}=1',f'L{r}="Yes"')
 for row in list(w['Audit'])[1:]:
  old=row[1].value;row[1].value='chosen'if old=='accepted'else old+' — excluded'
 old=w['Summary']['B9'].value;expr=old[1:];w['Summary']['B9']='=IF(('+expr+')="OK","WITHIN BUDGET","OVER BUDGET")'
 if mode=='share_wrong_magnitude':w['Company']['E2']=.5
 if mode=='share_mixed':w['Company']['E2']='=(B2+C2)/Facts!C2'
 if mode=='share_switch':
  for r in range(2,6):w['Company'][f'E{r}']=f'=IF(Inputs!B2=7,D{r}/Facts!C{r},(B{r}+C{r})/Facts!C{r})'
 if mode=='budget_wrong':w['Summary']['B9']='OVER BUDGET'
 if mode=='audit_wrong':w['Audit']['B2']='draft — excluded'
 if mode=='record_wrong':w['Projects']['E2']='none'
 if mode=='ready_wrong':w['Projects']['L2']='Yes'
 if mode=='ready_invalid':w['Projects']['L2']=2
 w.save(p/'programme.xlsx');d=Document(p/'approval.docx')
 for t in d.tables:
  if [c.text for c in t.rows[0].cells]==['Metric','Value']:
   for row in t.rows[1:]:
    if row.cells[0].text=='Budget status':row.cells[1].text={'OK':'WITHIN BUDGET','OVER':'OVER BUDGET'}[row.cells[1].text]
 d.save(p/'approval.docx')
