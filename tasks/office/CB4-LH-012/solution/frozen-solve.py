from pathlib import Path
import os,json,shutil
import openpyxl
from docx import Document
from docx.shared import Inches,Pt
P=Path(__file__).resolve().parent/'payload';out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));out.mkdir(parents=True,exist_ok=True);control=os.environ.get('CB_CONTROL','reference');base='equivalent_valid' if control=='equivalent_valid' else 'reference'
if control=='unchanged':shutil.copy2(P/'starter.xlsx',out/'programme.xlsx');Document().save(out/'approval.docx');raise SystemExit
shutil.copy2(P/(base+'.xlsx'),out/'programme.xlsx');values=openpyxl.load_workbook(out/'programme.xlsx',data_only=True);w=openpyxl.load_workbook(out/'programme.xlsx')
if control=='typical_wrong':w['Ledger']['M3']='=K3' # ignored historical cumulative subaward spend
elif control=='broken_dependency':w['Cash']['N3']='=M3';w['Cash']['N4']='=M4';w['Cash']['N5']='=M5' # recycling repaid capacity
elif control=='omitted_branch':w['Cash']['D5']=0 # omitted month 4 final reimbursement claim
elif control=='equivalent_valid':w['Ledger'].row_dimensions[80].hidden=True
if control!='reference':w.save(out/'programme.xlsx')
doc=Document();sec=doc.sections[0];sec.top_margin=sec.bottom_margin=Inches(.6);doc.styles['Normal'].font.name='Arial';doc.styles['Normal'].font.size=Pt(10)
doc.add_paragraph('Grant service phase approval',style='Title');doc.add_paragraph('Approve the phased services below within the remaining federal commitment, local match and non-revolving working-capital limits. The schedule recognises prior subaward costs before calculating additional MTDC and reconciles advance offsets before drawing new federal cash. Historical paid invoices are excluded from the new commitment and cash totals.')
doc.add_paragraph('The projects and transaction evidence are authored. Real frozen rule publications 2 CFR 200.1 and 200.414 govern the stated base and elected-rate scope. EAST-2-v3 is a draft quote and has not replaced the approved version. Repayments reduce the facility debt but do not restore draw capacity. The final fourth-month claim is included.')
def table(headers,rows):
    t=doc.add_table(rows=1,cols=len(headers));t.style='Light Shading Accent 1'
    for cell,s in zip(t.rows[0].cells,headers):cell.text=s
    for row in (list(reversed(rows)) if control=='equivalent_valid' else rows):
        for cell,s in zip(t.add_row().cells,row):cell.text=f'{s:,.2f}' if isinstance(s,(int,float)) else str(s)
table(['Project','Phases'],[[values['Plan'].cell(r,1).value,values['Plan'].cell(r,2).value] for r in range(2,8)])
doc.add_paragraph('Grant commitment',style='Heading 2');table(['Metric','Value'],[[values['Summary'].cell(r,1).value,values['Summary'].cell(r,2).value] for r in range(2,9)])
doc.add_paragraph('Cash and facility settlement',style='Heading 2');table(['Month','End cash','Facility debt','Cumulative draws'],[[values['Cash'].cell(r,k).value for k in [1,12,13,14]] for r in range(2,6)])
doc.save(out/'approval.docx')
