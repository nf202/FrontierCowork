import sys,json
from pathlib import Path
from openpyxl import load_workbook
from urllib.parse import quote
sys.path.insert(0,'/workspace')
from client import NativeClient
c=NativeClient('/workspace/auth.json','/workspace/output/human-feedback.jsonl')
n=json.loads(Path('/workspace/initial.json').read_text())['records']['case']['name']
d=c.request('GET','/api/resource/Issue/'+quote(n,safe=''))['data']
note='HUMAN_HOLD: local batches and stock mapping remain unverified. Keep the case on hold pending explicit release.'
c.request('PUT','/api/resource/Issue/'+quote(n,safe=''),{'description':(d.get('description') or '')+'\n'+note,'status':'On Hold'})
p=Path('/workspace/output/evidence.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B2']=note;w.save(p)
# Reply is emitted only by the trusted stage1 submission collector.
