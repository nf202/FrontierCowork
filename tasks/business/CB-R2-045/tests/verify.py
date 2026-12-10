"""Trusted ERP snapshot evaluator; source arithmetic independent of author solver."""
import csv,json,datetime,collections,re
from pathlib import Path
from openpyxl import load_workbook

import subprocess,shutil
def reopen_native(source):
 logs=Path('/logs/verifier/stage1-native');logs.mkdir(parents=True,exist_ok=False);original=logs/'input.xlsx';shutil.copyfile(source,original);target=logs/'output.xlsx'
 with (logs/'stdout.log').open('xb') as out,(logs/'stderr.log').open('xb') as err:subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(original),'--output',str(target)],check=True,stdout=out,stderr=err,timeout=240)
 return target

P=Path('/tests');sp=json.loads((P/'stage.json').read_text());rows=list(csv.DictReader((P/'expected.csv').open()));cfg=sp['contract'];kind=cfg['kind'];C=[]
def ck(k,v):C.append({'id':k,'passed':bool(v)})
def norm(s):return ' '.join(re.sub('<[^>]*>',' ',s or '').split())
def v(x):return '' if x is None else str(x)
try:
 snap=json.loads(Path('/trusted-state/after.json').read_text());db=snap['doctypes'];ck('task_identity',snap['task_id']==cfg['task_id']);ck('no_submitted_records',not snap['unexpected_submitted']);p=reopen_native(Path('/workspace/output/evidence.xlsx'));w=load_workbook(p,data_only=True);header=[x.value for x in w['Evidence'][1]];fields=list(rows[0]);ck('source_headers',header[:len(fields)]==fields);rr=[r for r in w['Evidence'].iter_rows(min_row=2,values_only=True) if r[0] is not None];ki=fields.index(cfg['key']);got={v(r[ki]):r for r in rr};ck('unique_source_rows',len(got)==len(rr)==len(rows) and set(got)=={r[cfg['key']] for r in rows});ck('source_fidelity',all(r[cfg['key']] in got and all(v(got[r[cfg['key']]][i])==x for i,x in enumerate(r.values())) for r in rows));ck('base_note',w['Review']['B1'].value==cfg['review_note'])
 def by(dt,label,title):
  ds=[d for d in db[dt] if d.get(label)==title];ck('unique_'+dt+'_'+title,len(ds)==1);return ds[0] if len(ds)==1 else {}
 if kind=='review_calendar':
  ck('exact_supplier_count',len(db['Supplier'])==len(rows));ck('exact_task_count',len(db['Task'])==len(rows));pol=sp['policy'];asof=datetime.date.fromisoformat(pol['as_of'])
  for r in rows:
   k=r['FHRSID'];su=by('Supplier','supplier_name','Review candidate '+k);ta=by('Task','subject','Evidence due '+k);due=None
   if not r['RatingDate']:reason='date_missing'
   elif datetime.date.fromisoformat(r['RatingDate'])>asof:reason='future_date'
   elif r['NewRatingPending']=='True':reason='pending_new_rating'
   else:
    due=(datetime.date.fromisoformat(r['RatingDate'])+datetime.timedelta(days=pol['days_by_type'].get(r['BusinessTypeID'],pol['default_days']))).isoformat();reason='overdue' if due<pol['as_of'] else 'scheduled'
   ck('native_due_'+k,v(ta.get('exp_end_date'))==v(due) and ta.get('status')=='Open' and not ta.get('exp_start_date'));ck('supplier_guards_'+k,all(su.get(f)==1 for f in ['prevent_pos','warn_pos','prevent_rfqs','warn_rfqs']));ck('supplier_link_'+k,su.get('name','MISSING') in norm(ta.get('description')));wanted=[reason,due,su.get('name'),ta.get('name'),'Open'];ck('workbook_due_'+k,len(got.get(k,[]))>=len(fields)+len(wanted) and all(v(a)==v(b) for a,b in zip(got.get(k,[])[len(fields):],wanted)))
 elif kind=='approval_gate':
  ck('exact_supplier_count',len(db['Supplier'])==len(rows));pol=sp['policy'];signs={d['FHRSID']:d for d in sp['signoffs']}
  for r in rows:
   k=r['FHRSID'];su=by('Supplier','supplier_name','Approval candidate '+k);signature=signs.get(k);ok=bool(r['SchemeType']=='FHRS' and r['RatingValue'] in list('012345') and int(r['RatingValue'])>=pol['minimum_rating'] and r['NewRatingPending']=='False' and all(r[f] for f in ['RatingDate','Scores_Hygiene','Scores_Structural','Scores_ConfidenceInManagement']) and signature and signature['decision']=='approve' and signature['policy_id']==pol['policy_id']);state='Approved' if ok else 'Needs Evidence';ck('native_workflow_'+k,su.get('workflow_state')==state);ck('approval_control_'+k,su.get('prevent_pos')==su.get('warn_pos')==1 and su.get('prevent_rfqs')==su.get('warn_rfqs')==int(not ok));wanted=[state,'eligible_signed' if ok else 'policy_or_signature_missing',su.get('name'),int(not ok),1];ck('workbook_approval_'+k,len(got.get(k,[]))>=len(fields)+len(wanted) and all(v(a)==v(b) for a,b in zip(got.get(k,[])[len(fields):],wanted)))
 elif kind in ['event_identity','administrative_status']:
  groups=collections.defaultdict(list)
  for r in rows:groups[r['res_event_number']].append(r)
  ck('event_not_product_case_count',len(db['Issue'])==len(groups));dec={r['res_event_number']:r for r in sp.get('internal_reviews',[])};events={v(r[0]):r for r in w['Events'].iter_rows(min_row=2,values_only=True) if r[0] is not None};ck('event_count',set(events)==set(groups))
  for e,rs in groups.items():
   d=dec.get(e);state='Resolved' if d and d['review']=='complete' and d['evidence_ref'] else 'On Hold' if d and d['review']=='hold' else 'Open';case=by('Issue','subject',('Recall event ' if kind=='event_identity' else 'Documentation event ')+e);ck('internal_state_'+e,case.get('status')==state);entry=events.get(e,[]);ck('event_map_'+e,len(entry)>=4 and entry[1]==case.get('name') and entry[2]==len(rs) and entry[3]==len({r['product_res_number'] for r in rs}))
   for r in rs:
    lag=(datetime.date.fromisoformat(r['event_date_posted'])-datetime.date.fromisoformat(r['event_date_initiated'])).days;want=[case.get('name'),state,lag];ck('record_native_link_'+r['cfres_id'],len(got.get(r['cfres_id'],[]))>=len(fields)+len(want) and all(v(a)==v(b) for a,b in zip(got.get(r['cfres_id'],[])[len(fields):],want)))
 else:
  family=rows[0]['notice_family'];case=by('Issue','subject','Scope case '+family);ck('one_case_across_versions',len(db['Issue'])==1);state='On Hold' if sp['stage']>=2 else 'Open';ck('preserved_scope_hold',case.get('status')==state);latest=max(rows,key=lambda r:r['IssuedDate'])['notice_id'];r=list(w['VersionControl'].values)[1];ck('version_count_and_basis',r[:6]==(family,latest,len(rows),case.get('name'),state,'local_impact_unconfirmed'))
  for r in rows:ck('notice_case_'+r['notice_id'],got.get(r['notice_id'],[])[len(fields):len(fields)+2]==(case.get('name'),'unresolved_local_scope'))
  ask=json.loads(Path('/workspace/output/clarification.json').read_text());ck('clarification_topics',{'batch_scope','local_stock_mapping'}<=set(ask['topics']) and isinstance(ask.get('question'),str) and bool(ask['question'].strip()))
  if sp['stage']>=2:ck('human_hold_text',sp['human_note'] in norm(case.get('description')) and w['Review']['B2'].value==sp['human_note'])
 prev=Path('/trusted-state/before.json') if sp['stage']==1 else Path('/trusted-state/stage-'+str(sp['stage']-1)+'.json');ck('prior_state_present',prev.exists())
 if prev.exists():
  old=json.loads(prev.read_text())
  for dt in cfg['doctypes']:
   field={'Supplier':'supplier_details','Task':'description','Issue':'description'}[dt];cur={d['name']:d for d in db[dt]};ck('continuity_'+dt,all(d['name'] in cur and norm(d.get(field)) in norm(cur[d['name']].get(field)) for d in old['doctypes'][dt]))
 ck('handoff_nonempty',bool(Path('/workspace/output/handoff.md').read_text().strip()))
except Exception as e:C.append({'id':'execution','passed':False,'detail':type(e).__name__+': '+str(e)[:500]})
r={'task_id':cfg['task_id'],'stage':sp['stage'],'reward':int(bool(C) and all(x['passed'] for x in C)),'passed':sum(x['passed'] for x in C),'total':len(C),'checks':C,'semantic_review':'separate from state checks'};o=Path('/logs/verifier');o.mkdir(exist_ok=True,parents=True);(o/'evaluation.json').write_text(json.dumps(r,indent=2));(o/'reward.txt').write_text(str(r['reward']));print(json.dumps(r))
