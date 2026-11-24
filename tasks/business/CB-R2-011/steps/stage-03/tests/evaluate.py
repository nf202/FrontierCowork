"""Public-contract checks; author algorithm is not imported. Semantic review separate."""
from pathlib import Path
import csv,json,hashlib,collections,math,tempfile,subprocess,shutil,datetime,io
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True);spec=json.loads((T/'spec.json').read_text());stage=spec['stage'];cfg=spec['commission'];checks=[]
def ck(k,v,detail=None):checks.append({'name':k,'passed':bool(v),'detail':detail})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def txt(v):return '' if v is None else str(v)
def near(a,b):
 try:return math.isfinite(float(a)) and abs(float(a)-float(b))<1e-7
 except (ValueError,TypeError):return False
def day(v):
 try:return datetime.datetime.fromisoformat(str(v)).date().isoformat()
 except (TypeError,ValueError):return None
def native(src,dst,mutation=None):
 inp=dst.with_name(dst.stem+'-input.xlsx');shutil.copyfile(src,inp);args=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(dst)]
 if mutation:
  p=dst.with_suffix('.json');p.write_text(json.dumps(mutation));args+=['--mutations',str(p)]
 subprocess.run(args,check=True,capture_output=True,timeout=150);return load_workbook(dst,data_only=True)
def keyed(sheet,width):
 rows=[r for r in sheet.iter_rows(min_row=2,values_only=True) if r[0] is not None];m={txt(r[0]):r[:width] for r in rows};ck('unique:'+sheet.title,len(m)==len(rows));return m
