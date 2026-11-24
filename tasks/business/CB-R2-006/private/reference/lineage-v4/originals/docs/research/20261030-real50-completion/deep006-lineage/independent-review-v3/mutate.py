from pathlib import Path
import hashlib,sys,shutil
from openpyxl import load_workbook
O=Path('/case/output');case=sys.argv[1];stage=int(sys.argv[2]);p=O/'return_review.xlsx';a=O/'monthly_appendix.xlsx';b=load_workbook(p);w=load_workbook(a)
if case=='equivalent_signed':
 for book in [b,w]:
  for i in range(2,book['Source'].max_row+1):book['Source'].cell(i,9,f'=PRODUCT(D{i},F{i})')
elif case=='ignore_selected_positive_quantity':
 end=b['Source'].max_row
 for i in range(2,b['Cases'].max_row+1):b['Cases'].cell(i,9,f'=IF(OR(G{i}="proposed",G{i}="approved"),-SUMIF(Source!A$2:A${end},A{i},Source!D$2:D${end}),0)')
elif case=='freeze_february_row_count':
 cached=load_workbook(a,data_only=True)
 for i in range(2,w['Monthly'].max_row+1):
  if w['Monthly'].cell(i,1).value=='2011-02':w['Monthly'].cell(i,2,cached['Monthly'].cell(i,2).value)
else:raise ValueError(case)
b.save(p);w['Control']['B1']=hashlib.sha256(p.read_bytes()).hexdigest();w.save(a)
for n in ['return_review.xlsx','return_state.json','return_history.json','return_handoff.md','monthly_appendix.xlsx']:shutil.copy2(O/n,O/'return_archive'/f'stage-{stage:02}'/n)
