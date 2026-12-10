from pathlib import Path
from openpyxl import load_workbook
p=Path('/workspace/output/channels.xlsx')
if p.exists():
 w=load_workbook(p)
 w['Dashboard']['A5']='Reviewer: retain the original May observation in the handoff even when the display focus changes.'
 w['Review']['B4']='Human review: May has many observations; do not equate a higher count with a higher conversion rate.'
 w.save(p)
