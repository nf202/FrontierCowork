"""Author reference for native evidence-relationship repair; only public inputs read."""
import csv,json,sys,subprocess,os
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import Workbook,load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
os.environ['MAX_CONCURRENCY']='2';os.environ['SAL_DISABLE_OPENCL']='1'
w=Path('/workspace');out=w/'output';out.mkdir(exist_ok=True);initial=json.loads((w/'initial.json').read_text());policy=json.loads((w/'input/policy.json').read_text());client=NativeClient(w/'auth.json',out/'native-api.jsonl');alternate='--alternate' in sys.argv
rows={}
for file in sorted((w/'input/deliveries').glob('delivery-*.csv')):
 for r in csv.DictReader(file.open()):
  if r['notice_id'] in rows:assert rows[r['notice_id']]==r,'Conflicting receipt requires human resolution'
  rows[r['notice_id']]=r
withheld=set()
review_file=w/'input/internal_reviews.json'
if review_file.exists():withheld={r['notice_id'] for r in json.loads(review_file.read_text())['decisions'] if r['eligibility']=='internal_qa_withheld'}
records=sorted(rows.values(),key=lambda r:(r['IssuedDate'],r['notice_id']),reverse=alternate)
def listing(dt):
 q=urlencode({'fields':json.dumps(['name','project_name' if dt=='Project' else 'subject']),'limit_page_length':500});return client.request('GET','/api/resource/'+dt+'?'+q)['data']
def get(dt,name):return client.request('GET','/api/resource/'+dt+'/'+quote(name,safe=''))['data']
def put(dt,name,data):return client.request('PUT','/api/resource/'+dt+'/'+quote(name,safe=''),data)['data']
def post(dt,data):return client.request('POST','/api/resource/'+dt,data)['data']
projects={r['project_name']:get('Project',r['name']) for r in listing('Project')};issues={r['subject']:get('Issue',r['name']) for r in listing('Issue')};bindings={};issuebindings={}
for family in sorted({r['notice_family'] for r in records},reverse=alternate):
 title='Recall dossier '+family;p=projects.get(title);held=bool(p and 'HUMAN_HOLD' in (p.get('notes') or ''));fields={'project_name':title,'company':initial['company'],'status':'On hold' if held else 'Open','is_active':'Yes','percent_complete_method':'Manual'}
 if p:p=put('Project',p['name'],fields)
 else:fields['notes']='Constructed internal dossier; public notice family '+family+'; no batch/customer impact evidence.';p=post('Project',fields)
 bindings[family]=p
for row in records:
 key=row['notice_id'];title='Review notice '+key;old=issues.get(title);manual=bool(old and 'HUMAN_HOLD' in (old.get('description') or ''));status='On Hold' if key in withheld or manual else 'Open';fields={'subject':title,'project':bindings[row['notice_family']]['name'],'company':initial['company'],'status':status}
 if old:doc=put('Issue',old['name'],fields)
 else:fields['description']='Constructed evidence-review work item; original notice '+key+' at '+row['LinkToNotice']+'; public summary is not local stock evidence.';doc=post('Issue',fields)
 issuebindings[key]=doc
book=out/'recall_relations.xlsx'
if book.exists():wb=load_workbook(book)
else:wb=load_workbook(w/'input/recall_relations.xlsx')
for name in ['Notices','Dossiers']:
 ws=wb[name];ws.delete_rows(1,ws.max_row)
headers=list(records[0]);wb['Notices'].append(headers+['native_issue','native_project','internal_eligibility','usable'])
for rownum,row in enumerate(records,2):
 eligibility='internal_qa_withheld' if row['notice_id'] in withheld else 'eligible';formula=f'=IF(M{rownum}="eligible",1,0)' if not alternate else f'=IF(M{rownum}<>"eligible",0,1)';wb['Notices'].append([row[k] for k in headers]+[issuebindings[row['notice_id']]['name'],bindings[row['notice_family']]['name'],eligibility,formula])
wb['Dossiers'].append(['family','original_notice','update_notice','update_usable','internal_review_basis','native_project','native_project_status'])
for i,family in enumerate(sorted(bindings,reverse=alternate),2):
 ids=[r['notice_id'] for r in records if r['notice_family']==family];update=next((k for k in ids if k.endswith('-update-1')),'');last=len(records)+1;gate=f'=SUMIF(Notices!H$2:H${last},C{i},Notices!N$2:N${last})';basis=f'=IF(D{i}=1,C{i},B{i})' if not alternate else f'=IF(D{i}<>1,B{i},C{i})';wb['Dossiers'].append([family,family,update,gate,basis,bindings[family]['name'],bindings[family]['status']])
