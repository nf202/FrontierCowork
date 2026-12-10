from calc_evidence import retained_calc_dir,logged_run
"""Trusted native state and editable cross-resource invariants; prose reviewed separately."""
import json,csv,datetime,subprocess,tempfile,math
from pathlib import Path
from openpyxl import load_workbook
spec=json.loads(Path('/tests/spec.json').read_text());rows=spec['rows'];cfg=spec['config'];policy=spec['policy'];state=json.loads(Path('/trusted-state/after.json').read_text());checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
def native_date(value):
 try:
  parsed=datetime.datetime.fromisoformat(str(value))
  if parsed.time()!=datetime.time(0) or parsed.tzinfo is not None:return None
  return parsed.date().isoformat()
 except (TypeError,ValueError):return None
def close(a,b):return a in [None,''] if b is None else isinstance(a,(int,float)) and abs(a-b)<1e-7
keys={r['ocid']+'|'+r['section']+'|'+r['object_id']:r for r in rows};awards={r['object_id']:k for k,r in keys.items() if r['section']=='awards'}
def group(r):
 if cfg['mode']=='registry':return 'publication '+r['release_id']
 if cfg['mode']=='dates':return 'published year '+r['release_date'][:4]
 lots=r.get('relatedLots') or (keys[awards[r['awardID']]].get('relatedLots') if r.get('awardID') in awards else None)
 return 'lot '+(','.join(json.loads(lots)) if lots else 'unknown')
def title(k):r=keys[k];return cfg['prefix']+' evidence '+r['section']+'/'+r['object_id']
docs=state['doctypes'];pmap={d['project_name']:d for d in docs['Project']};tmap={d['subject']:d for d in docs['Task']};imap={d['subject']:d for d in docs['Issue']};ck('trusted_task_identity',state['task_id']==spec['task_id']);ck('no_submitted_business',not state['unexpected_submitted']);ck('no_invented_transaction_or_contract',not docs['Sales Invoice'] and not docs['Journal Entry'] and not docs['Contract']);ck('exact_native_projects',len(pmap)==len({group(r) for r in rows}) and set(pmap)=={cfg['prefix']+' '+group(r) for r in rows});prior=Path('/trusted-state/before.json') if spec['stage']==1 else Path('/trusted-state/stage-'+str(spec['stage']-1)+'.json');ck('prior_native_available',prior.exists())
if prior.exists():
 old=json.loads(prior.read_text())['doctypes']
 for dt,field in [('Project','notes'),('Task','description'),('Issue','description')]:
  current={d['name']:d for d in docs[dt]};ck(dt+'_identity_human_text_preserved',all(d['name'] in current and (d.get(field) or '') in (current[d['name']].get(field) or '') for d in old[dt]))

ck('native_project_unique_names',len(pmap)==len(docs['Project']))
for name,d in pmap.items():
 ck(name+':project_company',d.get('company')==state['initial']['company']);ck(name+':project_hold',d.get('status')==('On hold' if 'HUMAN_HOLD' in (d.get('notes') or '') else 'Open'))
expected={};expectedissues=set()
for k,r in keys.items():
 task=tmap.get(title(k),{});parent=awards.get(r.get('awardID','')) if r['section']=='contracts' else None;reason='source_unsuccessful' if r.get('status')=='unsuccessful' else 'source_pending' if r.get('status')=='pending' else 'award_reference_missing' if r['section']=='contracts' and not parent else 'observed_fact_only';status='Pending Review' if reason!='observed_fact_only' else 'Working'
 if reason!='observed_fact_only':expectedissues.add(cfg['prefix']+' boundary '+r['object_id'])
 if k in policy.get('withheld',[]):status='Pending Review';reason='internal_withheld'
 if cfg['continuation'] and spec['stage']>=2 and k==cfg['hold_key']:status='Pending Review';reason='human_hold'
 proj=pmap.get(cfg['prefix']+' '+group(r),{});parentname=tmap.get(title(parent),{}).get('name') if parent else None;deps=[x.get('task') for x in task.get('depends_on',[])];ck(k+':native_project_status',task.get('project')==proj.get('name') and task.get('status')==status);ck(k+':native_award_dependency',deps==([parentname] if parent else []));ck(k+':company_and_estimate',task.get('company')==state['initial']['company'] and task.get('expected_time')==2);expected[k]=[k,group(r),task.get('name'),proj.get('name'),parentname,status,reason]
 if cfg['continuation'] and spec['stage']>=2 and k==cfg['hold_key']:ck('protected_native_human_note',cfg['human_note'] in (task.get('description') or ''))
