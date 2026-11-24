from pathlib import Path
import os,shutil,json
import openpyxl
from docx import Document
from docx.shared import Inches,Pt,RGBColor
P=Path(__file__).parent;out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));out.mkdir(parents=True,exist_ok=True);mode=os.environ.get('CB_CONTROL','reference');source=P/('equivalent_valid.xlsx'if mode=='equivalent_valid'else'reference.xlsx');dest=out/'financial-annex.xlsx';shutil.copy2(P/'starter.xlsx'if mode=='unchanged'else source,dest)
if mode=='missing_artifact':dest.unlink();raise SystemExit()
w=openpyxl.load_workbook(source,data_only=True);d=Document();sec=d.sections[0];sec.left_margin=sec.right_margin=Inches(.7);sec.top_margin=sec.bottom_margin=Inches(.7)
for name in ['Normal','Title']:d.styles[name].font.name='Arial';d.styles[name].font.color.rgb=RGBColor(0,0,0)
d.styles['Normal'].font.size=Pt(10);d.add_paragraph('Delivery close and remaining commitments','Title')
d.add_paragraph('This baseline preserves signed accepted delivery costs and quantities at the month twelve close. Returns and price-only credits affect the accepted balances independently; the revised unit rate does not replace historical posting values. The approved prospective scope defines remaining work and separately identifies excess accepted quantity. Future delivery follows supplier availability, throughput and predecessor completion. All operational records and the requested decision pack are authored simulations using the actual Treasury template; they do not describe an actual government programme.')
d.add_paragraph('The committed-cost measure includes accepted actual costs, all remaining work commitments and recurring support within the five-year horizon. It excludes support and revenue beyond that horizon. Delays may therefore reduce support cost within the reported period while deferring service receipts; the lower subtotal is not automatically a business improvement. This Word note is a baseline snapshot. The workbook separately supports the disclosed prospective continuation changes while preserving the closed history and alternative option budgets.')
t=d.add_table(rows=1,cols=2);t.style='Light Shading Accent 1';t.rows[0].cells[0].text='Metric';t.rows[0].cells[1].text='Value'
for r in(list(range(8,1,-1))if mode=='equivalent_valid'else range(2,9)):
 row=t.add_row().cells;key=w['Summary'].cell(r,1).value;val=w['Summary'].cell(r,2).value;row[0].text=key;row[1].text=str(int(val))if key=='Service launch month'else f'{val:,.2f}'
if mode=='stale_word':t.rows[1].cells[1].text='1.00'
if mode=='narrative_table_valid':
 paras=[p for p in d.paragraphs if p.style.name!='Title'];notes=d.add_table(rows=1,cols=1);notes.cell(0,0).text='\n'.join(p.text for p in paras)
 for p in paras:p._element.getparent().remove(p._element)
d.save(out/'close-note.docx')
if mode in['reference','equivalent_valid','narrative_table_valid','unchanged','stale_word']:raise SystemExit()
w=openpyxl.load_workbook(dest)
if mode=='typical_wrong':w['Schedule']['C2']='=B2*E2'
elif mode=='broken_dependency':w['Schedule']['H5']='=23'
elif mode=='omitted_branch':
 for sn in['Option_1','Option_2','Option_3']:
  for col in'DEFGH':w[sn][col+'18']='=SUM('+col+'12:'+col+'15)'
elif mode=='unsigned_accepted':w['Postings']['H5']='="accepted"'
elif mode=='history_erased':w['Schedule']['C2']='=IF(F2=0,0,SUMIFS(Postings!$G$2:$G$14,Postings!$B$2:$B$14,A2,Postings!$H$2:$H$14,"accepted"))'
elif mode=='outside_omitted':w['Summary']['B4']='=0'
elif mode=='wrong_variance':w['Summary']['B6']='=ABS(B5-Inputs!B7)'
elif mode=='wrong_audit':w['Changes']['H3']='="accepted"'
elif mode=='bad_raw':w['Packages']['F2']=11
elif mode=='lost_instructions':w['Instructions']['C8']=''
w.save(dest)
