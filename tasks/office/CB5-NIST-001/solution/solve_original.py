from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
import os,shutil,copy,json
import openpyxl
A=Path(__file__).resolve().parent;OUT=Path(os.environ.get('CB_OUTPUT','/workspace/output'));OUT.mkdir(parents=True,exist_ok=True);mode=os.environ.get('CB_CONTROL','reference')
if mode=='unchanged':raise SystemExit(0)
for name,src in [('process.pptx','reference.pptx'),('readiness.xlsx','reference.xlsx')]:shutil.copyfile(A/src,OUT/name)
if mode=='missing_file':(OUT/'readiness.xlsx').unlink();raise SystemExit(0)
n={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main'};q=lambda p,k:'{'+n[p]+'}'+k
with ZipFile(OUT/'process.pptx')as z:d={k:z.read(k)for k in z.namelist()}
r=E.fromstring(d['ppt/slides/slide1.xml']);tree=r.find('p:cSld/p:spTree',n)
def find_node(name):return next(x for x in r.findall('.//p:sp',n)if x.find('p:nvSpPr/p:cNvPr',n).get('name')==name)
def find_edge(name):return next(x for x in r.findall('.//p:cxnSp',n)if x.find('p:nvCxnSpPr/p:cNvPr',n).get('name')==name)
if mode=='equivalent_valid':
 group=E.Element(q('p','grpSp'));nv=E.SubElement(group,q('p','nvGrpSpPr'));E.SubElement(nv,q('p','cNvPr'),id='5000',name='Diagram objects');E.SubElement(nv,q('p','cNvGrpSpPr'));E.SubElement(nv,q('p','nvPr'));gp=E.SubElement(group,q('p','grpSpPr'));xf=E.SubElement(gp,q('a','xfrm'));E.SubElement(xf,q('a','off'),x=str(100*9525),y=str(90*9525));E.SubElement(xf,q('a','ext'),cx=str(1800*9525),cy=str(1620*9525));E.SubElement(xf,q('a','chOff'),x='0',y='0');E.SubElement(xf,q('a','chExt'),cx=str(2000*9525),cy=str(1800*9525))
 for el in list(tree):
  if E.QName(el).localname not in['nvGrpSpPr','grpSpPr']:tree.remove(el);group.append(el)
 tree.append(group)
 for run in r.findall('.//a:r',n):
  tx=run.find('a:t',n)
  if tx is not None and tx.text and len(tx.text)>3:
   v=tx.text;k=len(v)//2;nr=copy.deepcopy(run);nr.find('a:t',n).text=v[k:];tx.text=v[:k];run.addnext(nr)
elif mode=='alternative_arrow':
 # Same visual curve with reversed native st/end and corresponding transform flips.
 x=find_edge('edge-04-NEXT');a=x.find('.//a:stCxn',n);b=x.find('.//a:endCxn',n);aa=dict(a.attrib);a.attrib.clear();a.attrib.update(b.attrib);b.attrib.clear();b.attrib.update(aa)
 xf=x.find('p:spPr/a:xfrm',n);xf.set('flipH','1');ln=x.find('p:spPr/a:ln',n);arrow=ln.find('a:tailEnd',n);arrow.tag=q('a','headEnd')
elif mode=='wrong_visual':
 x=find_edge('edge-11-NO');target=find_node('N11').find('p:nvSpPr/p:cNvPr',n).get('id');x.find('.//a:endCxn',n).set('id',target)
elif mode=='reversed_arrow':
 arrow=find_edge('edge-10-NEXT').find('p:spPr/a:ln/a:tailEnd',n);arrow.tag=q('a','headEnd')
elif mode=='omitted_branch':tree.remove(find_edge('edge-01-NO'));tree.remove(find_edge('SEG:edge-01-NO:2'))
elif mode=='unattached':
 x=find_edge('edge-04-NEXT');v=x.find('.//a:endCxn',n);v.getparent().remove(v)
elif mode=='wrong_text':find_node('N09').find('.//a:t',n).text='Implement immediately without retesting'
elif mode=='wrong_branch_label':find_node('LABEL:edge-11-NO').find('.//a:t',n).text='Yes'
elif mode=='clipped_node':find_node('N04').find('p:spPr/a:xfrm/a:ext',n).set('cy',str(18*9525))
elif mode=='outside_slide':find_node('N04').find('p:spPr/a:xfrm/a:off',n).set('x',str(-500*9525))
elif mode=='hidden_node':find_node('N04').find('p:nvSpPr/p:cNvPr',n).set('hidden','1')
if mode=='stale_ppt':
 r2=E.fromstring(d['ppt/slides/slide2.xml']);table=r2.find('.//a:tbl',n);row=table.findall('a:tr',n)[2];row.findall('a:tc',n)[2].find('.//a:t',n).text='N13';d['ppt/slides/slide2.xml']=E.tostring(r2,xml_declaration=True,encoding='UTF-8',standalone=True)
d['ppt/slides/slide1.xml']=E.tostring(r,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(OUT/'process.pptx','w',ZIP_DEFLATED)as z:
 for k,b in d.items():z.writestr(k,b)
w=openpyxl.load_workbook(OUT/'readiness.xlsx')
if mode=='equivalent_valid':
 for i in range(2,290):w['Trace'].cell(i,2,(i-2)%24+1)
 for s in w:
  for cell in s[1]:
   if isinstance(cell.value,str):cell.value=' '+cell.value.lower()+' '
elif mode=='wrong_visual':
 for row in w['Graph']:
  if row[0].value=='N08'and row[1].value=='NO':row[2].value='N11'
elif mode=='broken_dependency':w['Readiness']['F3']='=0'
elif mode=='frozen_trace':
 values=json.loads((A/'control-baseline.json').read_text())['Trace']
 for row in w['Trace'].iter_rows(min_row=2):
  for c in row:c.value=None
 for i,row in enumerate(values,2):
  for j,value in enumerate(row,1):w['Trace'].cell(i,j,value)
elif mode=='stale_revision':
 for row in range(170,194):
  v=w['Trace'].cell(row,10).value
  if isinstance(v,str):w['Trace'].cell(row,10).value=v.replace('Evidence!$C$2:$C$96,Readiness!B9,','')
elif mode in['draft_accepted','late_accepted']:
 for row in w['Evidence']:
  if mode=='draft_accepted'and row[0].value=='EV_C02_APPROVAL1':w['Evidence'].cell(row[0].row,9,'=1')
  if mode=='late_accepted'and row[1].value=='C11'and row[5].value=='YES'and row[6].value=='APPROVED':w['Evidence'].cell(row[0].row,9,'=1')
elif mode=='preapproval_skipped':
 for row in range(146,170):w['Trace'].cell(row,11,'=0')
elif mode=='typical_wrong':
 for row in w['Graph']:
  if row[0].value=='N14':row[2].value='N17'
elif mode=='raw_record_changed':w['Register']['C5']='R2'
if mode=='interleaved_helpers':
 from openpyxl.formula.tokenizer import Tokenizer
 from openpyxl.utils.cell import column_index_from_string,get_column_letter
 import re
 changed={s.title for s in w if s.title!='Controls'}
 # This reference has ordinary A1 ranges and no INDIRECT/OFFSET; retarget each range token.
 for sheet in w:
  for row in sheet:
   for c in row:
    if c.data_type!='f':continue
    tokens=Tokenizer(c.value).items
    for t in tokens:
     if t.type!='OPERAND' or t.subtype!='RANGE':continue
     if '!'in t.value:prefix,ref=t.value.rsplit('!',1);target=prefix.strip("'");prefix+='!'
     else:prefix='';ref=t.value;target=sheet.title
     if target not in changed:continue
     def shift(m):
      n=column_index_from_string(m.group(2));return m.group(1)+get_column_letter(n+int(n>=2))+m.group(3)
     t.value=prefix+re.sub(r'(\$?)([A-Z]+)(\$?\d*)(?=:|$)',shift,ref)
    c.value='='+''.join(t.value for t in tokens)
 for sheet in w:
  if sheet.title in changed:sheet.insert_cols(2);sheet['B1']='Reviewer note';sheet['B2']='Optional helper, not a machine field'
elif mode=='duplicate_header':w['Evidence'].cell(1,w['Evidence'].max_column+1,' Status ')
w.save(OUT/'readiness.xlsx')
