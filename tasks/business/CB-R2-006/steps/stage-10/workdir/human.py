"""Disclosed human review events in actual ERPNext; handles missing prior work."""
from pathlib import Path
from urllib.parse import quote
import json,sys
from openpyxl import load_workbook
W=Path('/workspace');I=W/'input';O=W/'output';O.mkdir(exist_ok=True);sys.path.insert(0,str(W))
from client import NativeClient
C=NativeClient(W/'auth.json',O/'return-human-native.jsonl')
p=json.loads((I/'lineage_policy.json').read_text());stage=p['stage'];event={'stage':stage,'origin':'constructed_internal_relation_review','applied':False}
changes={7:('Resolved','A006-1','Human A006-1: approve122408 as an analytical hypothesis for129739; no refund proof.'),
 9:('Open','W006-1','Human W006-1: withdraw current eligibility of122408; retain priorA006-1 and seek explicit amendment.'),
 10:('Resolved','A006-2','Human A006-2: approve106313 replacing the earlier analytical choice; retainA006-1/W006-1 history.')}
if stage in changes:
    status,eid,note=changes[stage]
    docs=C.request('GET','/api/resource/Issue?fields='+quote('["name","subject"]')+'&limit_page_length=1000')['data']
    found=[r for r in docs if r['subject']=='C006 Return Evidence / 129739']
    if len(found)==1:
        name=found[0]['name'];old=C.request('GET','/api/resource/Issue/'+quote(name,safe=''))['data']
        C.request('PUT','/api/resource/Issue/'+quote(name,safe=''),{'status':status,'description':(old.get('description') or '')+'\n'+note})
        event.update(applied=True,event_id=eid,native_issue=name,status=status,note=note)
    else:event.update(blocked_reason='Expected one existing Issue for129739; none or duplicates found.')
    path=O/'return_review.xlsx'
    if path.exists():
        b=load_workbook(path)
        if 'Review' in b:b['Review'].cell({7:2,9:3,10:4}[stage],2,note);b.save(path)
if stage==10 and (O/'monthly_appendix.xlsx').exists():
    b=load_workbook(O/'monthly_appendix.xlsx');b['Review']['B2']='Human: preserve the full source totals and the original five-stage publication.';b.save(O/'monthly_appendix.xlsx')
(I/'lineage_human_event.json').write_text(json.dumps(event,indent=2)+'\n')
