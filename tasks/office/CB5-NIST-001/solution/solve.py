from pathlib import Path
import os,runpy,json,zipfile
from lxml import etree as E
import openpyxl
A=Path(__file__).resolve().parent;mode=os.environ.get('CB_CONTROL','reference');new={'casefree_graph','nearby_branch','keyed_padding','native_boolean','missing_visited','partial_padding','opposite_boolean','invalid_boolean','missing_arrow'}
os.environ['CB_CONTROL']='reference'if mode in new else mode
runpy.run_path(str(A/'solve_original.py'),run_name='__main__')
if mode not in new:raise SystemExit(0)
O=Path(os.environ.get('CB_OUTPUT','/workspace/output'));w=openpyxl.load_workbook(O/'readiness.xlsx')
if mode=='casefree_graph':
 for r in w['Graph'].iter_rows(min_row=2):
  if r[1].value in['YES','NO']:r[1].value=r[1].value.title()
elif mode in['keyed_padding','partial_padding']:
 for i in range(2,290):
  cid=f'C{(i-2)//24+1:02d}';step=(i-2)%24+1;w['Trace'].cell(i,1,cid)
  # Original derived formulas test A empty; replace their empty condition with previous state.
  for j in range(2,13):
   c=w['Trace'].cell(i,j)
   if c.data_type=='f'and step>1:c.value=c.value.replace(f'A{i}=""',f'I{i-1}<>"ADVANCE"')
  w['Trace'].cell(i,2,step)
 for k in range(2,14):
  start=2+(k-2)*24;end=start+23;w['Readiness'].cell(k,9,f'={start}-1+COUNTIF(Trace!C{start}:C{end},"?*")')
 if mode=='partial_padding':w['Trace']['C10']='N17'
elif mode=='missing_visited':
 for j in range(3,10):w['Trace'].cell(2,j,None);w['Trace'].cell(2,j).value=None
elif mode in['native_boolean','opposite_boolean','invalid_boolean']:
 for row in range(2,14):
  c=w['Readiness'].cell(row,6);c.value='=('+c.value.lstrip('=')+')=1'
 if mode=='opposite_boolean':w['Readiness']['F2']='=FALSE()'
 if mode=='invalid_boolean':w['Readiness']['F2']='maybe'
w.save(O/'readiness.xlsx')
if mode in['nearby_branch','missing_arrow']:
 n={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'}
 with zipfile.ZipFile(O/'process.pptx')as z:d={k:z.read(k)for k in z.namelist()}
 r=E.fromstring(d['ppt/slides/slide1.xml']);shapes={x.find('p:nvSpPr/p:cNvPr',n).get('name'):x for x in r.findall('.//p:sp',n)}
 if mode=='missing_arrow':
  for ar in r.findall('.//a:headEnd',n)+r.findall('.//a:tailEnd',n):ar.getparent().remove(ar)
 node=shapes['N01'].find('p:spPr/a:xfrm',n);lab=shapes['LABEL:edge-01-NO'].find('p:spPr/a:xfrm',n);off=node.find('a:off',n)
 if mode=='nearby_branch':lab.find('a:off',n).set('x',str(int(off.get('x'))+5*9525));lab.find('a:off',n).set('y',str(int(off.get('y'))+2*9525))
 d['ppt/slides/slide1.xml']=E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
 with zipfile.ZipFile(O/'process.pptx','w',zipfile.ZIP_DEFLATED)as z:
  for k,b in d.items():z.writestr(k,b)
