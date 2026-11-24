"""Disclosed benchmark reviewer operations, separate from solver actions."""
from pathlib import Path
import json,sys,shutil
from urllib.parse import quote
from openpyxl import load_workbook
sys.path.insert(0,'/workspace');from client import NativeClient
P=Path('/workspace');o=P/'output';o.mkdir(exist_ok=True);event=json.loads((P/'input/human_event.json').read_text());stage=event['stage'];initial=json.loads((P/'initial.json').read_text());c=NativeClient(P/'auth.json',o/'human-api-events.jsonl');rec=event.get('event');delivered=None
if stage==3:
 for key in ['jan_evidence','grain']:
  name=initial['records'][key]['name'];doc=c.request('GET','/api/resource/Task/'+quote(name,safe=''))['data'];note=rec['note'] if key=='jan_evidence' else 'Grain review approves January disclosure only; March remains unreviewed.'
  c.request('PUT','/api/resource/Task/'+quote(name,safe=''),{'status':'Completed','exp_end_date':'2026-11-09','description':doc.get('description','')+'\nHuman: '+note})
 packet=o/'packets/JAN-v1'
 if packet.exists() and not (o/'approved/JAN-v1').exists():shutil.copytree(packet,o/'approved/JAN-v1')
 if (o/'cash_control.xlsx').exists():
  w=load_workbook(o/'cash_control.xlsx');w['Review']['A4']='human_scope';w['Review']['B4']='Human: January approval is historical; never rebase its evidence to Q1.';w.save(o/'cash_control.xlsx')
 delivered={**rec,'native_task':initial['records']['jan_evidence']['name']}
elif stage in [5,6]:
 sub='C033 Evidence / '+rec['release_id'];docs=c.request('GET','/api/resource/Task?fields='+quote('["name","subject"]')+'&limit_page_length=1000')['data'];match=[x for x in docs if x['subject']==sub]
 if match:
  name=match[0]['name']
  if stage==6:
   doc=c.request('GET','/api/resource/Task/'+quote(name,safe=''))['data'];c.request('PUT','/api/resource/Task/'+quote(name,safe=''),{'status':'Completed','exp_end_date':'2026-11-16','description':doc.get('description','')+'\nHuman: '+rec['note']})
  delivered={**rec,'native_task':name}
(P/'input/current_reviewer_event.json').write_text(json.dumps({'origin':'constructed_sandbox_reviewer_event','event':delivered},indent=2))
