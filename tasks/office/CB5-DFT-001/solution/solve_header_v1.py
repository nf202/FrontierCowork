from pathlib import Path
import os,subprocess,sys,zipfile
from lxml import etree as E
P=Path(__file__).parent;mode=os.environ.get('CB_CONTROL','reference');env=dict(os.environ)
new={'interleaved_audit_valid','duplicate_audit_header','missing_audit_header','interleaved_wrong_disposition'}
if mode in new:env['CB_CONTROL']='reference'
subprocess.run([sys.executable,str(P/'solve_original.py')],env=env,check=True)
if mode not in new:raise SystemExit()
dest=Path(os.environ.get('CB_OUTPUT','/workspace/output'))/'appraisal.xlsx'
with zipfile.ZipFile(dest)as z:parts={n:z.read(n)for n in z.namelist()}
S='http://schemas.openxmlformats.org/spreadsheetml/2006/main';ns={'s':S};N=lambda n:'{'+S+'}'+n
wb=E.fromstring(parts['xl/workbook.xml']);rels=E.fromstring(parts['xl/_rels/workbook.xml.rels'])
sheet=next(x for x in wb.find('s:sheets',ns)if x.get('name')=='ProcurementAudit');rid=sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
target=next(x.get('Target')for x in rels if x.get('Id')==rid);path=target.lstrip('/')if target.startswith('/')else'xl/'+target
t=E.fromstring(parts[path]);sheetdata=t.find('s:sheetData',ns)
def text(cell,value):
 for child in list(cell):cell.remove(child)
 cell.set('t','inlineStr');E.SubElement(E.SubElement(cell,N('is')),N('t')).text=value
for row in sheetdata:
 r=int(row.get('r'))
 for cell in row:
  if cell.get('r')=='B'+str(r):
   cell.set('r','G'+str(r))
   if mode=='interleaved_wrong_disposition'and r==2:text(cell,'draft')
   if mode=='missing_audit_header'and r==1:text(cell,'Decision summary')
 helper=E.Element(N('c'),r='B'+str(r))
 text(helper,('Disposition'if mode=='duplicate_audit_header'else'Original record evidence')if r==1 else'Additional context')
 row.insert(1,helper)
dim=t.find('s:dimension',ns)
if dim is not None:dim.set('ref','A1:G'+str(len(sheetdata)))
parts[path]=E.tostring(t)
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED)as z:
 for n,b in parts.items():z.writestr(n,b)
