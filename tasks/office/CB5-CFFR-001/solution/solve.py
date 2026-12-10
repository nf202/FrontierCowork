from pathlib import Path
import sys,os,json,datetime
sys.path.insert(0,str(Path(__file__).parent));from xml_cells import edit
from docx import Document
from docx.shared import Inches,Pt
from oracle import evaluate
R=Path(__file__).parent;IN=Path(os.environ.get('CB_INPUT','/workspace/input'));OUT=Path(os.environ.get('CB_OUTPUT','/workspace/output'));OUT.mkdir(parents=True,exist_ok=True);mode=os.environ.get('CB_CONTROL','reference');case=json.loads((R/'case-private.json').read_text());truth=evaluate(case)
if mode=='missing_output':raise SystemExit(0)
if mode=='unchanged':
 import shutil
 shutil.copy2(IN/'return-starter.xlsx',OUT/'capital-return.xlsx');Document().save(OUT/'board-note.docx');raise SystemExit(0)
cols=['AA','AB','AC','AD','AE','AF','AG','AH','AI','AJ','AK','AL'];x={'Investing Inputs':{},'BS Forecasts':{},'User Template':{}}
a=x['Investing Inputs'];b=x['BS Forecasts'];u=x['User Template'];u.update({'E10':95000,'E11':__import__('openpyxl').utils.datetime.to_excel(datetime.datetime(2026,6,30))})
# Forecast inputs, public source formulas elsewhere remain untouched.
a.update({'AI13':"='User Template'!E10/1000",'AJ13':65,'D14':'Library fit-out','E14':'Assets under Construction','F14':'DfE/ESFA','G14':0.8,'AK14':48,'AL14':12,'D15':'IT devices','E15':'Equipment','F15':'Self-funded','G15':0,'AJ15':30,'D60':'Workshop completion','E60':'Land & Buildings','F60':"='User Template'!E11",'G60':'=SUM(AA13:AL13)','D137':'Old equipment held for sale','E137':'Assets Held for Sale ','F137':'=DATE(2026,6,30)','G137':30,'H137':20})
for col in cols:
 month=f'{col}$5'
 a[col+'226']=f'=-IF({month}>EOMONTH($F$60,0),$G$60/240,0)'
 a[col+'240']=f'=-IF({month}>=DATE(2026,6,30),30/60,0)'
 if col not in ['AA','AB','AC','AD','AE','AF','AG','AH']:
  a[col+'294']=f'={col}13*0.05+{col}14*0.1-IF({month}=EOMONTH($F$60,1),$G$60*0.025,0)'
 a[col+'159']=f'=IF({month}=DATE(2026,6,30),30-\'User Template\'!$E$12/1000,0)'
 b[col+'86']=48 if col=='AJ'else 0
 b[col+'143']=48 if col=='AJ'else 0
 b[col+'157']=0
 # No deferred grant amortisation before the library is completed (beyond forecast).
 b[col+'151']=0
u.update({'D18':'Evidence review','D19':'Record ID','E19':'Decision','D36':'Monthly reconciliation (GBP000)','D38':'Month','E38':'AUC','F38':'Buildings','G38':'Equipment','H38':'Retentions','I38':'Unrestricted cash'})
for i,(rid,status)in enumerate(truth['audit'].items(),20):u['D'+str(i)]=rid;u['E'+str(i)]=status
for i,col in enumerate(cols,39):
 u['D'+str(i)]=f'=TEXT(\'Timeline\'!{col}5,"yyyy-mm")'
 for target,sheet,row in [('E','Investing Inputs',278),('F','Investing Inputs',229),('G','Investing Inputs',243),('H','Investing Inputs',298),('I','Fin Stat',212)]:u[target+str(i)]=f"='{sheet}'!{col}{row}"
