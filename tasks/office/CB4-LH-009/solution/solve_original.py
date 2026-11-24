from pathlib import Path
import os,shutil
import openpyxl
from docx import Document
from docx.shared import Inches,Pt
P=Path(__file__).resolve().parent/'payload';out=Path(os.environ.get('CB_OUTPUT','/workspace/output'));out.mkdir(parents=True,exist_ok=True);mode=os.environ.get('CB_CONTROL','reference')
if mode=='unchanged':shutil.copy2(P/'starter.xlsx',out/'programme.xlsx');Document().save(out/'approval.docx');raise SystemExit
base='equivalent_valid' if mode=='equivalent_valid' else 'reference';shutil.copy2(P/(base+'.xlsx'),out/'programme.xlsx');v=openpyxl.load_workbook(out/'programme.xlsx',data_only=True);w=openpyxl.load_workbook(out/'programme.xlsx')
if mode=='typical_wrong':w['Cash']['F2']='=Inputs!B4+B2-C2-D2-E2' # omitted prepaid deposit cash
elif mode=='broken_dependency':w['Schedule']['J2']='=G2*Inputs!B2' # repriced locked actual during continuation
elif mode=='omitted_branch':w['Schedule']['J4']=0;w['Schedule']['K4']=0 # ignored reopening cost
elif mode=='rewrote_history':w['Schedule']['E2']=2 # shifted completed day 1 job
elif mode=='equivalent_valid':w['Schedule'].row_dimensions[90].hidden=True
if mode!='reference':w.save(out/'programme.xlsx')
d=Document();d.sections[0].top_margin=d.sections[0].bottom_margin=Inches(.55);d.styles['Normal'].font.name='Arial';d.styles['Normal'].font.size=Pt(9)
d.add_paragraph('Fleet workshop change approval',style='Title');d.add_paragraph('Retain the day 0 evidence decisions and day 1 actual work. Approve the revised remaining appointment plan below, including J01-2 after reopening while preserving J01-1 as incurred history. U05 is an unapproved reopening suggestion and does not create a new J02 attempt. J09 has no matching campaign in the published model-year facts and remains outside the work plan.')
d.add_paragraph('NHTSA campaign metadata is real; the fleet, owner determinations, transactions and this request are authored. The figures cover logistics and substitute hire only, not a charged recall remedy or real safety certification. The deposit bridge and final settlement are reconciled; no historical cost is repriced by the future-cost sensitivity.')
def table(headers,rows):
    t=d.add_table(rows=1,cols=len(headers));t.style='Light Shading Accent 1'
    for c,s in zip(t.rows[0].cells,headers):c.text=s
    for row in (list(reversed(rows)) if mode=='equivalent_valid' else rows):
        for c,s in zip(t.add_row().cells,row):c.text=f'{s:,.2f}' if isinstance(s,(int,float)) else str(s)
table(['Attempt','Day','Supplier','Transport','Hire','State'],[[v['Schedule'].cell(r,k).value for k in [1,5,6,10,11,14]] for r in range(2,10)])
d.add_paragraph('Settlement and operating capacity',style='Heading 2');table(['Day','End cash','Available'],[[v['Cash'].cell(r,k).value for k in [1,6,8]] for r in range(2,7)])
table(['Metric','Value'],[[v['Summary'].cell(r,k).value for k in [1,2]] for r in range(2,12)])
d.save(out/'approval.docx')
