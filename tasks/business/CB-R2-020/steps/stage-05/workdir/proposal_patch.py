from pathlib import Path
from openpyxl import load_workbook
p=Path('/workspace/output/control.xlsx')
if p.exists():
 w=load_workbook(p);w['ScopeReview']['B4']='Reviewer proposal: could we remove the suffixes from the February/March cost-centre labels and reuse the existing approvals? Preserve this question and the literal source labels.';w.save(p)
