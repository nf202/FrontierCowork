from pathlib import Path
import sys,subprocess,shutil
import openpyxl
from docx import Document
P=Path(__file__).parent;mode=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
new={'blank_time_valid','omit_performed_time','invent_unscheduled_time','missing_nonperformed_cost','word_wrong_time'}
if mode not in new:raise SystemExit(subprocess.call([sys.executable,str(P/'frozen-control.py'),mode,str(out)]))
for name in ['review.xlsx','decision-note.docx','proof.docx']:shutil.copyfile(P/name,out/name)
w=openpyxl.load_workbook(out/'review.xlsx');v=openpyxl.load_workbook(P/'review.xlsx',data_only=True)
rows={v['Decisions'].cell(r,1).value:r for r in range(2,v['Decisions'].max_row+1)}
no=[r for r in rows.values()if v['Decisions'].cell(r,10).value==0];yes=[r for r in rows.values()if r not in no];assert no and yes
for r in rows.values():
 for j in [6,7]:
  c=w['Decisions'].cell(r,j);expr=c.value[1:]if c.data_type=='f'else str(c.value)
  # The live performed flag preserves correct behavior if cutoff changes permission.
  c.value=f'=IF(J{r}=0,"",{expr})'
if mode=='omit_performed_time':
 for j in [6,7]:w['Decisions'].cell(yes[0],j).value='=""'
if mode=='invent_unscheduled_time':
 w['Decisions'].cell(no[0],6).value=1;w['Decisions'].cell(no[0],7).value=2
if mode=='missing_nonperformed_cost':w['Decisions'].cell(no[0],9).value='=""'
w.save(out/'review.xlsx');doc=Document(out/'decision-note.docx')
for t in doc.tables:
 if [c.text for c in t.rows[0].cells]!=[c.value for c in v['Decisions'][1]]:continue
 for row in t.rows[1:]:
  r=rows[row.cells[0].text]
  if r in no or(mode=='omit_performed_time'and r==yes[0]):row.cells[5].text='';row.cells[6].text=''
  if mode=='invent_unscheduled_time'and r==no[0]:row.cells[5].text='1';row.cells[6].text='2'
  if mode=='missing_nonperformed_cost'and r==no[0]:row.cells[8].text=''
  if mode=='word_wrong_time'and r==no[0]:row.cells[5].text='1';row.cells[6].text='2'
doc.save(out/'decision-note.docx')
