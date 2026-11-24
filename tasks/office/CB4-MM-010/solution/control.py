"""Construct alternate Ready serialization artifacts from frozen reference only."""
from pathlib import Path
import shutil,sys,subprocess,re
import openpyxl
from docx import Document
P=Path(__file__).parent;mode=sys.argv[1];out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
new={'boolean_valid','text_boolean_valid','boolean_wrong_polarity','boolean_invalid','word_boolean_wrong_polarity','incorrect_release'}
if mode not in new:raise SystemExit(subprocess.call([sys.executable,str(P/'frozen-control.py'),mode,str(out)]))
shutil.copyfile(P/'review.xlsx',out/'review.xlsx');shutil.copyfile(P/'decision-note.docx',out/'decision-note.docx')
w=openpyxl.load_workbook(out/'review.xlsx');v=openpyxl.load_workbook(P/'review.xlsx',data_only=True);textmode=mode=='text_boolean_valid'
for row in range(2,w['Decisions'].max_row+1):
 c=w['Decisions'].cell(row,9);expr=c.value[1:]if c.data_type=='f'else str(c.value)
 c.value='=IF(('+expr+')<>0,"YES","NO")'if textmode else '=(('+expr+')<>0)'
if textmode:
 for row in w['Summary']:
  for c in row:
   if c.data_type=='f':c.value=re.sub(r'Decisions!I([0-9]+)',r'IF(Decisions!I\1="YES",1,0)',c.value)
if mode=='boolean_wrong_polarity':w['Decisions']['I2']='=NOT('+w['Decisions']['I2'].value[1:]+')'
if mode=='boolean_invalid':w['Decisions']['I2']='="UNKNOWN"'
is010=v['Summary']['D1'].value=='Release'
held=[r for r in range(2,v['Summary'].max_row+1)if is010 and v['Summary'].cell(r,4).value=='HOLD']
if is010 and textmode:
 for r in range(2,w['Summary'].max_row+1):
  c=w['Summary'].cell(r,4);c.value=c.value.replace('"HOLD"','"NOT READY"')
if mode=='incorrect_release':assert held;w['Summary'].cell(held[0],4).value='READY'
w.save(out/'review.xlsx');doc=Document(out/'decision-note.docx')
for table in doc.tables:
 headers=[c.text for c in table.rows[0].cells]
 if headers==[c.value for c in v['Decisions'][1]]:
  byid={v['Decisions'].cell(r,1).value:r for r in range(2,v['Decisions'].max_row+1)}
  for row in table.rows[1:]:
   r=byid[row.cells[0].text];truth=bool(v['Decisions'].cell(r,9).value)
   if mode=='word_boolean_wrong_polarity'and r==2:truth=not truth
   row.cells[8].text=('YES'if truth else'NO')if textmode else('TRUE'if truth else'FALSE')
 if is010 and headers==[c.value for c in v['Summary'][1]]:
  byid={v['Summary'].cell(r,1).value:r for r in range(2,v['Summary'].max_row+1)}
  for row in table.rows[1:]:
   r=byid[row.cells[0].text]
   if textmode and r in held:row.cells[3].text='NOT READY'
   if mode=='incorrect_release'and r==held[0]:row.cells[3].text='READY'
doc.save(out/'decision-note.docx')
