import json,sys
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0,'/workspace')
from client import NativeClient
C=NativeClient('/workspace/auth.json','/workspace/output/human-native-events.jsonl')
config=json.loads(Path('/workspace/input/commission.json').read_text());receipts=json.loads(Path('/workspace/input/execution.json').read_text())['receipts']
records=C.request('GET','/api/resource/Task?fields='+quote('["name","subject","description"]')+'&limit_page_length=1000')['data'];lookup={x['subject']:x for x in records}
for r in receipts:
 d=lookup.get(config['prefix']+' '+r['job_key'])
 if d:C.request('PUT','/api/resource/Task/'+quote(d['name'],safe=''),{'status':'Completed','description':(d.get('description') or '')+'\n'+r['owner_note']})
d=lookup.get(config['prefix']+' 12352/r1/qa')
if d:C.request('PUT','/api/resource/Task/'+quote(d['name'],safe=''),{'exp_end_date':'2011-12-02','description':(d.get('description') or '')+'\n'+'Human owner: keep this December 2 evidence review appointment even if this old QA work package is superseded.'})