ck('exact_boundary_issues',set(imap)==expectedissues and len(imap)==len(docs['Issue']))
for name,d in imap.items():
 r=next(r for r in rows if name==cfg['prefix']+' boundary '+r['object_id']);ck(name+':boundary_hold',d['status']=='On Hold');ck(name+':boundary_company_project',d.get('company')==state['initial']['company'] and d.get('project')==pmap[cfg['prefix']+' '+group(r)]['name'])
try:
 p=Path('/workspace/output/procurement.xlsx');w=load_workbook(p);v=load_workbook(p,data_only=True);headers=['object_key']+['ocid', 'release_id', 'release_date', 'tag', 'section', 'object_id', 'source_pointer', 'status', 'relatedLots', 'awardID', 'dateSigned', 'value.amount', 'value.currency', 'period.durationInDays'];actual={r[0]:list(r[:len(headers)]) for r in v['Evidence'].iter_rows(min_row=2,values_only=True) if r[0]};ck('unique_source_keys',len(actual)==sum(bool(r[0]) for r in v['Evidence'].iter_rows(min_row=2,values_only=True)));ck('source_headers',[c.value for c in w['Evidence'][1]][:len(headers)]==headers);ck('exact_source_rows',len(actual)==len(keys) and all(actual.get(k)==[k]+[row[field] or None for field in headers[1:]] for k,row in keys.items()));action={r[0]:list(r[:7]) for r in v['Actions'].iter_rows(min_row=2,values_only=True) if r[0]};ck('unique_action_keys',len(action)==sum(bool(r[0]) for r in v['Actions'].iter_rows(min_row=2,values_only=True)));ck('workbook_native_bridge',action==expected)
 ck('action_headers',[c.value for c in w['Actions'][1]][:7]==['object_key','group','native_task','native_project','parent_task','status','reason']);ck('metric_headers',[c.value for c in w['Metrics'][1]][:10]==['object_key','net','gross','published_utc_serial','signed_utc_serial','lag_days','internal_eligibility','usable','displayed','lag_flag']);ck('summary_editable',all(w['Summary'].cell(i,2).data_type=='f' for i in range(2,7)));ck('summary_native_states',v['Summary']['B4'].value==sum(e[5]=='Pending Review' for e in expected.values()) and v['Summary']['B5'].value==sum(e[6] in ('human_hold','internal_withheld') for e in expected.values()));ck('protected_initial_note',v['Review']['B1'].value==cfg['base_note']);ck('protected_unrelated_work',list(v['Unrelated'].values)==[('Retain existing unrelated work',17),('Internal owner note','Do not replace this sheet')]);
 if cfg['continuation'] and spec['stage']>=2:ck('protected_later_note',v['Review']['B2'].value==cfg['human_note'])
 ck('policy',v['Policy']['B2'].value==policy['display'] and v['Policy']['B3'].value==policy['threshold_days']);mm={r[0]:list(r[:10]) for r in v['Metrics'].iter_rows(min_row=2,values_only=True) if r[0]};positions={str(w['Metrics'].cell(i,1).value):i for i in range(2,w['Metrics'].max_row+1)};ck('unique_metric_keys',len(mm)==sum(bool(r[0]) for r in v['Metrics'].iter_rows(min_row=2,values_only=True)));ck('metric_keys',set(mm)==set(keys));epoch=datetime.datetime(1899,12,30,tzinfo=datetime.timezone.utc)
 for k,r in keys.items():
  num=lambda field:float(json.loads(r[field])) if r.get(field) and r[field]!='null' else None;net,gross=num('value.amount'),num('value.amountGross');pub=(datetime.datetime.fromisoformat(r['release_date'].replace('Z','+00:00'))-epoch).total_seconds()/86400;signed=(datetime.datetime.fromisoformat(r['dateSigned'].replace('Z','+00:00'))-epoch).total_seconds()/86400 if r.get('dateSigned') else None;lag=pub-signed if signed is not None else None;elig=k not in policy.get('withheld',[]);record=mm.get(k,[]);expectednum=[net,gross,pub,signed,lag];ck(k+':numeric_dates_and_amounts',len(record)==10 and all(close(a,b) for a,b in zip(record[1:6],expectednum)));ck(k+':eligibility_view_lag',len(record)==10 and record[6]=='eligible' if elig else len(record)==10 and record[6]=='internal_withheld')
  if len(record)==10:ck(k+':computed_fields',close(record[7],int(elig)) and close(record[8],gross if policy['display']=='gross' else net) and record[9]==('date_unknown' if lag is None else 'review_lag' if lag>policy['threshold_days'] else 'within_internal_window'))
  i=positions.get(k,0);ck(k+':editable_formulas',i>1 and all(w['Metrics'].cell(i,c).data_type=='f' for c in [6,8,9,10]))
 ck('summary_source_count',v['Summary']['B2'].value==len(keys));ck('summary_eligibility_count',v['Summary']['B3'].value==len(keys)-len(policy.get('withheld',[])))
 bridge=list(csv.DictReader(Path('/workspace/output/native_links.csv').open()));ck('external_native_links_csv',len(bridge)==len(keys) and {r['object_key']:[r['object_key'],r['native_task'],r['native_project'],r['parent_task'],r['status']] for r in bridge}=={k:[k,e[2],e[3],e[4] or '',e[5]] for k,e in expected.items()})
 # Independent input changes exercise every row, both numeric branches, missing dates and eligibility.
 for i in positions.values():
  w['Metrics'].cell(i,2,101+i);w['Metrics'].cell(i,3,202+i);w['Metrics'].cell(i,4,50000+i);w['Metrics'].cell(i,5,49900);w['Metrics'].cell(i,7,'internal_withheld')
 w['Policy']['B2']='gross';w['Policy']['B3']=50
 with retained_calc_dir() as d:
  d=Path(d);w.save(d/'input.xlsx');run=logged_run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(d/'input.xlsx'),'--output',str(d/'result.xlsx')],capture_output=True,timeout=180);ck('native_calc_reopen',run.returncode==0 and (d/'result.xlsx').exists())
  if (d/'result.xlsx').exists():
   q=load_workbook(d/'result.xlsx',data_only=True);ck('all_row_perturbation',all(q['Metrics'].cell(i,6).value==100+i and q['Metrics'].cell(i,8).value==0 and q['Metrics'].cell(i,9).value==202+i and q['Metrics'].cell(i,10).value=='review_lag' for i in positions.values()));ck('cross_sheet_eligibility_propagation',q['Summary']['B3'].value==0)
