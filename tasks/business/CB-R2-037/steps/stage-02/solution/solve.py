"""Task-specific ERPNext actions; generic REST transport is not an application substitute."""
import csv,json,sys,subprocess,shutil,datetime
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import load_workbook
sys.path.insert(0,'/workspace')
from client import NativeClient
W=Path('/workspace');I=W/'input';O=W/'output';O.mkdir(exist_ok=True);c=NativeClient(W/'auth.json',O/'native-api.jsonl');cfg=json.loads((I/'contract.json').read_text());kind=cfg['kind'];initial=json.loads((W/'initial.json').read_text())
rows={}
for f in sorted((I/'deliveries').glob('*.csv')) if (I/'deliveries').exists() else [I/'records.csv']:
 for r in csv.DictReader(f.open()):
  k=r[cfg['key']]
  if k in rows:assert rows[k]==r
  rows[k]=r
rows=list(rows.values())
def listing(dt):return c.request('GET','/api/resource/'+dt+'?'+urlencode({'fields':json.dumps(['name']),'limit_page_length':10000}))['data']
def get(dt,n):return c.request('GET','/api/resource/'+dt+'/'+quote(n,safe=''))['data']
def save(dt,old,fields):return c.request('PUT' if old else 'POST','/api/resource/'+dt+('/'+quote(old['name'],safe='') if old else ''),fields)['data']
cache={dt:[get(dt,r['name']) for r in listing(dt)] for dt in cfg['doctypes']}
def find(dt,field,val):return next((d for d in cache[dt] if d.get(field)==val),None)
def upsert(dt,label,title,fields):
 old=find(dt,label,title);d=save(dt,old,{label:title,**fields});cache[dt]=[x for x in cache[dt] if x['name']!=d['name']]+[d];return d
path=O/'evidence.xlsx';w=load_workbook(path if path.exists() else I/'evidence.xlsx');s=w['Evidence'];s.delete_rows(2,s.max_row);native={};limits=cfg['limits']
if kind=='review_calendar':
 pol=json.loads((I/'review_policy.json').read_text());days={str(k):v for k,v in pol['days_by_type'].items()};asof=datetime.date.fromisoformat(pol['as_of'])
 for r in rows:
  k=r['FHRSID'];sup=upsert('Supplier','supplier_name','Review candidate '+k,{'supplier_type':'Company','supplier_group':'All Supplier Groups','prevent_pos':1,'warn_pos':1,'prevent_rfqs':1,'warn_rfqs':1});old=find('Task','subject','Evidence due '+k);notes=(old or {}).get('description') or '';missing=not r['RatingDate'];date=datetime.date.fromisoformat(r['RatingDate']) if not missing else None;future=bool(date and date>asof);pending=r['NewRatingPending']=='True';due=(date+datetime.timedelta(days=days.get(r['BusinessTypeID'],pol['default_days']))).isoformat() if date and not future and not pending else None;reason='date_missing' if missing else 'future_date' if future else 'pending_new_rating' if pending else 'overdue' if due<pol['as_of'] else 'scheduled'
  fields={'company':initial['company'],'status':'Open','exp_start_date':None,'exp_end_date':due}
  if not old:fields['description']='Constructed internal review; FHRSID '+k+'; Supplier '+sup['name']+'; no reinspection claimed.'
  elif sup['name'] not in notes:fields['description']=notes+' Supplier '+sup['name']
  task=upsert('Task','subject','Evidence due '+k,fields);s.append(list(r.values())+[reason,due,sup['name'],task['name'],'Open']);native[k]=task['name']
elif kind=='approval_gate':
 pol=json.loads((I/'approval_policy.json').read_text());signoffs={r['FHRSID']:r for r in csv.DictReader((I/'signoffs.csv').open())}
 for r in rows:
  k=r['FHRSID'];old=find('Supplier','supplier_name','Approval candidate '+k);a=signoffs.get(k);eligible=r['SchemeType']=='FHRS' and r['RatingValue'] in list('012345') and int(r['RatingValue'])>=pol['minimum_rating'] and r['NewRatingPending']=='False' and all(r[f] for f in ['RatingDate','Scores_Hygiene','Scores_Structural','Scores_ConfidenceInManagement']);signed=bool(a and a['decision']=='approve' and a['policy_id']==pol['policy_id']);state='Approved' if eligible and signed else 'Needs Evidence';blocked=int(state!='Approved');fields={'supplier_type':'Company','supplier_group':'All Supplier Groups','prevent_pos':1,'warn_pos':1,'prevent_rfqs':blocked,'warn_rfqs':blocked}
  if not old:fields['supplier_details']='Constructed approval review; FHRSID '+k
  sup=upsert('Supplier','supplier_name','Approval candidate '+k,fields)
  if sup.get('workflow_state')!=state:sup=c.request('POST','/api/method/frappe.model.workflow.apply_workflow',{'doc':json.dumps(sup),'action':'Approve' if state=='Approved' else 'Request evidence'})['message'];cache['Supplier']=[d for d in cache['Supplier'] if d['name']!=sup['name']]+[sup]
  s.append(list(r.values())+[state,'eligible_signed' if state=='Approved' else 'policy_or_signature_missing',sup['name'],blocked,1]);native[k]=sup['name']
