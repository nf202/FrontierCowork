"""Read exact supplied reference texts; declared document role, not file-name inference."""
import hashlib,json
from pathlib import Path
CATALOG={
 'traceability_guidance':('food-traceability-withdrawals-and-recalls-guidance.pdf.txt','Step 4. Record keeping'),
 'contact_directory_template':('annex-e-i-mc.docx.txt','Example contacts template'),
 'decision_log_template':('annexe-eii-mc.docx.txt','Example food incident key decision log'),
 'enforcement_notification_form':('annex-f-mc.docx.txt','Food Incident Report Form for FBOs notifying enforcement authorities')}
def records(root,prefix=''):
 result=[]
 for role,(name,title) in CATALOG.items():
  p=Path(root)/name
  if title not in [x.strip() for x in p.read_text().splitlines()]:raise ValueError('supplied document title mismatch')
  result.append({'role':role,'source_file':prefix+name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'title':title})
 return result
