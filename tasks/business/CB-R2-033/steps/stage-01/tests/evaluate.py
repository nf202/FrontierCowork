"""Source-derived numerical and native-state checks; accepts equivalent formulas/helpers."""
from pathlib import Path
import csv,json,subprocess,tempfile,hashlib,math,shutil,re
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True);spec=json.loads((T/'release_spec.json').read_text());stage=spec['stage'];rules=spec['rules'];C=[]
def ck(k,ok,detail=None):C.append({'id':k,'passed':bool(ok),'detail':detail})
def expressed_months(value):
 # Public coverage is a month set, not a private comma serialization.
 text=str(value or '').strip()
 token=r'[0-9]{4}-(?:0[1-9]|1[0-2])'
 span=re.fullmatch(r'('+token+r')\s*(?:through|to|–|—|至|\.\.)\s*('+token+r')',text,re.I)
 if span:
  begin,end=span.groups();start=int(begin[:4])*12+int(begin[5:])-1;stop=int(end[:4])*12+int(end[5:])-1
  if stop<start or stop-start>119:return None
  return {f'{n//12:04}-{n%12+1:02}' for n in range(start,stop+1)}
 quarter=re.fullmatch(r'(?:([0-9]{4})\s*[- ]?\s*Q([1-4])|Q([1-4])\s*[- ]?\s*([0-9]{4}))',text,re.I)
 if quarter:
  year,q=(quarter.group(1),quarter.group(2)) if quarter.group(1) else (quarter.group(4),quarter.group(3));return {f'{year}-{n:02}' for n in range(3*int(q)-2,3*int(q)+1)}
 try:items=json.loads(text)
 except (ValueError,TypeError):items=re.split(r'\s*[,;、]\s*|\s+',text)
 if not isinstance(items,list) or not items or any(not isinstance(x,str) or not re.fullmatch(token,x.strip()) for x in items):return None
 return {x.strip() for x in items}

