import sys,json
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
c=NativeClient('/workspace/auth.json','/workspace/output/human-feedback-trace.jsonl')
note='HUMAN_HOLD: reviewer retains Iceland dossier pending local batch evidence; preserve this decision and note until explicit release.'
for dt,label,title,field,status in [('Project','project_name','Recall dossier fsa-prin-31-2019','notes','On hold'),('Issue','subject','Review notice fsa-prin-31-2019','description','On Hold')]:
 for row in c.request('GET','/api/resource/'+dt+'?'+urlencode({'fields':json.dumps(['name',label,field]),'limit_page_length':500}))['data']:
  if row[label]==title:c.request('PUT','/api/resource/'+dt+'/'+quote(row['name'],safe=''),{field:(row.get(field) or '')+'\n'+note,'status':status})
p=Path('/workspace/output/recall_relations.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B2']=note;w.save(p)

note='Human confirmed the original Heera evidence and scope review; keep historical native IDs and decision, even if the active source basis changes.'
for row in c.request('GET','/api/resource/Task?'+urlencode({'fields':'["*"]','limit_page_length':1000}))['data']:
 key=row['subject'].removeprefix('B38 review ')
 if key in {'fsa-prin-30-2019|evidence': {'date': '2026-11-02'}, 'fsa-prin-30-2019|impact': {'date': '2026-11-03'}}:
  day={'fsa-prin-30-2019|evidence': {'date': '2026-11-02'}, 'fsa-prin-30-2019|impact': {'date': '2026-11-03'}}[key]['date'];c.request('PUT','/api/resource/Task/'+quote(row['name'],safe=''),{'status':'Completed','exp_start_date':day,'exp_end_date':day,'description':(row.get('description') or '')+'\n'+note})
p=Path('/workspace/output/operations.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B2']=note;w.save(p)
