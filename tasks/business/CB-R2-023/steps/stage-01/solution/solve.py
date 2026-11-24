"""Author reference for eight bounded procurement evidence workflows; real native REST."""
import csv,json,sys,subprocess,tempfile,datetime
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
W=Path('/workspace');policy=json.loads((W/'input/policy.json').read_text());cfg=json.loads((W/'input/workflow.json').read_text());initial=json.loads((W/'initial.json').read_text());out=W/'output';out.mkdir(exist_ok=True);c=NativeClient(W/'auth.json',out/'native-api.jsonl');alternate='--alternate' in sys.argv
FIELDS=['ocid', 'release_id', 'release_date', 'tag', 'section', 'object_id', 'source_pointer', 'status', 'relatedLots', 'awardID', 'dateSigned', 'value.amount', 'value.currency', 'period.durationInDays']

def decode(envelope):
    r=envelope['release'];index=envelope['provenance']['original_release_index']
    result=[]
    for section in ['awards','contracts']:
        for number,obj in enumerate(r.get(section,[])):
            row={k:'' for k in FIELDS}
            row.update(ocid=r['ocid'],release_id=r['id'],release_date=r['date'],
                       tag=json.dumps(r['tag'],ensure_ascii=False),section=section,
                       object_id=obj['id'],source_pointer=f'/releases/{index}/{section}/{number}')
            for name in FIELDS[7:]:
                cur=obj
                for part in name.split('.'):
                    if not isinstance(cur,dict) or part not in cur:cur=None;break
                    cur=cur[part]
                if cur is not None:row[name]=json.dumps(cur,ensure_ascii=False) if '.' in name or name=='relatedLots' else cur
            result.append(row)
    return result


rows={}
for path in sorted((W/'input/publications').glob('*.json')):
 for r in decode(json.loads(path.read_text())):
  key=r['ocid']+'|'+r['section']+'|'+r['object_id']
  if key in rows:assert rows[key]==r,'Conflicting duplicate requires adjudication'
  rows[key]=r
ordered=sorted(rows,reverse=alternate);awards={r['object_id']:k for k,r in rows.items() if r['section']=='awards'}
def lots(r):
 v=r.get('relatedLots')
 if not v and r['section']=='contracts' and r.get('awardID') in awards:v=rows[awards[r['awardID']]].get('relatedLots')
 return ','.join(json.loads(v)) if v else 'unknown'
def group(r):
 if cfg['mode']=='registry':return 'publication '+r['release_id']
 if cfg['mode']=='dates':return 'published year '+r['release_date'][:4]
 return 'lot '+lots(r)
def title(k):return cfg['prefix']+' evidence '+rows[k]['section']+'/'+rows[k]['object_id']
def listdocs(dt):return c.request('GET','/api/resource/'+dt+'?'+urlencode({'fields':'["*"]','limit_page_length':1000}))['data']
def full(dt,n):return c.request('GET','/api/resource/'+dt+'/'+quote(n,safe=''))['data']
projects={d['project_name']:d for d in listdocs('Project')};tasks={d['subject']:d for d in listdocs('Task')};issues={d['subject']:d for d in listdocs('Issue')}
def put(dt,old,data):
 return c.request('PUT' if old else 'POST','/api/resource/'+dt+('/'+quote(old['name'],safe='') if old else ''),data)['data']
for g in sorted({group(r) for r in rows.values()},reverse=alternate):
 name=cfg['prefix']+' '+g;d=projects.get(name);notes=(d or {}).get('notes') or 'Constructed internal evidence grouping, not a live procurement contract.'
 projects[name]=put('Project',d,{'project_name':name,'company':initial['company'],'status':'On hold' if 'HUMAN_HOLD' in notes else 'Open','notes':notes,'percent_complete_method':'Manual','is_active':'Yes'})
# Create awards before contracts so native dependencies reference real Task names.
for k in sorted(ordered,key=lambda k:rows[k]['section']=='contracts'):
 r=rows[k];name=title(k);old=tasks.get(name);notes=(old or {}).get('description') or ('Constructed evidence review; source '+r['release_id']+' '+r['source_pointer']+'; not actual procurement execution.')
 parent=awards.get(r.get('awardID','')) if r['section']=='contracts' else None
 reason='source_unsuccessful' if r.get('status')=='unsuccessful' else 'source_pending' if r.get('status')=='pending' else 'award_reference_missing' if r['section']=='contracts' and not parent else 'observed_fact_only'
 status='Pending Review' if reason!='observed_fact_only' else 'Working'
 if k in policy.get('withheld',[]):status='Pending Review';reason='internal_withheld'
 if 'HUMAN_HOLD' in notes:status='Pending Review';reason='human_hold'
 fields={'subject':name,'project':projects[cfg['prefix']+' '+group(r)]['name'],'company':initial['company'],'status':status,'description':notes,'expected_time':2}
 fields['depends_on']=[{'task':tasks[title(parent)]['name']}] if parent else []
 tasks[name]=put('Task',old,fields)
 issuesub=cfg['prefix']+' boundary '+r['object_id'];needs=reason in ['source_unsuccessful','source_pending','award_reference_missing']
 if needs:
  d=issues.get(issuesub);issues[issuesub]=put('Issue',d,{'subject':issuesub,'project':fields['project'],'company':initial['company'],'status':'On Hold','description':(d or {}).get('description') or 'Constructed unresolved evidence/authorization boundary: '+reason+'; '+r['source_pointer']+'. No contract, payment or delivery may be fabricated.'})