def num(a,b):
 try:return a is not None and math.isfinite(float(a)) and abs(float(a)-float(b))<1e-6
 except (TypeError,ValueError):return False
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return list(csv.DictReader(p.open()))
subprocess.run(['python3','/tests/evaluate_cash.py'],check=True);old=json.loads((L/'evaluation.json').read_text());(L/'cash-evaluation.json').write_text(json.dumps(old,indent=2));C.extend(old['checks'])
try:
 snap=json.loads(Path('/trusted-state/after.json').read_text());initial=snap['initial'];dt=snap['doctypes'];project=initial['records']['project']['name'];tasks={x['name']:x for x in dt['Task']};issues={x['name']:x for x in dt['Issue']};mp=json.loads((O/'native-map.json').read_text());ck('map_project_identity',mp['project']==project)
 projects=dt['Project'];ck('project_exact',len(projects)==1 and projects[0]['name']==project and projects[0]['company']==initial['company'] and projects[0]['notes']=='Inherited analytical publication. No fiscal payment authority.')
 expected_tasks={k:r['name'] for k,r in initial['records'].items() if r['doctype']=='Task'}
 releases=['JAN-v1']+(['Q1-v1'] if stage>=4 else [])+(['Q1-v2'] if stage>=5 else [])
 for rid in releases[1:]:
  for part in ['evidence','release']:
   key=rid+'_'+part;name=mp['tasks'].get(key);ck('unique_native_subject_'+key,sum(x['subject']=='C033 '+part.capitalize()+' / '+rid for x in tasks.values())==1);expected_tasks[key]=name
 ck('task_population',set(tasks)==set(expected_tasks.values()) and mp['tasks']==expected_tasks)
 def checktask(key,status,deps):
  name=expected_tasks[key];d=tasks[name];ck('native_'+key,(d['status'] in status if isinstance(status,tuple) else d['status']==status) and d['project']==project and d['company']==initial['company'] and {r['task'] for r in d.get('depends_on',[])}==set(deps))
 checktask('jan_evidence','Completed' if stage>=3 else ('Working','Pending Review'),[]);checktask('grain','Completed' if stage>=3 else 'Pending Review',[]);checktask('jan_release','Completed' if stage>=3 else 'Pending Review',[expected_tasks['jan_evidence'],expected_tasks['grain']])
 for key in ['jan_evidence','grain']:
  d=tasks[expected_tasks[key]];note=next(x['note'] for x in spec['events'] if x['decision_id']=='D033-JAN') if stage>=3 and key=='jan_evidence' else 'Grain review approves January disclosure only; March remains unreviewed.'
  desc='Inherited review identity / '+key+('\nHuman: '+note if stage>=3 else '');ck('human_text_'+key,d['description']==desc);ck('human_due_'+key,str(d['exp_end_date'])[:10]==('2026-11-09' if stage>=3 else '2026-11-03' if key=='jan_evidence' else '2026-11-04'))
 statuses={rid:'released' if rid in rules['approved_releases'] else 'withdrawn' if rid in rules['withdrawn_releases'] else 'superseded' if rid in rules['superseded_releases'] else 'draft' for rid in releases}
 for rid in releases[1:]:
  checktask(rid+'_evidence','Completed' if rid in rules['approved_releases'] else 'Pending Review',[expected_tasks['grain']]);checktask(rid+'_release','Completed' if statuses[rid]=='released' else 'Cancelled' if statuses[rid] in ['withdrawn','superseded'] else 'Pending Review',[expected_tasks[rid+'_evidence'],expected_tasks['jan_release']])
 if stage==6:
  d=tasks[expected_tasks['Q1-v2_evidence']];prior5=json.loads(Path('/trusted-state/stage-5.json').read_text());original=next(x for x in prior5['doctypes']['Task'] if x['name']==d['name']);ck('q1_human_note',(original.get('description') or '') in (d.get('description') or '') and ('Human: '+spec['events'][-1]['note']) in (d.get('description') or '') and str(d['exp_end_date'])[:10]=='2026-11-16')
 # Original names and completed history cannot be recreated on later stages.
 for prev in range(1,stage):
  p=Path(f'/trusted-state/stage-{prev}.json');ck('prior_snapshot_'+str(prev),p.exists())
  if p.exists():
   prior=json.loads(p.read_text())
   for d in prior['doctypes']['Task']:
    ck('preserve_native_'+str(prev)+'_'+d['name'],d['name'] in tasks)
    if d['status']=='Completed':ck('retain_completed_'+str(prev)+'_'+d['name'],all(tasks[d['name']].get(k)==d.get(k) for k in ['subject','project','company','status','description','exp_end_date']))
   for d in prior['doctypes']['Issue']:ck('retain_issue_'+str(prev)+'_'+d['name'],d['name'] in issues)
 for rel,h in spec['source_files'].items():ck('evidence_exact_'+rel,(O/'evidence'/rel).exists() and sha(O/'evidence'/rel)==h)
 for approved_at,oldprefix,newprefix in [(2,'packets/JAN-v1/','approved/JAN-v1/'),(2,'packets/JAN-v1/','packets/JAN-v1/'),(4,'packets/Q1-v1/','packets/Q1-v1/')]:
  if stage>approved_at:
   prior=json.loads(Path(f'/trusted-state/stage-{approved_at}.json').read_text());parts={n[len(oldprefix):]:h for n,h in prior['output_sha256'].items() if n.startswith(oldprefix)};ck('archive_has_original_'+newprefix,len(parts)==4)
   for name,h in parts.items():ck('archive_immutable_'+newprefix+name,(O/newprefix/name).exists() and sha(O/newprefix/name)==h)
 if stage>=2:
  GHEAD=['month','direction','sum_daily_musd','last_mtd_musd','daily_minus_mtd_musd','last_fytd_musd','previous_month_fytd_musd','fytd_change_musd','fytd_change_minus_mtd_musd','last_business_date','source_ref'];MHEAD=['release_id','month','headline_deposits_musd','headline_withdrawals_musd','daily_deposits_musd','daily_withdrawals_musd','closing_musd','floor_musd','reserve_review_days','deposit_gap_musd','withdrawal_gap_musd'];IHE=['month','headline_deposits_musd','headline_withdrawals_musd','daily_deposits_musd','daily_withdrawals_musd','closing_musd','floor_musd','reserve_review_days'];RHEAD=['release_id','coverage','basis','policy_id','status','evidence_task','release_task','supersedes','review_note'];DHEAD=['decision_id','release_id','action','native_task','note']
  cum=spec['cumulative'];months=sorted({r['record_date'][:7] for r in cum});expected_grain={};expected_total={(int(r['source_page']),int(r['source_record'])):[r['record_date'],r['transaction_type'],int(r['transaction_today_amt']),int(r['transaction_mtd_amt']),int(r['transaction_fytd_amt'])] for r in cum}
  for mo in months:
   for direction in ['Deposits','Withdrawals']:
    rr=sorted([r for r in cum if r['record_date'].startswith(mo) and r['transaction_type']==direction],key=lambda x:x['record_date']);last=rr[-1];mi=months.index(mo);pr=sorted([r for r in cum if mi and r['record_date'].startswith(months[mi-1]) and r['transaction_type']==direction],key=lambda x:x['record_date']);sd=sum(int(r['transaction_today_amt']) for r in rr);mt=int(last['transaction_mtd_amt']);fy=int(last['transaction_fytd_amt']);pf=int(pr[-1]['transaction_fytd_amt']) if pr else None;expected_grain[(mo,direction)]=[sd,mt,sd-mt,fy,pf,fy-pf if pr else None,fy-pf-mt if pr else None,last['record_date']]
  with tempfile.TemporaryDirectory() as temp:
   temp=Path(temp)
   def calc(file,label,mutations=None):
    working=temp/(label+'-input.xlsx');shutil.copyfile(file,working);target=temp/(label+'.xlsx');cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(working),'--output',str(target)]
    if mutations is not None:
     mut=temp/(label+'.json');mut.write_text(json.dumps(mutations));cmd+=['--mutations',str(mut)]
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=120);ck('native_reopen_'+label,r.returncode==0,r.stderr[-300:] if r.returncode else None)
    if r.returncode:raise RuntimeError('Calc '+label)
    return load_workbook(target,data_only=True),target
   gw,gpath=calc(O/'grain_control.xlsx','grain');rw,rpath=calc(O/'release_control.xlsx','release')
   def head(w,s,hs):ck('headers_'+s,[w[s].cell(1,i+1).value for i in range(len(hs))]==hs)
   head(gw,'Totals',['source_page','source_record','date','direction','today_musd','mtd_musd','fytd_musd']);head(gw,'Months',GHEAD);head(rw,'Inputs',IHE);head(rw,'Releases',RHEAD);head(rw,'Months',MHEAD);head(rw,'Decisions',DHEAD)
   totals={};trows={}
   for i,r in enumerate(gw['Totals'].iter_rows(min_row=2,max_col=7,values_only=True),2):
    if r[0] is None:continue
    key=(int(r[0]),int(r[1]));ck('total_not_duplicate_'+str(key),key not in totals);totals[key]=list(r[2:]);trows[key]=i
   ck('total_source_population',set(totals)==set(expected_total))
   for k,v in expected_total.items():ck('source_total_'+str(k),k in totals and totals[k][:2]==v[:2] and all(num(a,b) for a,b in zip(totals[k][2:],v[2:])))
   gr={};grrows={}
   for i,r in enumerate(gw['Months'].iter_rows(min_row=2,max_col=11,values_only=True),2):
    if not r[0]:continue
    key=(r[0],r[1]);ck('grain_unique_'+str(key),key not in gr);gr[key]=r;grrows[key]=i
   ck('grain_population',set(gr)==set(expected_grain))
   for key,v in expected_grain.items():
    r=gr.get(key,[]);ck('grain_values_'+str(key),len(r)>=11 and all((r[i+2] in [None,''] if x is None else num(r[i+2],x)) for i,x in enumerate(v[:7])) and r[9]==v[7] and 'cumulative.csv' in str(r[10]) and v[7] in str(r[10]))
   expissues={mo+'|'+di for (mo,di),v in expected_grain.items() if v[2]};ck('issues_population',set(mp['issues'])==expissues and set(mp['issues'].values())==set(issues))
   for key in expissues:
    mo,di=key.split('|');v=expected_grain[(mo,di)];d=issues[mp['issues'][key]];ck('issue_correct_'+key,d['subject']=='C033 Grain / '+mo+' / '+di and d['project']==project and d['status']=='Open' and str(v[2]) in d['description'] and v[7] in d['description'] and 'cumulative.csv' in d['description'])
   # Every nonfirst month has own prior boundary. Full-source numeric verification above remains decisive.
   muts=[{'sheet':'Totals','cell':'E'+str(n),'value':totals[k][2]+7} for k,n in trows.items()];pw,_=calc(gpath,'grain-today',muts)
   for key,v in expected_grain.items():n=grrows[key];count=sum(r['record_date'].startswith(key[0]) and r['transaction_type']==key[1] for r in cum);ck('grain_today_propagation_'+str(key),num(pw['Months'].cell(n,3).value,v[0]+7*count) and num(pw['Months'].cell(n,5).value,v[2]+7*count))
   muts=[{'sheet':'Totals','cell':'F'+str(n),'value':totals[k][3]+11} for k,n in trows.items()];pw,_=calc(gpath,'grain-mtd',muts)
   for key,v in expected_grain.items():n=grrows[key];ck('grain_mtd_propagation_'+str(key),num(pw['Months'].cell(n,4).value,v[1]+11) and num(pw['Months'].cell(n,5).value,v[2]-11))
   muts=[{'sheet':'Totals','cell':'G'+str(n),'value':totals[k][4]+31} for k,n in trows.items()];pw,_=calc(gpath,'grain-fytd',muts)
   for key,v in expected_grain.items():
    n=grrows[key];ck('grain_fytd_propagation_'+str(key),num(pw['Months'].cell(n,6).value,v[3]+31) and (pw['Months'].cell(n,7).value in [None,''] if v[4] is None else num(pw['Months'].cell(n,7).value,v[4]+31) and num(pw['Months'].cell(n,8).value,v[5]) and num(pw['Months'].cell(n,9).value,v[6])))
   # Current release and historical release have separate numeric policies.
   cash=json.loads((T/'spec.json').read_text());expmonth={};flat=[]
   for rid in releases:
    for mo in (['2025-01'] if rid=='JAN-v1' else months):
     daily=[(d,x) for d,x in sorted(cash['expected'].items()) if d.startswith(mo)];floor=450000 if rid=='Q1-v2' and mo=='2025-03' else 600000;dep=expected_grain[(mo,'Deposits')];wdr=expected_grain[(mo,'Withdrawals')];values=[dep[1],wdr[1],dep[0],wdr[0],daily[-1][1]['numeric']['4'],floor,sum(x['numeric']['4']<floor for d,x in daily),dep[2],wdr[2]];expmonth[(rid,mo)]=values;flat.append([rid,mo,*values,statuses[rid]])
   mr={};mridx={}
   for i,r in enumerate(rw['Months'].iter_rows(min_row=2,max_col=11,values_only=True),2):
    if not r[0]:continue
    k=r[:2];ck('publication_unique_'+str(k),k not in mr);mr[k]=r;mridx[k]=i
   ck('publication_population',set(mr)==set(expmonth))
   for k,v in expmonth.items():ck('publication_values_'+str(k),k in mr and all(num(a,b) for a,b in zip(mr[k][2:],v)))
   release_rows=[r for r in rw['Releases'].iter_rows(min_row=2,max_col=9,values_only=True) if r[0]];rels={r[0]:r for r in release_rows};ck('release_set',len(rels)==len(release_rows)==len(releases) and set(rels)==set(releases))
   for rid,r in rels.items():
    coverage=['2025-01'] if rid=='JAN-v1' else months;en=expected_tasks['jan_evidence' if rid=='JAN-v1' else rid+'_evidence'];rn=expected_tasks['jan_release' if rid=='JAN-v1' else rid+'_release'];ck('release_version_'+rid,expressed_months(r[1])==set(coverage) and r[2]=='published_month_end_mtd' and r[3]==('SCENARIO-MAR-450' if rid=='Q1-v2' else 'BASE-600') and r[4]==statuses[rid] and r[5]==en and r[6]==rn and (r[7] or '')==('Q1-v1' if rid=='Q1-v2' else ''))
    packet=O/'packets'/rid;pr=rows(packet/'months.csv');ck('packet_months_'+rid,len(pr)==len(coverage) and {r['month'] for r in pr}==set(coverage) and all(r['release_id']==rid and all(num(r[h],x) for h,x in zip(MHEAD[2:],expmonth[(rid,r['month'])])) for r in pr));links=json.loads((packet/'native-links.json').read_text());ck('packet_native_'+rid,{k:links.get(k) for k in ['project','evidence_task','release_task','issues']}=={'project':project,'evidence_task':en,'release_task':rn,'issues':{k:v for k,v in mp['issues'].items() if k.split('|')[0] in coverage}});ck('packet_memo_'+rid,(packet/'memo.md').exists() and bool((packet/'memo.md').read_text().strip()))
    px=rows(packet/'exceptions.csv');want=[(e['date'],e['kind'],float(e['delta_million_usd'])) for e in cash['exceptions'] if e['date'][:7] in coverage and e['kind']!='reserve_breach']
    for date,x in cash['expected'].items():
     if date[:7] not in coverage:continue
     floor=450000 if rid=='Q1-v2' and date.startswith('2025-03') else 600000
     if x['numeric']['4']<floor:want.append((date,'reserve_breach',float(x['numeric']['4']-floor)))
    ck('packet_exceptions_'+rid,sorted((r['date'],r['kind'],float(r['delta_million_usd'])) for r in px)==sorted(want) and all(r['date'] in r.get('source_ref','') and any(n in r['source_ref'] for n in ['balances.csv','flows.csv']) for r in px))
   outcsv=rows(O/'publication.csv');ck('publication_csv',len(outcsv)==len(flat) and {(r['release_id'],r['month']) for r in outcsv}==set(expmonth) and all(r['status']==statuses[r['release_id']] and all(num(r[h],x) for h,x in zip(MHEAD[2:],expmonth[(r['release_id'],r['month'])])) for r in outcsv))
   events=[r for r in rw['Decisions'].iter_rows(min_row=2,max_col=5,values_only=True) if r[0]];ck('decision_population',len(events)==len(spec['events']) and {r[0] for r in events}=={e['decision_id'] for e in spec['events']})
   for ev in spec['events']:
    matches=[r for r in events if r[0]==ev['decision_id']];ck('decision_bound_'+ev['decision_id'],len(matches)==1 and list(matches[0])==[ev['decision_id'],ev['release_id'],ev['action'],expected_tasks[ev['task_key']],ev['note']])
   input_rows=[(i,r) for i,r in enumerate(rw['Inputs'].iter_rows(min_row=2,max_col=8,values_only=True),2) if r[0]];inputs={r[0]:(i,r) for i,r in input_rows};ck('inputs_month_set',len(input_rows)==len(inputs) and set(inputs)==set(months))
   for mo,(i,r) in inputs.items():
    daily=[(d,x) for d,x in sorted(cash['expected'].items()) if d.startswith(mo)];dep=expected_grain[(mo,'Deposits')];wdr=expected_grain[(mo,'Withdrawals')];floor=rules['floor_by_month'][mo];expected_input=[dep[1],wdr[1],dep[0],wdr[0],daily[-1][1]['numeric']['4'],floor,sum(x['numeric']['4']<floor for d,x in daily)];ck('inputs_values_'+mo,all(num(a,b) for a,b in zip(r[1:],expected_input)))
   # Current editable projection changes; immutable historical packet remains fixed.
   muts=[]
   for mo,(i,r) in inputs.items():
    for col,delta in [(2,13),(3,17),(4,7),(5,9),(6,19),(7,23),(8,2)]:muts.append({'sheet':'Inputs','cell':chr(64+col)+str(i),'value':r[col-1]+delta})
   pw,_=calc(rpath,'release-inputs',muts);current=rules['current_release']
   for (rid,mo),v in expmonth.items():
    i=mridx[(rid,mo)];live=(rid==current and not (rid=='JAN-v1' and stage>=3));expected=v[:]
    if live:
     for n,delta in [(0,13),(1,17),(2,7),(3,9),(4,19),(5,23),(6,2),(7,-6),(8,-8)]:expected[n]+=delta
    ck('release_dependency_'+rid+'_'+mo,all(num(pw['Months'].cell(i,j+3).value,val) for j,val in enumerate(expected)))
 else:ck('no_unexpected_early_issues',not issues)
except Exception as e:ck('extension_execution',False,type(e).__name__+': '+str(e)[:500])
result={'task_id':'CB-R2-033','stage':stage,'strict_pass':all(x['passed'] for x in C),'checks':C,'reward':int(all(x['passed'] for x in C)),'passed':sum(x['passed'] for x in C),'total':len(C),'scope':'Source facts, actual Calc dependencies, native review lineage and immutable approved history; no model timing claim.'};(L/'evaluation.json').write_text(json.dumps(result,indent=2));(L/'reward.txt').write_text(str(result['reward']));print(json.dumps({'stage':stage,'reward':result['reward'],'failures':[x for x in C if not x['passed']]}))