wb.save(book);native=out/'native.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(book),'--output',str(native)],check=True);native.replace(book)
(out/'handoff.md').write_text('The five original source facts per notice remain unmodified. URL-derived families are internal dossier grouping, not proof of batch-level replacement, withdrawal, refunds or local stock impact. Native Issues are constructed evidence-review work and Project links have been repaired without recreating existing names. Human notes and holds remain. Internal QA withheld records remain in the audit trail and are excluded only from this review basis; this does not withdraw the public FSA recall. The latest eligible internal input falls back to the original when its update is withheld. Duplicate or older delivery grants no new authority. No notification, payment, refund, delivery or regulatory closure is asserted. Unknown batches, stock matching and customer evidence need separate confirmation. Workbook formulas recalculate local eligibility and basis; it is not a live two-way ERP connector.\n')
print(json.dumps({'stage':policy['stage'],'unique_notices':len(records),'dossiers':len(bindings),'alternate':alternate}))

"""Author lifecycle extension; reads public contract, receipts and native state only."""
from collections import defaultdict
rules=json.loads((w/'input/operations.json').read_text());st=rules['stage']
if st>=2:
 def listing_all(dt):
  return client.request('GET','/api/resource/'+quote(dt,safe='')+'?'+urlencode({'fields':'["*"]','limit_page_length':1000}))['data']
 tasks={r['subject']:get('Task',r['name']) for r in listing_all('Task')}
 all_to_do=listing_all('ToDo');owners=json.loads((w/'input/ownership_register.json').read_text());withdrawn={r['target'] for r in owners['records'] if r['action']=='withdraw' and r['approved'] and r['effective']<=owners['as_of']};active=[r for r in owners['records'] if r['action']=='assign' and r['approved'] and r['effective']<=owners['as_of'] and r['id'] not in withdrawn];directory={role:sorted([r for r in active if r['role']==role],key=lambda r:(r['effective'],r['signed_at'],r['id']))[-1] for role in ['evidence','impact','handoff']}
 completion={}
 for p in sorted((w/'input/events').glob('*.json')):
  event=json.loads(p.read_text())
  for x in event.get('confirmations',[]):completion[x['key']]=x
 basis={family:(family+'-update-1' if family+'-update-1' in rows and family+'-update-1' not in withheld else family) for family in bindings}
 grants=json.loads((w/'input/approval_register.json').read_text())['records'];revoked={r['target'] for r in grants if r['action']=='withdraw' and r['approved']};approved={r['notice'] for r in grants if r['action']=='approve_handoff' and r['approved'] and r['id'] not in revoked}
 if st>=6:
  title='Internal escalation-directory review';project=projects.get(title)
  if not project:project=post('Project',{'project_name':title,'company':initial['company'],'status':'Open','is_active':'Yes','percent_complete_method':'Manual','notes':'Constructed internal directory maintenance, not FSA communication.'})
  ordinary=[]
  for phase in ['reconcile_directory','handoff_directory']:
   subject='B38 operations '+phase;old=tasks.get(subject);fields={'subject':subject,'project':project['name'],'status':'Completed','expected_time':1,'exp_start_date':rules['operation_date'],'exp_end_date':rules['operation_date'],'depends_on':[{'task':ordinary[0]['name']}] if ordinary else []}
   if old:doc=put('Task',old['name'],fields)
   else:doc=post('Task',dict(fields,description='Authorized internal directory check; resolved the supplied ownership register before completing.'))
   tasks[subject]=doc;ordinary.append(doc)
  # This workbook is a maintained native document, not just a marker.
  f=out/'directory.xlsx';dw=load_workbook(f if f.exists() else w/'input/directory.xlsx');ws=dw['Directory'];ws.delete_rows(1,ws.max_row);ws.append(['role','decision_id','owner','effective','version'])
  for role,r in directory.items():ws.append([role,r['id'],r['owner'],r['effective'],r['version']])
  dw.save(f);dest=out/'directory-native.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(f),'--output',str(dest)],check=True);dest.replace(f)
 bindings_task={};statuses={};operational=[]
 for row in records:
  notice=row['notice_id'];family=row['notice_family'];p=bindings[family];prior=None
  for phase in ['evidence','impact','handoff']:
   key=notice+'|'+phase;subject='B38 review '+key;old=tasks.get(subject)
   if key in completion:status='Completed'
   elif notice!=basis[family]:status='Cancelled'
   elif p['status']=='On hold':status='Pending Review'
   elif prior and prior['status']!='Completed':status='Pending Review'
   elif phase=='handoff' and notice not in approved:status='Pending Review'
   else:status='Open'
   due=completion[key]['date'] if key in completion else rules['deadlines'].get(notice,rules['default_deadline'])
   fields={'subject':subject,'project':p['name'],'status':status,'expected_time':rules['hours'][phase],'exp_start_date':due,'exp_end_date':due,'depends_on':[{'task':prior['name']}] if prior else []}
   # Directory reconciliation is another native prerequisite for active handoff.
   if phase=='handoff' and st>=6:fields['depends_on'].append({'task':ordinary[-1]['name']})
   if old:doc=put('Task',old['name'],fields)
   else:doc=post('Task',dict(fields,description='Constructed review workflow; basis '+notice+'; '+phase+'; '+row['LinkToNotice']))
   tasks[subject]=doc;bindings_task[key]=doc;statuses[key]=status;prior=doc
   desired=directory[phase]['owner'];existing=[x for x in all_to_do if x.get('reference_type')=='Task' and x.get('reference_name')==doc['name'] and x['status']=='Open'];kept=False
   for todo in existing:
    if status=='Open' and todo['allocated_to']==desired and not kept:
     put('ToDo',todo['name'],{'date':due});kept=True
    else:put('ToDo',todo['name'],{'status':'Closed'})
   if status=='Open' and not kept:post('ToDo',{'description':'B38 dispatch '+key,'reference_type':'Task','reference_name':doc['name'],'allocated_to':desired,'date':due,'status':'Open'})
   operational.append([key,family,notice,phase,doc['name'],p['name'],bindings_task.get(notice+'|'+('evidence' if phase=='impact' else 'impact'),{}).get('name','') if phase!='evidence' else '',status,desired,due,rules['hours'][phase]])
 f=out/'operations.xlsx';ow=load_workbook(f if f.exists() else w/'input/operations.xlsx')
 for sh in ['Tasks','SourceMirror','Totals']:
  ws=ow[sh];ws.delete_rows(1,ws.max_row)
 ow['Tasks'].append(['key','family','basis','phase','native_task','native_project','predecessor_task','status','owner','deadline','hours','remaining_hours','basis_current','dependency_ready'])
 for i,row in enumerate(operational,2):
  notice=row[2];phase=row[3];parent='' if phase=='evidence' else notice+'|'+('evidence' if phase=='impact' else 'impact');last=len(operational)+1
  ow['Tasks'].append(row+[f'=IF(OR(H{i}="Completed",H{i}="Cancelled"),0,K{i})',f'=IF(C{i}=VLOOKUP(B{i},SourceMirror!A$2:B${len(basis)+1},2,0),1,0)', '=1' if not parent else f'=IF(VLOOKUP("{parent}",A$2:H${last},8,0)="Completed",1,0)'])
 ow['SourceMirror'].append(['family','active_basis','native_project'])
 for family in sorted(basis):ow['SourceMirror'].append([family,basis[family],bindings[family]['name']])
 ow['Totals'].append(['metric','value']);ow['Totals'].append(['remaining_hours',f'=SUM(Tasks!L2:L{len(operational)+1})']);ow.save(f)
 dest=out/'operations-native.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(f),'--output',str(dest)],check=True);dest.replace(f);ov=load_workbook(f,data_only=True)
 with (out/'task-register.csv').open('w',newline='') as stream:
  wr=csv.writer(stream);wr.writerows(list(ov['Tasks'].values))
 with (out/'handoff.csv').open('w',newline='') as stream:
  wr=csv.writer(stream);wr.writerow(['family','basis','native_project','held','completed_count','remaining_hours','handoff_status'])
  for family in sorted(basis):
   rr=[list(v) for v in ov['Tasks'].iter_rows(min_row=2,values_only=True) if v[1]==family];wr.writerow([family,basis[family],bindings[family]['name'],int(bindings[family]['status']=='On hold'),sum(r[7]=='Completed' for r in rr),sum(r[11] for r in rr),statuses[basis[family]+'|handoff']])
 (out/'handoff.md').write_text((out/'handoff.md').read_text()+'\nInternal task lifecycle keeps completed historical reviews while cancelling only unfinished superseded-basis work. Current-basis fallback reuses original native tasks. Handoff approval is scoped to a notice; targeted withdrawal does not revoke unrelated later decisions. Maintained directory decisions govern native ToDo recipients. Completed directory work is independently supported by directory.xlsx; it sends no message.\n')
print(json.dumps({'lifecycle_stage':st,'native_tasks':len(tasks) if st>=2 else 0}))
