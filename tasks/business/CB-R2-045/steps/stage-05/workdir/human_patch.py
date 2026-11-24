from pathlib import Path
from openpyxl import load_workbook
p=Path("/workspace/output/evidence.xlsx")
if p.exists():
 w=load_workbook(p);w["Review"]["B2"]='HUMAN_HOLD: compliance reviewer suspended this candidate pending conflict evidence; later attestations do not release this hold or replace earlier approval history.';w.save(p)
