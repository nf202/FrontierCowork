"""Preserve publisher OOXML parts while editing explicitly authorized input cells.

This adapter is needed for the template's legacy drawings, validation extensions
and shared formulas. It does not round-trip the publisher model through a writer.
"""
from pathlib import Path
from lxml import etree as E
import zipfile
from openpyxl.utils.cell import coordinate_to_tuple
NS='http://schemas.openxmlformats.org/spreadsheetml/2006/main'
ns={'s':NS};N=lambda x:'{'+NS+'}'+x
def edit(src,dst,changes):
 with zipfile.ZipFile(src)as z:parts={n:z.read(n)for n in z.namelist()}
 wb=E.fromstring(parts['xl/workbook.xml']);rels=E.fromstring(parts['xl/_rels/workbook.xml.rels'])
 targets={x.get('Id'):x.get('Target')for x in rels}
 for sh in wb.find('s:sheets',ns):
  name=sh.get('name')
  if name not in changes:continue
  p=targets[sh.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')];p=p.lstrip('/')if p.startswith('/')else'xl/'+p
  tree=E.fromstring(parts[p]);data=tree.find('s:sheetData',ns)
  for addr,value in changes[name].items():
   r,c=coordinate_to_tuple(addr);row=next((x for x in data if x.get('r')==str(r)),None)
   if row is None:
    row=E.Element(N('row'),r=str(r));n=next((i for i,x in enumerate(data)if int(x.get('r'))>r),len(data));data.insert(n,row)
   cell=next((x for x in row if x.get('r')==addr),None)
   if cell is None:
    cell=E.Element(N('c'),r=addr);n=next((i for i,x in enumerate(row)if coordinate_to_tuple(x.get('r'))[1]>c),len(row));row.insert(n,cell)
   for ch in list(cell):
    if E.QName(ch).localname in ['f','v','is']:cell.remove(ch)
   cell.attrib.pop('t',None)
   if value is None:continue
   if isinstance(value,str)and value.startswith('='):E.SubElement(cell,N('f')).text=value[1:]
   elif isinstance(value,bool):cell.set('t','b');E.SubElement(cell,N('v')).text='1'if value else'0'
   elif isinstance(value,(int,float)):E.SubElement(cell,N('v')).text=str(value)
   else:cell.set('t','inlineStr');E.SubElement(E.SubElement(cell,N('is')),N('t')).text=str(value)
  parts[p]=E.tostring(tree)
 Path(dst).parent.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)as z:
  for p,b in parts.items():z.writestr(p,b)