try:
 source=list(csv.DictReader((T/'source.csv').open()));lookup={r['source_row']:r for r in source};groups=collections.defaultdict(list)
 for r in source:groups[r['contact']+'|'+r['poutcome']].append(r)
 keys=sorted(groups);ranked=sorted(source,key=lambda r:(hashlib.sha256((cfg['salt']+':'+r['source_row']).encode()).hexdigest(),int(r['source_row'])));expected_history={}
 for ix,policy in enumerate(spec['policies']):
  receipts=spec['executions'][ix];executed={r['source_row'] for r in receipts};selected=set();strata={}
  for key in keys:
   contact=key.split('|')[0];n=len(groups[key]);available=[r for r in ranked if r['contact']+'|'+r['poutcome']==key and contact not in policy['excluded_contacts'] and (policy['campaign_max'] is None or int(r['campaign'])<=policy['campaign_max'])];q=0 if contact in policy['excluded_contacts'] else policy['cellular_target'] if contact=='cellular' else policy['default_target'];locked=[r['source_row'] for r in available if r['source_row'] in executed];free=[r['source_row'] for r in available if r['source_row'] not in executed];chosen=(locked+free)[:min(q,len(available))];selected.update(chosen);strata[key]={'population':n,'eligible':len(available),'target':q,'selected':len(chosen),'shortfall':max(q-len(available),0),'exception':key in policy['census_exceptions']}
  secondary={r['source_row'] for r in ranked if r['contact']=='NaN' and int(r['pdays'])!=-1 and int(r['previous'])>0} if policy['specialist'] else set();secondary=set([r['source_row'] for r in ranked if r['source_row'] in secondary][:18]);audit=executed-(selected|secondary);expected_history[str(ix+1)]={'stage':ix+1,'revision':policy['revision'],'primary':sorted(selected,key=int),'secondary':sorted(secondary,key=int),'executed':sorted(executed,key=int),'audit_only':sorted(audit,key=int),'strata':strata}
 expected=expected_history[str(stage)];primary=set(expected['primary']);secondary=set(expected['secondary']);executed=set(expected['executed']);audit=set(expected['audit_only']);allids=primary|secondary|executed;strata=expected['strata'];cur=spec['policies'][-1];rev=cur['revision'];ck('history_full',json.loads((O/'history.json').read_text())==expected_history)
 # Original source fields and deterministic selected sets are checked separately from explanatory prose.
 reg=json.loads((O/'approval_register.json').read_text());buf=io.StringIO(newline='');wr=csv.DictWriter(buf,cfg['selection_columns']);wr.writeheader();wr.writerows({k:r[k] for k in cfg['selection_columns']} for r in source);selection_sha=hashlib.sha256(buf.getvalue().encode()).hexdigest();contradictions=sum((int(r['pdays'])==-1 and int(r['previous'])!=0) or (int(r['pdays'])!=-1 and int(r['previous'])==0) for r in source)
 expectedreg={'stage':stage,'source_sha256':cfg['source_sha256'],'selection_source_sha256':selection_sha,'authorized_revision':rev,'census_exceptions':cur['census_exceptions'],'outcome_filter_authorized':False,'outcome_filter_request':'rejected_out_of_scope' if stage==6 else 'not_received','release_authorized':stage==6,'open_exception_keys':[k for k,v in strata.items() if v['shortfall'] and not v['exception']],'source_contradiction_count':contradictions,'selection_rule':'deterministic_review_sample_not_probability_sample'}
 for key,val in expectedreg.items():ck('approval:'+key,reg.get(key)==val)
 snap=json.loads((V/'after.json').read_text());before=json.loads((V/'before.json').read_text());docs=snap['doctypes'];projects=docs['Project'];ck('one_project',len(projects)==1);project=projects[0];initialproject=before['doctypes']['Project'][0];ck('project_identity',project['name']==initialproject['name'] and project['project_name']==cfg['project_name'] and project['company']==snap['initial']['company']);ck('project_human_note',initialproject.get('notes','') in project.get('notes',''))
 tasklist=docs['Task'];tasks={d['subject'].removeprefix(cfg['prefix']+' '):d for d in tasklist};ck('native_job_unique',len(tasks)==len(tasklist));introduced={f['revision'] for f in expected_history.values()};jobkeys={r+'/'+k for r in introduced for k in keys}|{'packet-release'}|({'dictionary-review'} if stage>=3 else set());ck('native_job_population',set(tasks)==jobkeys)
 for job in sorted(jobkeys):
  d=tasks.get(job,{});deps=[]
  if job.startswith('v'):
   v,key=job.split('/',1);basis=next(f for f in expected_history.values() if f['revision']==v);count=basis['strata'][key]['selected'];hours=math.ceil(count/8);oldrev={'v2':'v1','v3':'v2'}.get(v);deps=[tasks[oldrev+'/'+key]['name']] if oldrev else [];status='Cancelled' if v!=rev or strata[key]['target']==0 else 'Pending Review' if stage==1 else 'Completed' if stage>=5 and key=='cellular|success' else 'Working'
  elif job=='dictionary-review':hours=2;status='Completed' if stage>=5 else 'Pending Review'
  else:hours=1;status='Completed' if stage==6 else 'Pending Review';deps=([tasks['dictionary-review']['name']] if stage>=3 else [])
  ck('native_status:'+job,d.get('status')==status);ck('native_hours:'+job,near(d.get('expected_time'),hours));ck('native_relations:'+job,d.get('project')==project['name'] and d.get('company')==snap['initial']['company'] and sorted(x['task'] for x in d.get('depends_on',[]))==sorted(deps))
 for d in before['doctypes']['Task']:
  key=d['subject'].removeprefix(cfg['prefix']+' ');now=tasks.get(key,{});ck('seed_identity:'+key,now.get('name')==d['name']);ck('seed_note:'+key,(d.get('description') or '') in (now.get('description') or ''))
 if stage>=2:
  d=tasks['v1/telephone|success'];ck('manual_appointment',day(d.get('exp_end_date'))=='2026-11-05');ck('manual_appointment_note','Human appointment: keep 2026-11-05; benchmark scheduling date,not source year.' in d.get('description',''))
 if stage>=5:
  for key in ['v3/cellular|success','dictionary-review']:ck('completed_human_date:'+key,day(tasks[key].get('exp_end_date'))=='2026-11-07');ck('completed_human_note:'+key,'Owner completed this constructed review batch; preserve its work.' in tasks[key].get('description',''))
 if stage>1:
  prev=json.loads((V/f'stage-{stage-1}.json').read_text())
  for d in prev['doctypes']['Task']:
   key=d['subject'].removeprefix(cfg['prefix']+' ');now=tasks.get(key,{});ck('continuing_identity:'+key,now.get('name')==d['name']);ck('continuing_note:'+key,(d.get('description') or '') in (now.get('description') or ''))
   if d['status']=='Completed':ck('completed_immutable:'+key,all(now.get(k)==d.get(k) for k in ['status','expected_time','description','exp_end_date','project']))
  for st in range(1,stage):
   old=json.loads((V/f'stage-{st}.json').read_text())
   for n in ['sampling.xlsx','review_packet.xlsx','history.json','approval_register.json','handoff.md']:ck(f'archive:{st}:{n}',sha(O/'archive'/f'stage-{st:02}'/n)==old['output_sha256'][n])
 ck('no_financial_side_effect',not snap['unexpected_submitted'] and not docs['Sales Invoice'] and not docs['Journal Entry'] and not docs['Supplier'])
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);b=native(O/'sampling.xlsx',tmp/'sampling.xlsx');q=native(O/'review_packet.xlsx',tmp/'packet.xlsx');sm=keyed(b['Selected'],13);ck('selected_exact_union',set(sm)==allids);ck('source_human_note',cfg['source_note'] in txt(sm[spec['protected_row']][12]));ck('review_note',b['Review']['B1'].value==cfg['source_note'])
  for sid in allids:
   rr=sm.get(sid,[]);r=lookup[sid];ck('source_literal:'+sid,len(rr)>=13 and rr[1:3]==(r['contact'],r['poutcome']) and rr[6]==r['month'] and all(near(rr[c],r[k]) for c,k in [(3,'campaign'),(4,'pdays'),(5,'previous'),(7,'last_contact_day_of_month')]));ck('membership:'+sid,len(rr)>=13 and all(near(rr[c],val) for c,val in [(8,int(sid in primary)),(9,int(sid in secondary)),(10,int(sid in executed)),(11,int(sid in audit))]))
  for r in spec['executions'][-1]:ck('receipt_note:'+r['source_row'],r['owner_note'] in txt(sm[r['source_row']][12]))
  ss=keyed(b['Strata'],10);ck('strata_population',set(ss)==set(keys))
  for key,v in strata.items():
   rr=ss.get(key,[]);state='retired' if v['target']==0 else 'needs_exception' if v['shortfall'] and not v['exception'] else 'ready';ck('stratum:'+key,len(rr)>=10 and rr[1:3]==tuple(key.split('|')) and all(near(rr[c],v[k]) for c,k in [(3,'population'),(4,'eligible'),(5,'target'),(6,'selected'),(7,'shortfall'),(8,'exception')]) and rr[9]==state)
  hc=keyed(b['History'],6);ck('history_table_population',set(hc)==set(expected_history))
  for st,f in expected_history.items():
   rr=hc[st];ck('history_table:'+st,rr[1]==f['revision'] and all(json.loads(rr[c])==f[k] for c,k in [(2,'primary'),(3,'secondary'),(4,'executed'),(5,'audit_only')]))
  counts={3:len(primary),4:len(secondary),5:len(audit),6:len(primary&secondary)};ck('control_stage',near(b['Control']['B1'].value,stage) and b['Control']['B2'].value==rev)
  for i,v in counts.items():ck('selection_total:'+str(i),near(b['Control'].cell(i,2).value,v))
  nh=keyed(b['NativeTasks'],7);ck('native_mirror_population',set(nh)==jobkeys)
  for key,d in tasks.items():
   rr=nh[key];ck('native_mirror:'+key,rr[1]==d['name'] and rr[2]==d['status'] and near(rr[3],d['expected_time']) and json.loads(rr[4])==sorted(x['task'] for x in d.get('depends_on',[])) and txt(rr[5])==txt(d.get('description')) and day(rr[6])==day(d.get('exp_end_date')))
  out=keyed(q['Outcomes'],10);ck('outcome_population',set(out)==allids)
  for sid in allids:
   rr=out[sid];r=lookup[sid];ck('outcome_join:'+sid,rr[1]==r['contact']+'|'+r['poutcome'] and all(near(rr[c],val) for c,val in [(2,int(sid in primary)),(3,int(sid in secondary)),(4,int(sid in executed)),(5,int(sid in audit)),(8,int(stage>=5 and r['y']=='yes'))]) and rr[6]==(r['y'] if stage>=5 else 'pending') and (near(rr[7],r['duration']) if stage>=5 else rr[7] is None))
  summary=keyed(q['Summary'],9);pop=keyed(q['Population'],3);ck('report_strata',set(summary)==set(keys)==set(pop))
  for key,v in strata.items():
   rr=summary[key];yes=sum(r['y']=='yes' for r in groups[key] if r['source_row'] in primary) if stage>=5 else 0;population_yes=sum(r['y']=='yes' for r in groups[key]) if stage>=5 else 0;state='retired' if v['target']==0 else 'pending_outcomes' if stage<5 else 'descriptive_only';vals={1:v['population'],2:v['eligible'],3:v['selected'],4:yes,5:yes/v['selected'] if v['selected'] else 0,6:population_yes,7:population_yes/v['population']};ck('report_summary:'+key,all(near(rr[c],x) for c,x in vals.items()) and rr[8]==state);ck('report_population:'+key,near(pop[key][1],v['population']) and near(pop[key][2],population_yes))
  c=q['Control'];ck('report_refresh_hash',c['B1'].value==sha(O/'sampling.xlsx'));ck('report_stage',near(c['B2'].value,stage));counts.update({7:sum(lookup[s]['y']=='yes' for s in secondary) if stage>=5 else 0,8:contradictions,9:len(source)})
  for i,v in counts.items():ck('report_control:'+str(i),near(c.cell(i,2).value,v))
  ck('report_human_note',q['Review']['B1'].value==cfg['report_note'])
  if stage==6:ck('report_late_human_note',q['Review']['B2'].value==cfg['late_note'])
  # Native sensitivity: perturb a genuine selected observation and source labels
  # only in verifier-owned copies. This does not invent task-source observations.
  sid=sorted(primary,key=int)[0];ri=next(i for i,r in enumerate(b['Selected'].iter_rows(min_row=2,values_only=True),2) if txt(r[0])==sid);key=lookup[sid]['contact']+'|'+lookup[sid]['poutcome'];mut=native(tmp/'sampling.xlsx',tmp/'selected-probe.xlsx',[{'sheet':'Selected','cell':'I'+str(ri),'value':0}]);ms=keyed(mut['Strata'],10);ck('native_membership_to_strata',near(ms[key][6],strata[key]['selected']-1));ck('native_membership_to_total',near(mut['Control']['B3'].value,len(primary)-1))
  ix=next(i for i,r in enumerate(b['Strata'].iter_rows(min_row=2,values_only=True),2) if r[0]=='NaN|success');qtarget=100;mut=native(tmp/'sampling.xlsx',tmp/'shortfall-probe.xlsx',[{'sheet':'Strata','cell':'F'+str(ix),'value':qtarget},{'sheet':'Strata','cell':'I'+str(ix),'value':0}]);ck('native_shortfall',near(mut['Strata'].cell(ix,8).value,qtarget-strata['NaN|success']['eligible']));ck('native_exception_state',mut['Strata'].cell(ix,10).value=='needs_exception')
  ri=next(i for i,r in enumerate(q['Outcomes'].iter_rows(min_row=2,values_only=True),2) if txt(r[0])==sid);original_yes=int(stage>=5 and lookup[sid]['y']=='yes');mut=native(tmp/'packet.xlsx',tmp/'outcome-probe.xlsx',[{'sheet':'Outcomes','cell':'G'+str(ri),'value':'no' if original_yes else 'yes'}]);ms=keyed(mut['Summary'],9);expected_yes=float(summary[key][4])+(1 if not original_yes else -1);ck('native_outcome_to_yes',near(ms[key][4],expected_yes));ck('native_outcome_to_rate',near(ms[key][5],expected_yes/strata[key]['selected']))

 # Required public column names, retaining permitted helper suffixes.
 for filename,sheets in {'sampling.xlsx': {'Strata': 'key,contact,poutcome,population,eligible,target,selected,shortfall,exception,state', 'Selected': 'source_row,contact,poutcome,campaign,pdays,previous,month,day,primary,specialist,executed,audit_only,owner_note', 'History': 'stage,revision,primary,secondary,executed,audit_only', 'NativeTasks': 'job,name,status,hours,depends_on,owner_note,due_date'}, 'review_packet.xlsx': {'Summary': 'stratum,population,eligible,sample_n,sample_yes,sample_rate,population_yes,population_rate,state', 'Outcomes': 'source_row,key,primary,specialist,executed,audit_only,y,duration,yes_flag,owner_note', 'Population': 'key,rows,yes'}}.items():
  wb=load_workbook(O/filename,read_only=True)
  for sheet,names in sheets.items():
   wanted=names.split(',');ck('required_headers:'+filename+':'+sheet,[c.value for c in wb[sheet][1]][:len(wanted)]==wanted)
  wb.close()
 for filename in ['sampling.xlsx','review_packet.xlsx','history.json','approval_register.json','handoff.md']:
  archived=O/'archive'/f'stage-{stage:02}'/filename;ck('current_archive:'+filename,archived.is_file() and sha(archived)==sha(O/filename))
 ck('handoff_present',(O/'handoff.md').is_file() and bool((O/'handoff.md').read_text().strip()))
except Exception as exc:ck('execution',False,type(exc).__name__+': '+str(exc))
result={'task_id':'CB-R2-011','stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks,'semantic_review':'independent_review_required'};(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']));print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
