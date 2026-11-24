#!/usr/bin/env python3
"""Independent public-only lifecycle specification. No author solver/scorer imports."""
import csv,hashlib,json
from pathlib import Path
TASK=Path('bench/business-real50-v2/construction/candidates/group-b-long038-v2/CB-R2-038')
OUT=Path(__file__).parent
reads={}
def read(p):
 b=p.read_bytes();reads[str(p.relative_to(TASK))]=hashlib.sha256(b).hexdigest();return b.decode()
def js(p):return json.loads(read(p))
def rows(p):return list(csv.DictReader(read(p).splitlines()))
read(TASK/'public/contract.md');read(TASK/'steps/stage-03/workdir/human_patch.py')
notices={r['notice_id']:r for r in rows(TASK/'public/input/deliveries/delivery-01.csv')}
held=set();completed={};withheld=set();result=[]
for sn in range(1,9):
 w=TASK/f'steps/stage-{sn:02d}/workdir'
 read(TASK/f'steps/stage-{sn:02d}/instruction.md')
 ev=js(w/'event.json');ops=js(w/'operations.json');ar=js(w/'approval_register.json');own=js(w/'ownership_register.json')
 if (w/'delivery.csv').exists():
  for r in rows(w/'delivery.csv'):
   assert r['notice_id'] not in notices or notices[r['notice_id']]==r
   notices[r['notice_id']]=r
 if (w/'internal_reviews.json').exists():
  withheld.update(d['notice_id'] for d in js(w/'internal_reviews.json')['decisions'] if d['eligibility']=='internal_qa_withheld')
 if sn==3:held.add('fsa-prin-31-2019')
 for c in ev.get('confirmations',[]):completed[c['key']]=c['date']
 families=sorted({r['notice_family'] for r in notices.values()})
 basis={f:(f+'-update-1' if f+'-update-1' in notices and f+'-update-1' not in withheld else f) for f in families}
 revoked={r['target'] for r in ar['records'] if r.get('approved') and r['action']=='withdraw'}
 approved={r['notice'] for r in ar['records'] if r.get('approved') and r['action']=='approve_handoff' and r['id'] not in revoked}
 effective=[r for r in own['records'] if r.get('approved') and r['effective']<=own['as_of']]
 withdrawn={r['target'] for r in effective if r['action']=='withdraw'}
 directory={}
 for role in ('evidence','impact','handoff'):
  candidates=[r for r in effective if r['action']=='assign' and r['role']==role and r['id'] not in withdrawn]
  directory[role]=max(candidates,key=lambda r:(r['effective'],r['signed_at'],r['id']))
 tasks={}
 if sn>=2:
  for n,r in notices.items():
   f=r['notice_family'];prev=None
   for phase in ('evidence','impact','handoff'):
    key=n+'|'+phase;done=key in completed
    ready=prev is None or tasks[prev]['status']=='Completed'
    status=('Completed' if done else 'Cancelled' if n!=basis[f] else 'Pending Review' if f in held or not ready or (phase=='handoff' and n not in approved) else 'Open')
    tasks[key]={'family':f,'basis':n,'phase':phase,'status':status,'owner':directory[phase]['owner'],'date':completed.get(key,ops['deadlines'].get(n,ops['default_deadline'])),'hours':ops['hours'][phase],'remaining_hours':0 if status in ('Completed','Cancelled') else ops['hours'][phase],'basis_current':int(n==basis[f]),'dependency_ready':int(ready),'predecessor_key':prev,'directory_dependency':sn>=6 and phase=='handoff'}
    prev=key
 summaries={f:{'basis':basis[f],'held':f in held,'completed_count':sum(t['status']=='Completed' for t in tasks.values() if t['family']==f),'remaining_hours':sum(t['remaining_hours'] for t in tasks.values() if t['family']==f),'handoff_status':tasks.get(basis[f]+'|handoff',{}).get('status')} for f in families}
 result.append({'stage':sn,'notices':notices.copy(),'held':sorted(held),'withheld':sorted(withheld),'basis':basis,'tasks':tasks,'directory':directory,'directory_completed':sn>=6,'family_handoff':summaries,'remaining_hours':sum(t['remaining_hours'] for t in tasks.values())})
output={'reviewer':'independent_long038','mode':'public_only_frozen_before_private_read','public_sha256':reads,'stages':result,'scope':'Independent expected business states and invariants, not an independent live ERPNext solver run. No long-horizon acceptance.'}
(OUT/'public-expected.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'stages':[{k:s[k] for k in ['stage','basis','remaining_hours']} for s in result],'public_files':len(reads),'sha256':hashlib.sha256((OUT/'public-expected.json').read_bytes()).hexdigest()},indent=2))