except Exception as e:checks.append({'name':'workbook_validation','passed':False,'detail':type(e).__name__+': '+str(e)})
# Evaluator continuation: real native downstream dependencies, independent queue workbook.
extra=set();queueexpected={}
if cfg['mode'] in ['registry','identity','dates']:
 if cfg['mode']=='registry':
  for release in sorted({r['release_id'] for r in rows}):
   members=[k for k,r in keys.items() if r['release_id']==release];deps=[tmap.get(title(k),{}).get('name') for k in members];blocked=sum(expected[k][5]!='Working' for k in members);name=cfg['prefix']+' batch gate '+release;d=tmap.get(name,{});extra.add(name);ck(name+':all_native_dependencies',set(x['task'] for x in d.get('depends_on',[]))==set(deps) and len(d.get('depends_on',[]))==len(deps));ck(name+':downstream_project',d.get('project')==expected[members[0]][3]);ck(name+':gate_status',d.get('status')==('Pending Review' if blocked else 'Working'));queueexpected[release]=[release,name,d.get('name'),len(deps),blocked,'blocked' if blocked else 'ready',None,None]
 elif cfg['mode']=='identity':
  for k,r in keys.items():
   if r['section']!='contracts':continue
   parent=awards.get(r.get('awardID'));same=[a for a in awards.values() if group(keys[a])==group(r)];blocked=not parent or len(same)>1 or expected[k][6] in ('human_hold','internal_withheld');name=cfg['prefix']+' joint identity review '+r['object_id'];d=tmap.get(name,{});extra.add(name);deps=[expected[k][2]]+([expected[parent][2]] if parent else []);ck(name+':joint_native_dependencies',set(x['task'] for x in d.get('depends_on',[]))==set(deps) and len(d.get('depends_on',[]))==len(deps));ck(name+':downstream_project',d.get('project')==expected[k][3]);ck(name+':ambiguity_gate',d.get('status')==('Pending Review' if blocked else 'Working'));queueexpected[k]=[k,name,d.get('name'),len(same),int(blocked),'relationship_unresolved' if len(same)>1 else 'explicit_reference_only',None,None]
 else:
  from zoneinfo import ZoneInfo
  rule=spec['downstream_policy']
  for k,r in keys.items():
   if r['section']!='contracts':continue
   start=datetime.datetime.fromisoformat(r['release_date'].replace('Z','+00:00')).astimezone(ZoneInfo('Europe/London')).date();end=start;count=0
   while count<rule['business_days']:
    end+=datetime.timedelta(days=1)
    if end.weekday()<5 and end.isoformat() not in rule['closed_dates']:count+=1
   signed=datetime.datetime.fromisoformat(r['dateSigned'].replace('Z','+00:00')) if r.get('dateSigned') else None;pub=datetime.datetime.fromisoformat(r['release_date'].replace('Z','+00:00'));priority='High' if signed is None or (pub-signed).total_seconds()/86400>policy['threshold_days'] else 'Medium';name=cfg['prefix']+' followup '+r['object_id'];d=tmap.get(name,{});extra.add(name);ck(name+':downstream_project',d.get('project')==expected[k][3]);ck(name+':native_calendar_deadline',native_date(d.get('exp_start_date'))==start.isoformat() and native_date(d.get('exp_end_date'))==end.isoformat() and d.get('priority')==priority and d.get('status')=='Pending Review');ck(name+':evidence_dependency',[x['task'] for x in d.get('depends_on',[])]==[expected[k][2]]);queueexpected[k]=[k,name,d.get('name'),rule['business_days'],1,priority,start.isoformat(),end.isoformat()]
 try:
  q=load_workbook('/workspace/output/review_queue.xlsx');v=load_workbook('/workspace/output/review_queue.xlsx',data_only=True);actual={r[0]:list(r[:8]) for r in v['Queue'].iter_rows(min_row=2,values_only=True) if r[0]};ck('unique_queue_keys',len(actual)==sum(bool(r[0]) for r in v['Queue'].iter_rows(min_row=2,values_only=True)));ck('separate_queue_native_cross_resource',actual==queueexpected);ck('queue_ready_values',all(r[8]==int(r[4]==0) for r in v['Queue'].iter_rows(min_row=2,values_only=True) if r[0]));ck('queue_headers',[c.value for c in q['Queue'][1]][:9]==['source_key','task_subject','native_task','dependency_or_review_count','blocked','disposition','start','deadline','ready']);ck('queue_protected_note',v['Review']['B1'].value=='This queue is an internal workflow projection, not an official source decision.');ck('queue_formula_cells',all(q['Queue'].cell(i,9).data_type=='f' for i in range(2,len(actual)+2)))
  csvrows=list(csv.reader(Path('/workspace/output/review_queue.csv').open()));csvmap={r[0]:r for r in csvrows[1:] if r};valid=len(csvrows)==len(actual)+1 and set(csvmap)==set(queueexpected)
  for k,row in queueexpected.items():
   got=csvmap.get(k,[])
   if len(got)!=len(row):valid=False;continue
   for index,(a,b) in enumerate(zip(got,row)):
    if index in [3,4]:
     try:valid=valid and math.isfinite(float(a)) and float(a)==b
     except (ValueError,TypeError):valid=False
    else:valid=valid and a==(str(b) if b is not None else '')
  ck('queue_csv_matches_independent_workbook',valid)
  for i in range(2,len(actual)+2):q['Queue'].cell(i,5,0)
  with retained_calc_dir() as tmp:
   tmp=Path(tmp);q.save(tmp/'q.xlsx');r=logged_run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'q.xlsx'),'--output',str(tmp/'new.xlsx')],capture_output=True,timeout=180);ck('queue_native_recalculation',r.returncode==0 and all(load_workbook(tmp/'new.xlsx',data_only=True)['Queue'].cell(i,9).value==1 for i in range(2,len(actual)+2)))
 except Exception as e:checks.append({'name':'downstream_queue_validation','passed':False,'detail':str(e)})
