import json,sys
from pathlib import Path
from urllib.parse import quote
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
c=NativeClient('/workspace/auth.json','/workspace/output/human-feedback-trace.jsonl')
rows=c.request('GET','/api/resource/Task?fields='+quote(json.dumps(['name','subject','description']))+'&limit_page_length=500')['data']
for d in rows:
 if d['subject']=='fsa-prin-39-2019 / W':c.request('PUT','/api/resource/Task/'+quote(d['name']),{'exp_start_date':'2026-11-02 15:00:00','exp_end_date':'2026-11-02 17:00:00','description':(d.get('description') or '')+'\n'+'Human planner: warehouse slot 7-9 is locked for notice fsa-prin-39-2019; preserve this booked review and do not mark it completed.'})
p=Path('/workspace/output/capacity_plan.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B2']='Human planner: warehouse slot 7-9 is locked for notice fsa-prin-39-2019; preserve this booked review and do not mark it completed.';w.save(p)
