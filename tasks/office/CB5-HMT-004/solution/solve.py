"""Real Office artifact controls; delegate original modes unchanged."""
from pathlib import Path
import os,subprocess,sys
import openpyxl
H=Path(__file__).parent;out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));mode=os.environ.get('CB_CONTROL','reference');new={'representation_valid','wrong_unit','wrong_year_index','wrong_year1_amount','changed_original_amount'}
subprocess.run([sys.executable,str(H/'solve_original.py')],env=dict(os.environ,CB_CONTROL='reference'if mode in new else mode),check=True)
if mode not in new:raise SystemExit(0)
f=out/'financial-annex.xlsx';w=openpyxl.load_workbook(f);w['Inputs']['A1']='Input';w['ClosedRecurring']['C1']='Year1 GBP'
for r in range(2,6):w['ClosedRecurring']['C'+str(r)]='=B'+str(r)
for row in w['Option_2']:
 for cell in row:
  if cell.data_type=='f'and'ClosedRecurring!$B$2:$B$5'in cell.value:cell.value=cell.value.replace('ClosedRecurring!$B$2:$B$5','ClosedRecurring!$C$2:$C$5')
if mode=='wrong_unit':w['ClosedRecurring']['C1']='Year1 USD'
if mode=='wrong_year_index':w['ClosedRecurring']['C1']='Year'
if mode=='wrong_year1_amount':w['ClosedRecurring']['C2']=11999
if mode=='changed_original_amount':w['ClosedRecurring']['B2']=12001
w.save(f)
# Generation assertion: confirms the target mutation survived real XLSX serialization.
r=openpyxl.load_workbook(f);assert r['Inputs']['A1'].value=='Input'
assert r['ClosedRecurring']['C1'].value==('Year1 USD'if mode=='wrong_unit'else'Year'if mode=='wrong_year_index'else'Year1 GBP')
if mode=='wrong_year1_amount':assert r['ClosedRecurring']['C2'].value==11999
if mode=='changed_original_amount':assert r['ClosedRecurring']['B2'].value==12001
