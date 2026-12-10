"""Narrow author-only User Template formatting; preserve full original OOXML graph."""
from pathlib import Path
from lxml import etree as E
import zipfile,copy
N='http://schemas.openxmlformats.org/spreadsheetml/2006/main';ns={'s':N};T=lambda x:'{'+N+'}'+x

def apply(path):
 with zipfile.ZipFile(path)as z:p={n:z.read(n)for n in z.namelist()}
 st=E.fromstring(p['xl/styles.xml']);xfs=st.find('s:cellXfs',ns);formats=st.find('s:numFmts',ns)
 if formats is None:formats=E.Element(T('numFmts'),count='0');st.insert(0,formats)
 def style(fmt=None,bold=False):
  xf=copy.deepcopy(xfs[115]);xf.set('numFmtId','0');xf.set('applyNumberFormat','1')
  for a in list(xf):
   if E.QName(a).localname=='alignment':xf.remove(a)
  E.SubElement(xf,T('alignment'),wrapText='1',vertical='center')
  if fmt:
   existing=next((x.get('numFmtId')for x in formats if x.get('formatCode')==fmt),None)
   if existing is None:
    existing=str(max([163]+[int(x.get('numFmtId'))for x in formats])+1);E.SubElement(formats,T('numFmt'),numFmtId=existing,formatCode=fmt);formats.set('count',str(len(formats)))
   xf.set('numFmtId',existing)
  xfs.append(xf);xfs.set('count',str(len(xfs)));return str(len(xfs)-1)
 normal=style();money=style('#,##0.00000;[Red](#,##0.00000);-');date=style('yyyy-mm-dd');whole=style('#,##0')
 t=E.fromstring(p['xl/worksheets/sheet12.xml']);cols=t.find('s:cols',ns);wanted={4:56,5:24,6:22,7:22,8:22,9:26};new=[]
 for c in cols:
  lo,hi=int(c.get('min')),int(c.get('max'))
  for i in range(lo,hi+1):
   z=copy.deepcopy(c);z.set('min',str(i));z.set('max',str(i))
   if i in wanted:
    for a in ['hidden','collapsed','outlineLevel','bestFit']:z.attrib.pop(a,None)
    z.set('width',str(wanted[i]));z.set('customWidth','1')
   new.append(z)
 for c in list(cols):cols.remove(c)
 for c in new:cols.append(c)
 for row in t.findall('s:sheetData/s:row',ns):
  r=int(row.get('r'))
  if 8<=r<=54:
   row.set('ht','28');row.set('customHeight','1');row.attrib.pop('hidden',None)
   for c in row:
    a=c.get('r','');col=a.rstrip('0123456789')
    if col in ['D','E','F','G','H','I']:
     c.set('s',date if a=='E11'else whole if a in ['E10','E12']else money if 39<=r<=52 and col!='D'else normal)
 p['xl/styles.xml']=E.tostring(st);p['xl/worksheets/sheet12.xml']=E.tostring(t)
 with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED)as z:
  for n,b in p.items():z.writestr(n,b)