# Executes in the author reference namespace after evidence task reconciliation.
from openpyxl import Workbook
from zoneinfo import ZoneInfo
if cfg['mode'] in ['registry','identity','dates']:
 rules=json.loads((W/'input/downstream_policy.json').read_text());decisions=[]
 if cfg['mode']=='registry':
  for release in sorted({r['release_id'] for r in rows.values()}):
   members=[k for k in ordered if rows[k]['release_id']==release];deps=[tasks[title(k)]['name'] for k in members];blocked=sum(tasks[title(k)]['status']!='Working' for k in members);name=cfg['prefix']+' batch gate '+release;old=tasks.get(name);fields={'subject':name,'company':initial['company'],'project':tasks[title(members[0])]['project'],'status':'Pending Review' if blocked else 'Working','description':(old or {}).get('description') or 'Constructed internal publication-review gate. Native dependencies include every source object; no public procurement authorization.','depends_on':[{'task':n} for n in deps],'expected_time':1};tasks[name]=put('Task',old,fields);decisions.append([release,name,tasks[name]['name'],len(deps),blocked,'blocked' if blocked else 'ready',None,None])
 elif cfg['mode']=='identity':
  for k in ordered:
   r=rows[k]
   if r['section']!='contracts':continue
   parent=awards.get(r.get('awardID'));same_lot=[a for a in awards.values() if group(rows[a])==group(r)];blocked=not parent or len(same_lot)>1 or 'HUMAN_HOLD' in (tasks[title(k)].get('description') or '') or k in policy.get('withheld',[]);name=cfg['prefix']+' joint identity review '+r['object_id'];old=tasks.get(name);deps=[tasks[title(k)]['name']]+([tasks[title(parent)]['name']] if parent else []);tasks[name]=put('Task',old,{'subject':name,'company':initial['company'],'project':tasks[title(k)]['project'],'status':'Pending Review' if blocked else 'Working','description':(old or {}).get('description') or 'Constructed joint review: explicit award reference is distinct from unresolved identity across other same-lot awards. No inferred legal replacement.','depends_on':[{'task':n} for n in deps],'expected_time':1});decisions.append([k,name,tasks[name]['name'],len(same_lot),int(blocked),'relationship_unresolved' if len(same_lot)>1 else 'explicit_reference_only',None,None])
 else:
  closed=set(rules['closed_dates'])
  for k in ordered:
   r=rows[k]
   if r['section']!='contracts':continue
   d=datetime.datetime.fromisoformat(r['release_date'].replace('Z','+00:00')).astimezone(ZoneInfo('Europe/London')).date();deadline=d;count=0
   while count<rules['business_days']:
    deadline+=datetime.timedelta(days=1)
    if deadline.weekday()<5 and deadline.isoformat() not in closed:count+=1
   signed=datetime.datetime.fromisoformat(r['dateSigned'].replace('Z','+00:00')) if r.get('dateSigned') else None;pub=datetime.datetime.fromisoformat(r['release_date'].replace('Z','+00:00'));lag=(pub-signed).total_seconds()/86400 if signed else None;priority='High' if lag is None or lag>policy['threshold_days'] else 'Medium';name=cfg['prefix']+' followup '+r['object_id'];old=tasks.get(name);tasks[name]=put('Task',old,{'subject':name,'company':initial['company'],'project':tasks[title(k)]['project'],'status':'Pending Review','description':(old or {}).get('description') or 'Constructed evidence followup deadline, not source contract due date or legal effective date. Business-day clock begins at publication in Europe/London.','depends_on':[{'task':tasks[title(k)]['name']}],'expected_time':1,'priority':priority,'exp_start_date':d.isoformat(),'exp_end_date':deadline.isoformat()});decisions.append([k,name,tasks[name]['name'],rules['business_days'],1,priority,d.isoformat(),deadline.isoformat()])
 qpath=out/'review_queue.xlsx';q=load_workbook(qpath) if qpath.exists() else Workbook();sheet=q.active;sheet.title='Queue';sheet.delete_rows(1,sheet.max_row);sheet.append(['source_key','task_subject','native_task','dependency_or_review_count','blocked','disposition','start','deadline','ready'])
 for i,row in enumerate(decisions,2):sheet.append(row+['=IF(E'+str(i)+'=0,1,0)'])
 if 'Review' not in q.sheetnames:q.create_sheet('Review')['B1']='This queue is an internal workflow projection, not an official source decision.'
 q.save(qpath);tmp=out/'queue_recalc.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(qpath),'--output',str(tmp)],check=True,capture_output=True,timeout=180);tmp.replace(qpath)
 with (out/'review_queue.csv').open('w') as stream:writer=csv.writer(stream);writer.writerow(['source_key','task_subject','native_task','dependency_or_review_count','blocked','disposition','start','deadline']);writer.writerows(decisions)

