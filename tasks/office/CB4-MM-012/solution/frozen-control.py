from pathlib import Path
import sys,shutil,json,zipfile,xml.etree.ElementTree as E
p=Path(__file__).parent; mode=sys.argv[1]; out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
c=json.loads((p/'config.json').read_text())
if mode=='unchanged':
 shutil.copyfile('/workspace/input/starter.xlsx',out/'review.xlsx');shutil.copyfile(p/'decision-note.docx',out/'decision-note.docx');sys.exit()
shutil.copyfile(p/'review.xlsx',out/'review.xlsx');shutil.copyfile(p/'decision-note.docx',out/'decision-note.docx')
if mode=='reference':sys.exit()
if mode=='equivalent_valid':
 from docx import Document
 doc=Document(out/'decision-note.docx')
 for table in doc.tables:
  for row in list(table.rows)[1:][::-1]:table._tbl.append(row._tr)
 doc.add_paragraph('Tables are arranged in reverse audit order; identifiers preserve the same decisions.')
 for table in doc.tables:
  for row in list(table.rows)[1:]:
   for cell in row.cells:
    try:cell.text=format(float(cell.text),'.6g')
    except ValueError:pass
 doc.save(out/'decision-note.docx')
ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
with zipfile.ZipFile(out/'review.xlsx') as z: entries={n:z.read(n) for n in z.namelist()}
if mode=='wrong_visual':
 target='C'+str(next(i for i,r in enumerate(c['facts'],2) if r[0]==c['wrong_visual']['key']))
 root=E.fromstring(entries['xl/worksheets/sheet1.xml']);cell=root.find('.//s:c[@r="'+target+'"]',ns)
 for child in list(cell):cell.remove(child)
 cell.set('t','inlineStr');node=E.SubElement(cell,'{'+ns['s']+'}is');E.SubElement(node,'{'+ns['s']+'}t').text=str(c['wrong_visual']['value'])
 entries['xl/worksheets/sheet1.xml']=E.tostring(root)
elif mode in ['equivalent_valid','typical_wrong']:
 for name,b in list(entries.items()):
  if not name.startswith('xl/worksheets/sheet') or not name.endswith('.xml'):continue
  root=E.fromstring(b)
  for formula in root.findall('.//s:f',ns):
   if mode=='equivalent_valid':formula.text='IFERROR('+formula.text+',0)'
   elif mode=='typical_wrong':formula.text=formula.text.replace('Settings!$B$2','25')
  entries[name]=E.tostring(root)
else:raise ValueError('unknown control '+mode)
with zipfile.ZipFile(out/'review.xlsx','w',zipfile.ZIP_DEFLATED) as z:
 for name,b in entries.items():z.writestr(name,b)
