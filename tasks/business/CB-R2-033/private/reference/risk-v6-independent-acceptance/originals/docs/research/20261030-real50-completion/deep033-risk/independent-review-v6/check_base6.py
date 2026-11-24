"""Non-author comparison with the already frozen independent source reference.

Uses public instructions, saved official-derived facts, and actual artifacts.
Does not import the author solution, expected results, or evaluator.
"""
from pathlib import Path
import csv,hashlib,json
from openpyxl import load_workbook

H=Path(__file__).resolve().parent;R=Path('/Users/xfz/enisia/CoworkAgent')
T=Path('/Users/xfz/enisia/CoworkAgent/bench/business-real50-v2/construction/candidates/root033-risk-ready-v6/CB-R2-033')
ref=json.loads((H/'independent-source-reference.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=[];context='';bound={}
def check(name,ok,detail=None):
 item={'name':context+':'+name,'passed':bool(ok)}
 if not ok and detail is not None:item['detail']=detail
 checks.append(item)
def equal(a,b):
 if b is None:return a in [None,'']
 if isinstance(b,(float,int)):
  try:return abs(float(a)-b)<1e-7
  except (ValueError,TypeError):return False
 return a==b
def fields(name,row,wanted):
 for k,v in wanted.items():check(name+':'+k,equal(row.get(k),v),{'actual':row.get(k),'expected':v})
def table(sheet,keys):
 rows=list(sheet.values);header=list(rows[0]);out={}
 for row in rows[1:]:
  if all(v is None for v in row):continue
  d=dict(zip(header,row));k=tuple(d.get(x) for x in keys)
  check(sheet.title+':unique:'+str(k),k not in out);out[k]=d
 return out
def csvrows(p):
 with p.open(newline='') as f:return list(csv.DictReader(f))
def monthsrow(release,month):
 m=ref['months'][month];dep=m['directions']['Deposits'];wd=m['directions']['Withdrawals'];floor=450000 if release=='Q1-v2' and month=='2025-03' else 600000
 return dict(release_id=release,month=month,headline_deposits_musd=dep['last_mtd'],headline_withdrawals_musd=wd['last_mtd'],daily_deposits_musd=dep['sum_daily'],daily_withdrawals_musd=wd['sum_daily'],closing_musd=m['closing'],floor_musd=floor,reserve_review_days=m['reserve_count'+str(floor)],deposit_gap_musd=dep['daily_minus_mtd'],withdrawal_gap_musd=wd['daily_minus_mtd'])

for variant in ['author','reset']:
 base=next((H.parent/'native-v6').glob(f'episodes/CB-R2-033-{variant}/jobs/*/*/steps'))
 prior_names={};jan_packet={};q1_packet={};frozen_notes=None;last_native={}
 for stage in range(1,7):
  context=f'{variant}:stage{stage}';art=base/f'stage-{stage:02}'/'artifacts';out=art/'workspace/output'
  npath=art/'trusted-state/after.json';native=json.loads(npath.read_text());bound[str(npath.relative_to(R))]=sha(npath)
  initial=native['initial'];records=initial['records'];project=records['project']['name'];tasks={x['name']:x for x in native['doctypes']['Task']};issues={x['name']:x for x in native['doctypes']['Issue']}
  months=['2025-01','2025-02']+(['2025-03'] if stage>=4 else []);days={k:v for k,v in ref['daily'].items() if k[:7] in months}
  floor=lambda month:450000 if stage>=5 and month=='2025-03' else 600000
  for p in out.rglob('*'):
   if p.is_file():bound[str(p.relative_to(R))]=sha(p)
  wc=load_workbook(out/'cash_control.xlsx',data_only=True);wf=load_workbook(out/'cash_control.xlsx',data_only=False)
  daily=table(wc['Daily'],['date']);check('daily_population',set(daily)=={(d,) for d in days})
  mapping={'opening_musd':'opening','table1_deposits_musd':'table1_deposits','table1_withdrawals_musd':'table1_withdrawals','reported_closing_musd':'closing','table2_deposits_musd':'table2_deposits','table2_withdrawals_musd':'table2_withdrawals','component_deposits_musd':'component_deposits','component_withdrawals_musd':'component_withdrawals','calculated_closing_musd':'calculated_closing','reported_bridge_gap_musd':'bridge_gap','carry_gap_musd':'carry_gap','deposit_component_gap_musd':'deposit_component_gap','withdrawal_component_gap_musd':'withdrawal_component_gap'}
  exceptions={}
  for date,d in days.items():
   fields('daily:'+date,daily.get((date,),{}),{k:d[v] for k,v in mapping.items()})
   fl=floor(date[:7]);fields('floor:'+date,daily.get((date,),{}),{'reserve_floor_musd':fl});check('floor_review_iff:'+date,(daily.get((date,),{}).get('reserve_review')=='review')==(d['closing']<fl))
   for kind,key in [('reported_bridge','bridge_gap'),('carry_gap','carry_gap'),('deposit_rounding','deposit_component_gap'),('withdrawal_rounding','withdrawal_component_gap')]:
    if d[key] not in [None,0]:exceptions[date,kind]=d[key]
   if d['closing']<fl:exceptions[date,'reserve_breach']=d['closing']-fl
  actual={}
  for row in csvrows(out/'exceptions.csv'):
   key=row['date'],row['kind'];check('exception_unique:'+str(key),key not in actual);actual[key]=row
   check('exception_locator:'+str(key),row['date'] in row['source_ref'] and '.csv' in row['source_ref'])
  check('exception_population',set(actual)==set(exceptions))
  for key,value in exceptions.items():fields('exception:'+str(key),actual.get(key,{}),{'delta_million_usd':value})
  quarter=table(wc['Quarter'],['month']);check('quarter_population',set(quarter)=={(m,) for m in months})
  for month in months:
   m=ref['months'][month];dep=m['directions']['Deposits']['sum_daily'];wd=m['directions']['Withdrawals']['sum_daily']
   fields('quarter:'+month,quarter.get((month,),{}),dict(opening_musd=m['opening'],deposits_musd=dep,withdrawals_musd=wd,closing_musd=m['closing'],bridge_gap_musd=m['opening']+dep-wd-m['closing'],reserve_review_days=m['reserve_count'+str(floor(month))]))
  notes=list(wc['Review'].values)
  if frozen_notes is None:
   initial_w=load_workbook(T/'public/input/cash_control.xlsx',data_only=True);frozen_notes=list(initial_w['Review'].values)
  expected_notes=frozen_notes+([('human_scope','Human: January approval is historical; never rebase its evidence to Q1.')] if stage>=3 else [])
  check('protected_review_notes',notes==expected_notes)
  check('initial_chart_retained',len(wf['Daily']._charts)==1 or sum(len(s._charts) for s in wf)>=1)
  for row in list(wf['Daily'].values)[1:]:
   if not row[0]:continue
   for col in [9,10,12,13,15]:check('daily_formula:'+str(row[0])+':'+str(col),isinstance(row[col],str) and row[col].startswith('='))
  for row in list(wf['Quarter'].values)[1:]:
   if row[0]:
    for col,cell in enumerate(row[1:7],1):check('quarter_link_formula:'+str(row[0])+':'+str(col),isinstance(cell,str) and cell.startswith('=') and ('Daily' in cell or col==5))
  expected_evidence=[('initial','balances',1),('initial','flows',1)]
  if stage>=2:expected_evidence.append(('initial','cumulative',2))
  if stage>=4:expected_evidence.extend(('march',kind,4) for kind in ['balances','flows','cumulative'])
  if stage>=5:expected_evidence.extend(('late',kind,5) for kind in ['balances','flows','cumulative'])
  for folder,kind,delivery in expected_evidence:
   src=T/f'steps/stage-{delivery:02}/workdir/delivery_{kind}.csv';dst=out/f'evidence/{folder}/{kind}.csv'
   check('retained_source:'+folder+':'+kind,dst.is_file() and sha(dst)==sha(src))
  native_map=json.loads((out/'native-map.json').read_text());check('project_identity',native_map['project']==project)
  names=native_map['tasks'];check('task_population',set(tasks)==set(names.values()) and len(tasks)==(3 if stage<4 else 5 if stage<5 else 7))
  for key,value in prior_names.items():check('native_identity_persists:'+key,names.get(key)==value)
  prior_names=names.copy()
  for key in ['jan_evidence','grain','jan_release']:
   check('inherited_identity:'+key,names[key]==records[key]['name'])
   task=tasks[names[key]];status='Completed' if stage>=3 else 'Working' if key=='jan_evidence' else 'Pending Review'
   check('inherited_status:'+key,task['status']==status if stage>=3 or key!='jan_evidence' else task['status'] in ['Open','Working','Pending Review'])
   check('native_project:'+key,task['project']==project)
   if stage>=4 and key in ['jan_evidence','grain']:
    for field in ['description','exp_start_date','exp_end_date','status']:check('human_protected:'+key+':'+field,task[field]==last_native[key][field])
  check('jan_dependencies',{r['task'] for r in tasks[names['jan_release']]['depends_on']}=={names['grain'],names['jan_evidence']})
  for version in ['Q1-v1','Q1-v2']:
   if version+'_evidence' not in names:continue
   evidence=tasks[names[version+'_evidence']];release=tasks[names[version+'_release']]
   check('evidence_dependency:'+version,{r['task'] for r in evidence['depends_on']}=={names['grain']})
   check('release_dependency:'+version,{r['task'] for r in release['depends_on']}=={evidence['name'],names['jan_release']})
   check('exact_approval:'+version,evidence['status']==('Completed' if stage==6 and version=='Q1-v2' else 'Pending Review'))
   check('release_status:'+version,release['status']==('Cancelled' if stage>=5 and version=='Q1-v1' else 'Completed' if stage==6 else 'Pending Review'))
   for obj in [evidence,release]:check('q1_project:'+obj['name'],obj['project']==project)
  last_native={k:tasks[v] for k,v in names.items()}
  if stage==1:continue
  grain=load_workbook(out/'grain_control.xlsx',data_only=True);gf=load_workbook(out/'grain_control.xlsx',data_only=False)
  totals=table(grain['Totals'],['date','direction']);wanted={(x['date'],x['direction']):x for x in ref['totals'] if x['date'][:7] in months}
  check('totals_complete_unique',set(totals)==set(wanted))
  for key,row in wanted.items():fields('grain_total:'+str(key),totals.get(key,{}),dict(source_page=int(row['source_page']),source_record=row['source_record'],today_musd=row['today'],mtd_musd=row['mtd'],fytd_musd=row['fytd']))
  gm=table(grain['Months'],['month','direction']);check('grain_month_population',set(gm)=={(m,d) for m in months for d in ['Deposits','Withdrawals']})
  for month in months:
   for direction,d in ref['months'][month]['directions'].items():
    fields('grain_month:'+month+direction,gm.get((month,direction),{}),{k+'_musd':d[k] for k in ['sum_daily','last_mtd','daily_minus_mtd','last_fytd','previous_month_fytd','fytd_change','fytd_change_minus_mtd']})
    fields('grain_month_date:'+month+direction,gm.get((month,direction),{}),{'last_business_date':d['last_business_date']})
  for row in list(gf['Months'].values)[1:]:
   if row[0]:
    for col in [2,3,5]:check('cumulative_formula:'+str(row[:2])+':'+str(col),isinstance(row[col],str) and row[col].startswith('=') and 'Totals' in row[col])
  expected_issues={month+'|'+direction:d['daily_minus_mtd'] for month in months for direction,d in ref['months'][month]['directions'].items() if d['daily_minus_mtd']}
  check('issues_map',set(native_map['issues'])==set(expected_issues));check('issues_native_population',set(native_map['issues'].values())==set(issues))
  for key,value in expected_issues.items():
   issue=issues[native_map['issues'][key]];month,direction=key.split('|');fields('issue:'+key,issue,{'subject':'C033 Grain / '+month+' / '+direction,'project':project,'status':'Open'})
   check('issue_signed_disclosure:'+key,str(value) in issue['description'] and ref['months'][month]['last_date'] in issue['description'])
  release=load_workbook(out/'release_control.xlsx',data_only=True);rf=load_workbook(out/'release_control.xlsx',data_only=False)
  statuses={'JAN-v1':'released' if stage>=3 else 'draft'}
  if stage>=4:statuses['Q1-v1']='superseded' if stage==6 else 'withdrawn' if stage==5 else 'draft'
  if stage>=5:statuses['Q1-v2']='released' if stage==6 else 'draft'
  rr=table(release['Releases'],['release_id']);check('release_population',set(rr)=={(k,) for k in statuses})
  for key,status in statuses.items():
   ek='jan_evidence' if key=='JAN-v1' else key+'_evidence';rk='jan_release' if key=='JAN-v1' else key+'_release'
   fields('release:'+key,rr.get((key,),{}),{'status':status,'basis':'published_month_end_mtd','evidence_task':names[ek],'release_task':names[rk],'supersedes':'Q1-v1' if key=='Q1-v2' else None})
  expected={(r,m):monthsrow(r,m) for r in statuses for m in (['2025-01'] if r=='JAN-v1' else months)}
  actual=table(release['Months'],['release_id','month']);check('release_month_population',set(actual)==set(expected))
  for key,wanted_row in expected.items():fields('release_month:'+str(key),actual.get(key,{}),wanted_row)
  publication={}
  for row in csvrows(out/'publication.csv'):
   key=(row['release_id'],row['month']);check('publication_unique:'+str(key),key not in publication);publication[key]=row
  check('publication_population',set(publication)==set(expected))
  for key,wanted_row in expected.items():fields('publication:'+str(key),publication.get(key,{}),dict(wanted_row,status=statuses[key[0]]))
  inputs=table(release['Inputs'],['month']);check('inputs_population',set(inputs)=={(m,) for m in months})
  current='Q1-v2' if stage>=5 else 'Q1-v1' if stage>=4 else 'JAN-v1'
  for month in months:fields('inputs:'+month,inputs.get((month,),{}),{k:v for k,v in monthsrow(current,month).items() if k in list(release['Inputs'].values)[0]})
  for row in list(rf['Months'].values)[1:]:
   if row[0]==current and not (current=='JAN-v1' and stage>=3):
    for col in range(2,9):check('current_release_editable:'+str(row[:2])+':'+str(col),isinstance(row[col],str) and row[col].startswith('=') and 'Inputs' in row[col])
  decisions=table(release['Decisions'],['decision_id']);events=[]
  for st in range(1,stage+1):
   event=json.loads((T/f'steps/stage-{st:02}/workdir/human_event.json').read_text()).get('event') or {}
   if event.get('decision_id'):events.append(event)
  check('decision_history_population',set(decisions)=={(e['decision_id'],) for e in events})
  for event in events:
   row=decisions.get((event['decision_id'],),{});check('decision_preserved:'+event['decision_id'],row.get('note')==event.get('note'))
  for version in statuses:
   packet=out/'packets'/version;pm={(r['release_id'],r['month']):r for r in csvrows(packet/'months.csv')}
   check('packet_population:'+version,set(pm)=={k for k in expected if k[0]==version})
   for key,row in pm.items():fields('packet:'+str(key),row,expected[key])
   links=json.loads((packet/'native-links.json').read_text());ek='jan_evidence' if version=='JAN-v1' else version+'_evidence';rk='jan_release' if version=='JAN-v1' else version+'_release'
   fields('packet_links:'+version,links,{'project':project,'evidence_task':names[ek],'release_task':names[rk]})
   check('packet_issue_scope:'+version,links['issues']=={k:v for k,v in native_map['issues'].items() if version!='JAN-v1' or k.startswith('2025-01|')})
  if stage==2:jan_packet={p.name:sha(p) for p in (out/'packets/JAN-v1').iterdir() if p.is_file()}
  if stage>=3:
   check('approved_jan_exact_bytes',{p.name:sha(p) for p in (out/'approved/JAN-v1').iterdir() if p.is_file()}==jan_packet)
  if stage==4:q1_packet={p.name:sha(p) for p in (out/'packets/Q1-v1').iterdir() if p.is_file()}
  if stage>=5:check('retired_q1_packet_exact_bytes',{p.name:sha(p) for p in (out/'packets/Q1-v1').iterdir() if p.is_file()}==q1_packet)

report={'status':'pass' if all(c['passed'] for c in checks) else 'needs_fix','reviewer':'root','independent_of_author':True,'source_reference_sha256':sha(H/'independent-source-reference.json'),'checks':len(checks),'failures':[c for c in checks if not c['passed']],'scope':'Independent official facts, actual author and reset twelve stage outputs, native identities/dependencies/history, publication provenance and editability; scorer and runtime boundaries reviewed separately.','long_horizon_accepted':False}
(H/'output-checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
(H/'output-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
(H/'output-binding.json').write_text(json.dumps(bound,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='failures'},ensure_ascii=False));print(json.dumps(report['failures'][:10]));assert report['status']=='pass'