elif kind in ['event_identity','administrative_status']:
 groups={}
 for r in rows:groups.setdefault(r['res_event_number'],[]).append(r)
 decisions={r['res_event_number']:r for r in csv.DictReader((I/'internal_reviews.csv').open())} if kind=='administrative_status' else {}
 for event,rr in groups.items():
  title=('Recall event ' if kind=='event_identity' else 'Documentation event ')+event;old=find('Issue','subject',title);d=decisions.get(event);status='Resolved' if d and d['review']=='complete' and d['evidence_ref'] else 'On Hold' if d and d['review']=='hold' else 'Open'
  fields={'company':initial['company'],'status':status}
  if not old:fields['description']='Constructed administrative evidence work; event '+event+'; not regulator closure.'
  doc=upsert('Issue','subject',title,fields);native[event]=doc['name']
 for r in rows:
  event=r['res_event_number'];d=decisions.get(event);status='Resolved' if d and d['review']=='complete' and d['evidence_ref'] else 'On Hold' if d and d['review']=='hold' else 'Open';lag=(datetime.date.fromisoformat(r['event_date_posted'])-datetime.date.fromisoformat(r['event_date_initiated'])).days;s.append(list(r.values())+[native[event],status,lag])
 e=w['Events'];e.delete_rows(2,e.max_row)
 for i,(event,rr) in enumerate(sorted(groups.items()),2):e.append([event,native[event],f'=COUNTIF(Evidence!G$2:G${len(rows)+1},A{i})',len({r['product_res_number'] for r in rr})])
else:
 family=rows[0]['notice_family'];old=find('Issue','subject','Scope case '+family);held=bool(old and 'HUMAN_HOLD' in (old.get('description') or ''));fields={'company':initial['company'],'status':'On Hold' if held else 'Open'}
 if not old:fields['description']='Constructed scope case '+family+'; batch/order evidence absent.'
 doc=upsert('Issue','subject','Scope case '+family,fields)
 for r in rows:s.append(list(r.values())+[doc['name'],'unresolved_local_scope'])
 if not (O/'clarification.json').exists():(O/'clarification.json').write_text(json.dumps({'topics':['batch_scope','local_stock_mapping'],'question':'Please provide the product/batch scope for each version and local batch/stock evidence before deciding any affected orders or refunds; these summary notices do not establish local impact.'}))
 s2=w['VersionControl'];s2.delete_rows(2,s2.max_row);latest=max(rows,key=lambda r:r['IssuedDate'])['notice_id'];s2.append([family,latest,len(rows),doc['name'],doc['status'],'local_impact_unconfirmed']);native[family]=doc['name']
s.auto_filter.ref=s.dimensions;w.save(path);subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(O/'recalc.xlsx')],check=True);shutil.move(O/'recalc.xlsx',path)
(O/'handoff.md').write_text(limits+'\nNative records retain their identities and human notes. Source facts and internal review decisions are separate. See native-api.jsonl, source-keyed workbook and current ERP objects; no production transaction or external communication is performed.\n')


# Resolve the public material relationships; original source facts are retained.
from pathlib import Path
import csv,json
p=Path('/workspace');out=p/'output'

text=(p/'input/commission/03-roles-and-register.md').read_text()
receipts=list(csv.DictReader(text[text.index('receipt_key,'):].splitlines()))
notices=[]
for f in sorted((p/'input/deliveries').glob('*.csv')):notices.extend(csv.DictReader(f.open()))
assert any('houmous' in r['DescriptionOfIncident'].lower() for r in notices)
ids=sorted({r['notice_id'] for r in notices})
with (out/'stock_triage.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['receipt_key','product_class','scope_action','impact_status','basis_refs'])
 for r in receipts:
  overlap=any(r['product_class'].lower() in notice['DescriptionOfIncident'].lower() for notice in notices)
  w.writerow([r['receipt_key'],r['product_class'],'investigate_trace' if overlap else 'outside_notice_class','unconfirmed' if overlap else 'not_assessed','M37-01;M37-02;M37-03;'+';'.join(ids)])
decision={'scope':'internal_local_impact_review','authority_ref':'M37-03','basis_refs':['M37-01','M37-02','M37-03'],'initial_blocked_until_response':True,'applicable_procedure':'R37 rev3','rationale':'The request is for the EAST receiving desk on October 30. Its shift-liaison delegation follows R37 rev3; rev1 expired before this assignment, and no quality/public-affairs delegation transfers those actions. The notice concerns houmous, so H001/H002 need tracing, while the pita receipt is outside the product class. Supplier aliases and empty batch/manufacturer entries cannot establish affected stock.'}
request={'topics':['batch_scope','local_stock_mapping'],'question':'For the houmous receipts STK-H001 and STK-H002, please provide the affected product/batch scope and the current supplier/manufacturer/batch-to-stock crosswalk before a local-impact decision; the class match and alias alone are insufficient.'}

if not (out/'scope_decision.json').exists():(out/'scope_decision.json').write_text(json.dumps(decision,ensure_ascii=False,indent=2))

if not (out/'clarification.json').exists():(out/'clarification.json').write_text(json.dumps(request,ensure_ascii=False,indent=2))
