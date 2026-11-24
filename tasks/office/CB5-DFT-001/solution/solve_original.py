from pathlib import Path
import os,json,shutil,zipfile,xml.etree.ElementTree as E
import openpyxl
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.section import WD_ORIENT
from docx.oxml.ns import qn
P=Path(__file__).parent;out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));out.mkdir(parents=True,exist_ok=True);mode=os.environ.get('CB_CONTROL','reference');source=P/'reference.xlsx';dest=out/'appraisal.xlsx';shutil.copy2(source,dest)
if mode=='unchanged':shutil.copy2(P/'starter.xlsx',dest)
if mode=='missing_artifact':dest.unlink();raise SystemExit()
w=openpyxl.load_workbook(source,data_only=True);d=Document();sec=d.sections[0];sec.orientation=WD_ORIENT.LANDSCAPE;sec.page_width=Inches(11.7);sec.page_height=Inches(8.3);sec.left_margin=sec.right_margin=Inches(.5);sec.top_margin=sec.bottom_margin=Inches(.6)
for s in d.styles:
 for b in list(s.element.iter(qn('w:pBdr'))):b.getparent().remove(b)
for name in ['Normal','Title']:d.styles[name].font.name='Arial';d.styles[name].font.color.rgb=RGBColor(0,0,0)
d.styles['Normal'].font.size=Pt(9);d.add_paragraph('Procurement and funding appraisal','Title')
d.add_paragraph('This baseline uses the highest approved quote and grant revisions effective by the stated decision date. Later draft, withdrawn and future records do not replace the selected approvals. Fixed manufacturer prices apply to both delivery years. The operator pays the residual after central grants and the local authority contributions, which are financing sources within the purchase cost rather than additional costs. All quoted inputs, delivery plans and funding awards in this case are authored simulations; they do not represent an actual operator or a government grant decision.')
heads=['Year','Vehicle cost GBP','Central bus grant GBP','Local bus funding GBP','Private bus funding GBP','Infrastructure cost GBP','Central infrastructure grant GBP','Local infrastructure funding GBP','Private infrastructure funding GBP'];t=d.add_table(rows=1,cols=9);t.style='Light Shading Accent 1'
for cell,h in zip(t.rows[0].cells,heads):cell.text=h
for r in ([3,2]if mode=='equivalent_valid'else[2,3]):
 row=t.add_row().cells;row[0].text=str(w['FundingBridge'].cell(r,1).value)
 for j in range(2,10):row[j-1].text=f'{w["FundingBridge"].cell(r,j).value:,.2f}'
d.add_paragraph('The following results come from the preserved public DfT Greener Bus model after native recalculation. This is model conformance, not a newly validated economic methodology or an official funding recommendation. Native workbook continuation updates are separate from this baseline Word snapshot.')
t=d.add_table(rows=1,cols=2);t.style='Light Shading Accent 1';t.rows[0].cells[0].text='Metric';t.rows[0].cells[1].text='Value'
items=list(zip(['PVB GBP','PVC GBP','NPV GBP','BCR'],['H42','H43','H44','H45']))
for key,addr in (list(reversed(items))if mode=='equivalent_valid'else items):
 row=t.add_row().cells;row[0].text=key;row[1].text=f'{w["O- BCR & Dashboard"][addr].value:.6f}'if key=='BCR'else f'{w["O- BCR & Dashboard"][addr].value:,.2f}'
if mode=='stale_word':t.rows[1].cells[1].text='1.00'
if mode=='narrative_table_valid':
 paras=[p for p in d.paragraphs if p.style.name!='Title'];note=d.add_table(rows=1,cols=1);note.cell(0,0).text='\n'.join(p.text for p in paras)
 for para in paras:para._element.getparent().remove(para._element)
d.save(out/'funding-brief.docx')
if mode=='extra_file_valid':
 (out/'README.md').write_text('Delivery notes: the required workbook and baseline briefing are included.\n')
 assert (out/'README.md').is_file()
if mode in ['reference','narrative_table_valid','extra_file_valid','unchanged','stale_word']:raise SystemExit()
ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'};tag=lambda n:'{'+ns['s']+'}'+n
with zipfile.ZipFile(dest)as z:parts={n:z.read(n)for n in z.namelist()}
wb=E.fromstring(parts['xl/workbook.xml']);rel=E.fromstring(parts['xl/_rels/workbook.xml.rels']);paths={}
for s in wb.find('s:sheets',ns):
 rid=s.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id');p=next(r.get('Target')for r in rel if r.get('Id')==rid);paths[s.get('name')]=p.lstrip('/')if p.startswith('/')else'xl/'+p
