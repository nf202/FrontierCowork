from pathlib import Path
import json,sys
from urllib.parse import quote,urlencode
from openpyxl import load_workbook
from openpyxl.comments import Comment
sys.path.insert(0,'/workspace')
from client import NativeClient
W=Path('/workspace');client=NativeClient(W/'auth.json',W/'output/human-feedback-trace.jsonl')
rows=client.request('GET','/api/resource/Task?'+urlencode({'fields':'["name","subject","description"]','limit_page_length':1000}))['data']
for r in rows:
 if r['subject']=='B38 archive product-recalls-and-withdrawals-april-2016-to-june-2016-quarter-1.csv':client.request('PUT','/api/resource/Task/'+quote(r['name']),{'description':(r.get('description') or '')+'\n'+'Archive lead: preserve this original quarter and its literal unknown identifiers; a quality acknowledgement cannot establish affected stock.'})
p=W/'output/archive_quality.xlsx'
if p.exists():
 w=load_workbook(p);w['Review']['B2']='Archive lead: preserve this original quarter and its literal unknown identifiers; a quality acknowledgement cannot establish affected stock.'
 for n in range(2,w['Quarters'].max_row+1):
  if w['Quarters'].cell(n,1).value=='product-recalls-and-withdrawals-april-2016-to-june-2016-quarter-1.csv':
   w['Quarters'].cell(n,9,'Archive lead: preserve this original quarter and its literal unknown identifiers; a quality acknowledgement cannot establish affected stock.');w['Quarters'].cell(n,9).comment=Comment('Keep the source observation unchanged. Archive triage is not a public recall disposition.','Archive lead')
 w.save(p)
