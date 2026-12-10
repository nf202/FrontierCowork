from pathlib import Path
import json,sys
from urllib.parse import quote
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
I=Path('/workspace/input');O=Path('/workspace/output');p=json.loads((I/'extension.json').read_text());cfg=json.loads((I/'commission.json').read_text());C=NativeClient('/workspace/auth.json',O/'extension-human-events.jsonl');prefix=cfg['prefix']+' supplement ';records=C.request('GET','/api/resource/Task?fields='+quote('["name","subject","description"]')+'&limit_page_length=1000')['data'];lookup={r['subject']:r for r in records}
if p['stage']==9:
 for r in p['receipts']:
  for kind in ['review','qa']:
   d=lookup.get(prefix+r['cell']+'/'+kind)
   if d:C.request('PUT','/api/resource/Task/'+quote(d['name'],safe=''),{'status':'Completed','description':(d.get('description') or '')+'\n'+r['owner_note']})
 d=lookup.get(prefix+p['appointment_cell']+'/qa')
 if d:C.request('PUT','/api/resource/Task/'+quote(d['name'],safe=''),{'exp_end_date':'2026-11-12','description':(d.get('description') or '')+'\n'+p['appointment_note']})
 q=O/'coverage_audit.xlsx'
 if q.exists():
  b=load_workbook(q);b['Review']['B2']=p['audit_human_note'];b.save(q)
if p['stage']==10:
 q=O/'supplemental_ops.xlsx'
 if q.exists():
  b=load_workbook(q);b['Review']['B2']=p['ops_human_note'];b.save(q)