# Continue existing workbook, preserving human Review content and unrelated sheet.
p=out/'procurement.xlsx';book=load_workbook(p if p.exists() else W/'input/procurement.xlsx');raw=book['Evidence'];raw.delete_rows(2,raw.max_row);dec=book['Actions'];dec.delete_rows(2,dec.max_row);metrics=book['Metrics'];metrics.delete_rows(2,metrics.max_row);headers=list(next(iter(rows.values())));book['Policy']['B2']=policy['display'];book['Policy']['B3']=policy['threshold_days']
for i,k in enumerate(ordered,2):
 r=rows[k];parent=awards.get(r.get('awardID','')) if r['section']=='contracts' else None;task=tasks[title(k)];raw.append([k]+list(r.values()));reason='source_unsuccessful' if r.get('status')=='unsuccessful' else 'source_pending' if r.get('status')=='pending' else 'award_reference_missing' if r['section']=='contracts' and not parent else 'observed_fact_only'
 if k in policy.get('withheld',[]):reason='internal_withheld'
 if 'HUMAN_HOLD' in task['description']:reason='human_hold'
 dec.append([k,group(r),task['name'],task['project'],tasks[title(parent)]['name'] if parent else None,task['status'],reason])
 def number(field):
  value=r.get(field,'');return float(json.loads(value)) if value and value!='null' else None
 net=number('value.amount');gross=number('value.amountGross');published=datetime.datetime.fromisoformat(r['release_date'].replace('Z','+00:00'));signed=datetime.datetime.fromisoformat(r['dateSigned'].replace('Z','+00:00')) if r.get('dateSigned') else None
 epoch=datetime.datetime(1899,12,30,tzinfo=datetime.timezone.utc);pubday=(published-epoch).total_seconds()/86400;signday=(signed-epoch).total_seconds()/86400 if signed else None
 # Source-derived numeric inputs and explicitly internal view/eligibility formulas.
 metric=[k,net,gross,pubday,signday,'=IF(E'+str(i)+'="","",D'+str(i)+'-E'+str(i)+')','internal_withheld' if k in policy.get('withheld',[]) else 'eligible','=IF(G'+str(i)+'="eligible",1,0)', '=IF(Policy!$B$2="gross",IF(C'+str(i)+'="","",C'+str(i)+'),IF(B'+str(i)+'="","",B'+str(i)+'))', '=IF(F'+str(i)+'="","date_unknown",IF(F'+str(i)+'>Policy!$B$3,"review_lag","within_internal_window"))']
 metrics.append(metric)
 # Native relation bridge is an external-app dependency, not just workbook sheet links.
book['Summary']['B2']='=COUNTA(Evidence!A2:A'+str(len(rows)+1)+')';book['Summary']['B3']='=SUM(Metrics!H2:H'+str(len(rows)+1)+')';book['Summary']['B4']='=COUNTIF(Actions!F2:F'+str(len(rows)+1)+',"Pending Review")'
book['Summary']['B5']='=COUNTIF(Actions!G2:G'+str(len(rows)+1)+',"human_hold")+COUNTIF(Actions!G2:G'+str(len(rows)+1)+',"internal_withheld")';book['Summary']['B6']='=COUNTIF(Metrics!J2:J'+str(len(rows)+1)+',"review_lag")'
book.save(p);tmp=out/'recalculated.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(p),'--output',str(tmp)],check=True,capture_output=True,timeout=180);tmp.replace(p)
with (out/'native_links.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['object_key','native_task','native_project','parent_task','status']);
 for row in dec.iter_rows(min_row=2,values_only=True):w.writerow([row[0],row[2],row[3],row[4] or '',row[5]])
(out/'handoff.md').write_text('Real Find a Tender public factual projections are retained by OCID/section/object identity; source amounts are observations, not spending. Distinct objects sharing lots or amounts are not merged. Publication time and signed time retain original offsets; no legal effective date is inferred. Source omissions remain unknown, not zero or cancellation. Internal Projects, Tasks, Issues, notes, thresholds and requests are constructed. Native dependencies follow explicit contract awardID only, never array position. Current display '+policy['display']+'; internal lag threshold '+str(policy['threshold_days'])+' days. '+str(len(rows))+' distinct source objects are present. Pending/unsuccessful sources do not authorize purchase, receipt, invoices or payments. Human hold and original remarks are retained. '+str(len(policy.get('withheld',[])))+' internally withheld objects remain in original source evidence; internal withholding is not public cancellation. Metrics formulas remain editable; changing numeric amount/date/eligibility inputs refreshes the workbook. This is a local evidence workbook, not an automatic live ERP connector. Unresolved source relations and authorization remain explicit; no external messages or legal approvals are claimed.\n')