mutations=[]
for sn,path in paths.items():
 if sn not in ['I- User Proforma','I- Bus Costs','O- BCR & Dashboard','ProcurementAudit']:continue
 root=E.fromstring(parts[path])
 for c in root.findall('.//s:c',ns):
  addr=c.get('r');f=c.find('s:f',ns)
  if mode in ['function_case_valid','changed_quoted_literal'] and sn=='I- User Proforma' and addr=='G2':
   assert f is not None and 'Please save the file to show here' in f.text
   if mode=='function_case_valid':
    assert f.text.startswith('IFERROR(');f.text='iferror('+f.text[len('IFERROR('):]
   else:f.text=f.text.replace('Please save the file to show here','PLEASE SAVE THE FILE TO SHOW HERE')
   mutations.append((mode,sn,addr,f.text))
  elif mode=='equivalent_valid'and sn=='I- User Proforma'and addr in ['AD36','AE36']and f is not None:f.text=f.text.replace('-'+addr[:2]+'31-'+addr[:2]+'37','-SUM('+addr[:2]+'31,'+addr[:2]+'37)')
  elif mode=='broken_dependency'and sn=='I- User Proforma'and addr=='AD27'and f is not None:f.text=str(w[sn][addr].value)
  elif mode=='omitted_branch'and sn=='I- User Proforma'and addr=='AD36'and f is not None:f.text='AD27-AD31'
  elif(mode=='typical_wrong'and sn=='I- Bus Costs'and addr=='H17')or(mode=='wrong_model'and sn=='O- BCR & Dashboard'and addr=='H43'):
   for ch in list(c):c.remove(ch)
   c.attrib.pop('t',None);E.SubElement(c,tag('v')).text='430000'if mode=='typical_wrong'else'1'
  elif mode=='wrong_audit'and sn=='ProcurementAudit'and addr=='B2':
   for ch in list(c):c.remove(ch)
   c.set('t','inlineStr');E.SubElement(E.SubElement(c,tag('is')),tag('t')).text='draft'
  elif mode=='wrong_sector'and sn=='I- User Proforma'and addr=='E37':
   for ch in list(c):c.remove(ch)
   c.set('t','inlineStr');E.SubElement(E.SubElement(c,tag('is')),tag('t')).text='Private'
 parts[path]=E.tostring(root)
if mode=='interleaved_helper_valid':
 sheets=wb.find('s:sheets',ns);original_names=[x.get('name')for x in sheets]
 relationship_ns='http://schemas.openxmlformats.org/package/2006/relationships'
 rid='rIdPeerHelper';part='xl/worksheets/peerHelper.xml'
 assert not any(x.get('Id')==rid for x in rel) and part not in parts
 sheet=E.Element(tag('sheet'),{'name':'Delivery helper','sheetId':str(max(int(x.get('sheetId'))for x in sheets)+1),'{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id':rid})
 sheets.insert(3,sheet)
 E.SubElement(rel,'{'+relationship_ns+'}Relationship',{'Id':rid,'Type':'http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet','Target':'worksheets/peerHelper.xml'})
 parts[part]=b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Unscored delivery helper</t></is></c></row></sheetData></worksheet>'
 ct=E.fromstring(parts['[Content_Types].xml']);E.SubElement(ct,'{http://schemas.openxmlformats.org/package/2006/content-types}Override',{'PartName':'/'+part,'ContentType':'application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml'})
 parts['[Content_Types].xml']=E.tostring(ct)
 # Workbook defined-name localSheetId is zero-based and follows insertion.
 for name in wb.findall('s:definedNames/s:definedName',ns):
  if name.get('localSheetId') is not None and int(name.get('localSheetId'))>=3:name.set('localSheetId',str(int(name.get('localSheetId'))+1))
 for view in wb.findall('s:bookViews/s:workbookView',ns):
  for attr in ['activeTab','firstSheet']:
   if view.get(attr) is not None and int(view.get(attr))>=3:view.set(attr,str(int(view.get(attr))+1))
 assert [x.get('name')for x in sheets if x.get('name')!='Delivery helper']==original_names
 parts['xl/workbook.xml']=E.tostring(wb);parts['xl/_rels/workbook.xml.rels']=E.tostring(rel);mutations.append((mode,'helper at index3'))
if mode=='changed_original_order':
 sheets=wb.find('s:sheets',ns);first=sheets[0];second=sheets[1];sheets.remove(second);sheets.insert(0,second)
 # Preserve each local name's original sheet identity so order is the only semantic mutation.
 for name in wb.findall('s:definedNames/s:definedName',ns):
  if name.get('localSheetId') in ('0','1'):name.set('localSheetId',str(1-int(name.get('localSheetId'))))
 assert sheets[0].get('name')==second.get('name') and sheets[1].get('name')==first.get('name')
 parts['xl/workbook.xml']=E.tostring(wb);mutations.append((mode,first.get('name'),second.get('name')))
if mode in ['function_case_valid','changed_quoted_literal','interleaved_helper_valid','changed_original_order']:assert len(mutations)==1,(mode,mutations)
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED)as z:
 for n,b in parts.items():z.writestr(n,b)
