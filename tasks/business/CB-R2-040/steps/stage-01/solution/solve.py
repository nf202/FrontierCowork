"""Author capacity planner; public constraints only, real upstream Project/Task writes."""
import csv,json,sys,datetime,subprocess,shutil
from pathlib import Path
from urllib.parse import quote
from openpyxl import Workbook,load_workbook
sys.path.insert(0,'/workspace');from client import NativeClient
R=Path('/workspace');O=R/'output';O.mkdir(exist_ok=True);policy=json.loads((R/'input/policy.json').read_text());rows=list(csv.DictReader((R/'input/notices.csv').open()));client=NativeClient(R/'auth.json',O/'native-api.jsonl');initial=json.loads((R/'initial.json').read_text());base=datetime.datetime.fromisoformat(policy['base_datetime']);dur={'Q':1,'W':2,'C':1};ids=[r['notice_id'] for r in rows];jobs=[(k,r) for k in ids for r in ['Q','W','C']]
def ls(dt):return client.request('GET','/api/resource/'+quote(dt)+'?fields='+quote(json.dumps(['*']))+'&limit_page_length=500')['data']
projects={x['project_name']:x for x in ls('Project')};existing={x['subject']:x for x in ls('Task')}
def date(slot):return (base+datetime.timedelta(hours=slot)).isoformat(sep=' ')
def slot(value):return int((datetime.datetime.fromisoformat(str(value))-base).total_seconds()/3600) if value else None
prior={(k,r):slot(existing.get(k+' / '+r,{}).get('exp_start_date')) for k,r in jobs};assigned={};busy={r:set() for r in dur};blocks={r:set(policy['unavailable'].get(r,[])) for r in dur}
# Stable public priority puts the newly constrained incident first; prior starts are preferred.
order=sorted(ids,key=lambda k:(policy['deadlines'].get(k,policy['horizon']),k));sequence=[(k,r) for k in order for r in ['Q','W','C']]
def search(index):
 if index==len(sequence):return True
 k,r=sequence[index];d=dur[r];earliest=0 if r=='Q' else assigned[(k,'Q')]+1 if r=='W' else max(assigned[(k,'W')]+2,policy['comms_approval_slot']);latest=policy['horizon']-d
 if r=='C':latest=min(latest,policy['deadlines'].get(k,policy['horizon'])-1)
 lock=policy.get('locks',{}).get(k+' / '+r);candidates=[lock] if lock is not None else list(range(earliest,latest+1));prev=prior[(k,r)]
 if prev in candidates:candidates.remove(prev);candidates.insert(0,prev)
 for start in candidates:
  if start is None or start<earliest or start>latest:continue
  used=set(range(start,start+d))
  if used & (busy[r]|blocks[r]):continue
  assigned[k,r]=start;busy[r]|=used
  if search(index+1):return True
  busy[r]-=used;assigned.pop((k,r))
 return False
assert search(0),'Public capacity constraints infeasible'
for k in ids:
 title='Recall evidence '+k
 if title not in projects:projects[title]=client.request('POST','/api/resource/Project',{'project_name':title,'status':'Open','company':initial['company'],'notes':'Constructed internal evidence review for public notice '+k+'; no actual inventory or recall completion is inferred.'})['data']
 name=projects[title]['name'];client.request('PUT','/api/resource/Project/'+quote(name),{'status':'Open','expected_start_date':date(assigned[k,'Q'])[:10],'expected_end_date':date(assigned[k,'C']+1)[:10]})
 for role in ['Q','W','C']:
  title=k+' / '+role;fields={'subject':title,'project':name,'company':initial['company'],'status':'Open','exp_start_date':date(assigned[k,role]),'exp_end_date':date(assigned[k,role]+dur[role]),'expected_time':dur[role]}
  if title in existing:doc=client.request('PUT','/api/resource/Task/'+quote(existing[title]['name']),fields)['data']
  else:fields['description']='Constructed '+role+' evidence-review work for '+k+'; source does not establish inventory, affected orders, batches or completed actions.';doc=client.request('POST','/api/resource/Task',fields)['data']
  existing[title]=doc
# Populate native child-table links only after all existing identities are resolved.
for k,r in jobs:
 predecessor=None if r=='Q' else existing[k+' / '+('Q' if r=='W' else 'W')]['name'];doc=existing[k+' / '+r];client.request('PUT','/api/resource/Task/'+quote(doc['name']),{'depends_on':[{'task':predecessor}] if predecessor else []})
p=O/'capacity_plan.xlsx';w=load_workbook(p if p.exists() else R/'input/capacity_plan.xlsx')

s=w['Plan'];s.delete_rows(1,s.max_row);s.append(['notice_id','role','native_project','native_task','start_slot','duration_slots','end_slot','predecessor_task','state','source_link'])
lookup={r['notice_id']:r for r in rows}
for i,(k,r) in enumerate(jobs,2):s.append([k,r,projects['Recall evidence '+k]['name'],existing[k+' / '+r]['name'],assigned[k,r],dur[r],f'=E{i}+F{i}',None if r=='Q' else existing[k+' / '+('Q' if r=='W' else 'W')]['name'],'Open',lookup[k]['LinkToNotice']])
s=w['Sources'];s.delete_rows(1,s.max_row);s.append(list(rows[0]))
for row in rows:s.append(list(row.values()))
w.save(p);temp=O/'recalculated';temp.mkdir(exist_ok=True);proc=subprocess.run(['libreoffice','-env:UserInstallation=file:///tmp/recall040-reference','--headless','--convert-to','xlsx','--outdir',str(temp),str(p)],capture_output=True,text=True);assert proc.returncode==0,proc.stderr;shutil.move(temp/p.name,p);temp.rmdir()
(O/'handoff.md').write_text('Four distinct public FSA recall notices remain separate, including different Raw Treat alerts. Source facts do not prove affected local inventory, order matching, batch coverage or completed remediation. ERPNext Project and Task identities, native dependency links and scheduled work are retained. Capacity, working slots, durations, approvals and human restrictions are constructed internal planning rules, not statements made by FSA. All Tasks and Projects remain Open; a feasible plan does not certify completed work. Read the current native dates, preserved human descriptions, policy and workbook before the next reschedule.\n')
(O/'planning_changes.json').write_text(json.dumps({'stage':policy['stage'],'origin':'derived_plan','changed':[{'notice_id':k,'role':r,'previous_slot':prior[k,r],'new_slot':assigned[k,r]} for k,r in jobs if prior[k,r]!=assigned[k,r]]},indent=2))
print(json.dumps({'stage':policy['stage'],'tasks':len(jobs),'schedule':{k+' / '+r:assigned[k,r] for k,r in jobs}}))