# Actual assertions are deliberately kept independent of reference formula creation.
if mode=='wrong_revision':a['AI13']=70
if mode=='double_capitalise':a['E13']='Land & Buildings'
if mode=='grant_as_income':x['I&E Monthly']={'AJ88':48}
if mode=='ignore_retention':a['AL294']=0
if mode=='sale_cash_equals_gain':u['E12']=10000
if mode=='changed_actual':a['AA13']=121
if mode=='omitted_branch':u['D34']=None;u['E34']=None
if mode=='broken_dependency':a['AI13']=95
if mode=='wrong_source_formula':x['Fin Stat']={'AA163':'=0'}
if mode=='reordered_valid':
 u['D19']='Decision';u['E19']='Record ID'
 for i,(rid,status)in enumerate(truth['audit'].items(),20):u['D'+str(i)]=status;u['E'+str(i)]=rid
 u['E38']='Buildings';u['F38']='AUC'
 for i in range(39,51):u['E'+str(i)],u['F'+str(i)]=u['F'+str(i)],u['E'+str(i)]
 # A real blank row inside each table; subsequent data remains present.
 for row in range(34,24,-1):
  for col in ['D','E']:u[col+str(row+1)]=u.get(col+str(row))
 for col in ['D','E']:u[col+'25']=None
 for row in range(50,43,-1):
  for col in ['D','E','F','G','H','I']:u[col+str(row+1)]=u.get(col+str(row))
 for col in ['D','E','F','G','H','I']:u[col+'44']=None
if mode=='equivalent_valid':
 for ch in x.values():
  for k,v in list(ch.items()):
   if isinstance(v,str)and v.startswith('='):ch[k]='= '+v[1:]
edit(IN/'return-starter.xlsx',OUT/'capital-return.xlsx',x)
from style_overlay import apply
apply(OUT/'capital-return.xlsx')
doc=Document();sec=doc.sections[0];sec.top_margin=sec.bottom_margin=Inches(.7);doc.styles['Normal'].font.name='Aptos';doc.styles['Normal'].font.size=Pt(10)
doc.add_heading('Capital forecast handover',0);doc.add_paragraph('Authored college case. Figures are GBP000. This is a capital monitoring extract from the DfE CFFR2026 v1.7 template, not a completed regulatory return.')
t=doc.add_table(rows=1,cols=2);t.style='Light Shading Accent 1';t.rows[0].cells[0].text='Metric';t.rows[0].cells[1].text='GBP000'
for key,value in truth['summary'].items():
 row=t.add_row().cells;row[0].text=key;row[1].text=f'{value:.6f}'
 if mode=='stale_word'and key=='Year-end unrestricted cash GBP000':row[1].text='999'
if mode=='reordered_valid':
 t.rows[0].cells[1].text='£000'
 for row in t.rows[1:]:
  row.cells[0].text=row.cells[0].text.replace('Year-end unrestricted cash GBP000','Year-end cash (unrestricted)').replace('Year-end','Closing').replace('GBP000','£000')
  row.cells[1].text=f'{float(row.cells[1].text):.3f}'
if mode=='combined_alias_valid':
 for row in t.rows[1:]:
  if row.cells[0].text=='Year-end unrestricted cash GBP000':row.cells[0].text='  Closing cash (unrestricted) GBP000  '
  else:row.cells[0].text=row.cells[0].text.replace('Year-end','Year end').replace('land and buildings','land & buildings').replace('Minimum unrestricted','Minimum monthly unrestricted').replace('deferred capital grant','capital grant liability').replace('asset sale receipts','asset sale cash receipts').replace('GBP000','£000')
doc.add_heading('Timing and restrictions',1);doc.add_paragraph('The workshop transfers from construction to buildings at the approved completion date. Depreciation starts the following month. Retentions are liabilities, not additional assets. Half of the workshop retention is paid one month after completion. Library grant cash is received before expenditure and is held as restricted cash until eligible library spend consumes it; the grant remains deferred while the library is unfinished. Disposal gain is separate from collection of the sale debtor.')
doc.add_paragraph('Posted August to March transactions are retained. The April invoice and completion evidence use the latest approved, nonwithdrawn revisions. Draft and superseded records do not change the forecast. The other areas of the official template are outside this scoped monitoring exercise; existing source errors are not represented as a valid college financial-health assessment.')
doc.add_paragraph('Source: Department for Education, CFFR2026 user guide sections13.1–13.6 and15.3; Financial Planning Handbook2026. Government material reused under the Open Government Licencev3; no official endorsement.')
doc.save(OUT/'board-note.docx')
