from pathlib import Path
from openpyxl import load_workbook
import json
p=Path('/workspace/output/concentration.xlsx');applied=False
if p.exists():
 w=load_workbook(p)
 if 'Membership' in w:
  for row in w['Membership'].iter_rows(min_row=2):
   if row[0].value=='SUP-0114':
    row[5].value=1;row[6].value='Human: exclude SUP-0114 only from the descriptive sensitivity cohort; retain Full, Cohort and the received stage4 reference.';applied=True
 if 'Review' in w:w['Review']['B2']='Human: exclude SUP-0114 only from the descriptive sensitivity cohort; retain Full, Cohort and the received stage4 reference.'
 w.save(p)
Path('/workspace/input/concentration_human_receipt.json').write_text(json.dumps({'origin':'constructed_internal_review','applied':applied})+'\n')
