from pathlib import Path
import os,subprocess,sys,re
import openpyxl
from docx import Document
H=Path(__file__).resolve().parent;mode=os.environ.get('CB_CONTROL','reference')
extra=['summary_pass','summary_wrong_polarity','unselected_prior_zero','unselected_prior_blank','selected_prior_wrong','unselected_prior_wrong','cash_total_receipts','cash_wrong_magnitude','cash_mode_switch','contextual_rejected_quote','context_wrong_phase','context_wrong_version','source_sections_missing']
if mode not in extra:subprocess.run([sys.executable,str(H/'solve_v1.py')],check=True)
else:
 os.environ['CB_CONTROL']='reference'
 subprocess.run([sys.executable,str(H/'solve_v1.py')],check=True)
 out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));p=out/'programme.xlsx';w=openpyxl.load_workbook(p);cached=openpyxl.load_workbook(H/'payload/reference.xlsx',data_only=True)
 if mode.startswith('summary_'):
  for addr in ['B9','B10']:w['Summary'][addr]='=IF('+w['Summary'][addr].value[1:]+ '="OK","PASS","FAIL")'
  if mode=='summary_wrong_polarity':w['Summary']['B9']='="FAIL"'
 elif mode.startswith('unselected_prior'):
  for row in range(2,20):
   if not cached['Ledger'].cell(row,7).value:
    w['Ledger'].cell(row,12).value='=0'if mode=='unselected_prior_zero'else '=""'if mode=='unselected_prior_blank'else '=1234567'
    if mode=='unselected_prior_blank':
     previous=w['Ledger'].cell(row,13).value
     assert isinstance(previous,str) and previous.startswith('=')
     w['Ledger'].cell(row,13).value=f'=IF(G{row}=0,0,{previous[1:]})'
 elif mode=='selected_prior_wrong':w['Ledger']['L15']='=5000'
 elif mode.startswith('cash_'):
  for row in range(2,6):
   if mode=='cash_mode_switch':w['Cash'].cell(row,6).value=f'=D{row}-E{row}+IF(Inputs!B2=0.15,C{row},0)'
   else:w['Cash'].cell(row,6).value=f'=D{row}-E{row}+C{row}'
   for col in [10,11,12]:w['Cash'].cell(row,col).value=w['Cash'].cell(row,col).value.replace(f'+C{row}+F{row}',f'+F{row}') if mode!='cash_mode_switch' else w['Cash'].cell(row,col).value.replace(f'+C{row}+F{row}',f'+IF(Inputs!B2=0.15,0,C{row})+F{row}')
  if mode=='cash_wrong_magnitude':w['Cash']['F2']='=C2+D2-E2+1'
 w.save(p)
 if mode.startswith('context')or mode=='source_sections_missing':
  d=Document(out/'approval.docx')
  if mode.startswith('context'):
   for para in list(d.paragraphs):
    if re.search(r'[A-Z]+-[123]-v[0-9]+',para.text):para.text=re.sub(r'[A-Z]+-[123]-v[0-9]+','the earlier quotation',para.text)
   text='WEST phase 1 retains WEST-1-v1 because v2 is not effective until month 4.'
   if mode=='context_wrong_phase':text='WEST phase 2 retains WEST-2-v1 because v2 is not effective until month 4.'
   if mode=='context_wrong_version':text='WEST phase 1 retains WEST-1-v1; there is no separate rejected record in this note.'
   d.add_paragraph(text)
  else:
   for para in d.paragraphs:para.text=para.text.replace('200.414','section omitted').replace('200.1','section omitted')
  d.save(out/'approval.docx')
