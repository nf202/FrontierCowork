#!/usr/bin/env python3
"""Independent public-only lifecycle specification. No author solver/scorer imports."""
import csv,hashlib,json,argparse,io
from decimal import Decimal
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('--task',required=True);parser.add_argument('--output',required=True);args=parser.parse_args();TASK=Path(args.task)
reads={}
def read(p):
 b=p.read_bytes();reads[str(p.relative_to(TASK))]=hashlib.sha256(b).hexdigest();return b.decode()
def js(p):return json.loads(read(p))
def rows(p):return list(csv.DictReader(io.StringIO(read(p))))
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

# Archive extension independently derived from the public prose contract.
read(TASK/'public/archive_contract.md')
fields=['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate']
archive={};source_hashes={};archive_stages=[]
for sn in range(9,13):
 w=TASK/f'steps/stage-{sn:02}/workdir';read(w/'stage_instruction.md')
 policy=js(w/'archive_policy.json');acks=js(w/'archive_acknowledgements.json')['records']
 for p in sorted((w/'quarters').glob('*.csv')):
  material=rows(p);h=reads[str(p.relative_to(TASK))]
  assert p.name not in source_hashes or source_hashes[p.name]==h
  source_hashes[p.name]=h
  for row in material:
   key=row['source_file']+'/'+row['source_row'];assert key not in archive or archive[key]==row
   archive[key]=row
 accepted={a['source_key']:a for a in acks if a.get('approved') is True and a.get('role')=='archive_lead' and a.get('scope')=='retained_encoding_damage' and a['source_key'] in archive and archive[a['source_key']]['source_encoding_warning']}
 record={}
 for key,row in archive.items():
  r={k:row[k] for k in ['source_file','source_row']+fields+['publisher_row_number','notice_id','notice_family']}
  r.update(source_key=key,encoding_warning=row['source_encoding_warning'],unknown_group=int(not row['notice_family']),marker_present=int('*' in row['DescriptionOfIncident']),encoding_unresolved=int(bool(row['source_encoding_warning']) and key not in accepted))
  record[key]=r
 quarters={}
 for file in sorted(source_hashes):
  rr=[r for r in record.values() if r['source_file']==file];unknown=sum(r['unknown_group'] for r in rr);encoding=sum(r['encoding_unresolved'] for r in rr);marker=sum(r['marker_present'] for r in rr)
  hours=Decimal(str(policy['base_hours']))+unknown*Decimal(str(policy['unknown_groups_hours']))+encoding*Decimal(str(policy['encoding_unresolved_hours']))+marker*Decimal(str(policy['marker_rows_hours']))
  quarters[file]={'rows':len(rr),'unknown_groups':unknown,'encoding_unresolved':encoding,'marker_rows':marker,'review_hours':str(hours),'status':'Pending Review' if unknown+encoding+marker else 'Open'}
 crosswalk={}
 for notice,row in notices.items():
  match=[r for r in record.values() if all(r[k]==row[k] for k in fields)];assert len(match)<=1
  crosswalk[notice]={'archive_state':'matched' if match else 'not_received','source_file':match[0]['source_file'] if match else '', 'source_row':match[0]['source_row'] if match else '', 'current_internal_basis':result[-1]['basis'][row['notice_family']]}
 archive_stages.append({'stage':sn,'records':record,'quarters':quarters,'accepted':{key:{'source_key':key,'decision_id':a['id'],'scope':a['scope']} for key,a in accepted.items()},'crosswalk':crosswalk,'source_sha256':source_hashes.copy(),'policy':policy,'policy_sha256':reads[str((w/'archive_policy.json').relative_to(TASK))]})
output={'scope':'Public-only independent reference: inherited eight-phase independent lifecycle derivation plus independently derived four-phase archive extension. No author/scorer imports, native calls or feature acceptance.','input_sha256':reads,'base_stages':result,'archive_stages':archive_stages}
Path(args.output).write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
