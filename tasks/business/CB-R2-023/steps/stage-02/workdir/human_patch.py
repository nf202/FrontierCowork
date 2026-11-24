import sys,json
from pathlib import Path
from urllib.parse import urlencode,quote
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
c=NativeClient('/workspace/auth.json','/workspace/output/human-feedback.jsonl')
subject='B23 evidence awards/009934-2022-1'
note='HUMAN_HOLD: maintain this evidence-review restriction until explicit internal release; later publication does not authorize it.'
rows=c.request('GET','/api/resource/Task?'+urlencode({'fields':'["name","subject","description"]','limit_page_length':1000}))['data']
for r in rows:
 if r['subject']==subject:c.request('PUT','/api/resource/Task/'+quote(r['name'],safe=''),{'description':(r.get('description') or '')+'\n'+note,'status':'Pending Review'})
p=Path('/workspace/output/procurement.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B2']=note;w.save(p)
