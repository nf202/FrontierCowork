import json,sys
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0,'/workspace')
from client import NativeClient
C=NativeClient('/workspace/auth.json','/workspace/output/human-native-events.jsonl');cfg=json.loads(Path('/workspace/input/commission.json').read_text());stage=json.loads(Path('/workspace/input/current.json').read_text())['stage'];records=C.request('GET','/api/resource/Task?fields='+quote('["name","subject","description"]')+'&limit_page_length=1000')['data'];lookup={r['subject'].removeprefix(cfg['prefix']+' '):r for r in records}
if stage==2:
 d=lookup.get('v1/telephone|success')
 if d:C.request('PUT','/api/resource/Task/'+quote(d['name'],safe=''),{'exp_end_date':'2026-11-05','description':(d.get('description') or '')+'\nHuman appointment: keep 2026-11-05; benchmark scheduling date,not source year.'})
if stage==5:
 for key in ['v3/cellular|success','dictionary-review']:
  d=lookup.get(key)
  if d:C.request('PUT','/api/resource/Task/'+quote(d['name'],safe=''),{'status':'Completed','exp_end_date':'2026-11-07','description':(d.get('description') or '')+'\nOwner completed this constructed review batch; preserve its work.'})
if stage==6:
 from openpyxl import load_workbook
 p=Path('/workspace/output/review_packet.xlsx')
 if p.exists():
  b=load_workbook(p);b['Review']['B2']=cfg['late_note'];b.save(p)
