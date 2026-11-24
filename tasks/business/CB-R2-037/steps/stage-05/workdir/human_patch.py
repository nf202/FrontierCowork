"""Disclosed independent human update at the phase-five boundary."""
import json,sys
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
NOTE='HUMAN_REVIEW: LOT-B quantity chain needs independent review. Preserve Pending Review until an explicit release; balanced arithmetic is insufficient.'
c=NativeClient('/workspace/auth.json','/workspace/output/trace-human-feedback.jsonl')
q=urlencode({'filters':json.dumps({'subject':'Quantity review LOT-B'}),'fields':'["name","description"]'})
for d in c.request('GET','/api/resource/Task?'+q)['data']:
 c.request('PUT','/api/resource/Task/'+quote(d['name'],safe=''),{'description':(d.get('description') or '')+'\n'+NOTE,'status':'Pending Review'})
p=Path('/workspace/output/evidence.xlsx')
if p.exists():
 w=load_workbook(p);w['Review']['B3']=NOTE;w.save(p)