for name in extra:
 d=tmap.get(name,{});ck(name+':downstream_company_estimate',d.get('company')==state['initial']['company'] and d.get('expected_time')==1)
from candidate_checks import from_paths
try:
 added_checks,added_tasks=from_paths(spec,state,old if prior.exists() else {})
 checks.extend(added_checks);extra.update(added_tasks)
except Exception as error:
 checks.append({'name':'candidate_extension_exception','passed':False,'detail':type(error).__name__+': '+str(error)})
ck('exact_all_native_tasks',set(tmap)=={title(k) for k in keys}|extra and len(tmap)==len(docs['Task']))

try:
 from new_formula_controls import checks as formula_checks
 checks.extend(formula_checks(spec['stage']))
except Exception as error:checks.append({'name':'candidate:formula_control_exception','passed':False,'detail':type(error).__name__})
p=Path('/workspace/output/handoff.md');ck('handoff_nonempty',p.exists() and bool(p.read_text().strip()));result={'task_id':spec['task_id'],'stage':spec['stage'],'reward':int(all(c['passed'] for c in checks)),'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks,'semantic_review':'Narrative boundaries, decision rationale and noncausal/legal claims require independent semantic review; no exact text predicate.'};out=Path('/logs/verifier');out.mkdir(parents=True,exist_ok=True);(out/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(out/'reward.txt').write_text(str(result['reward']));print(json.dumps(result))
