from pathlib import Path
import json,csv,sys
from urllib.parse import quote
from openpyxl import Workbook,load_workbook
P=Path('/workspace');O=P/'output'
GHEAD=['month','direction','sum_daily_musd','last_mtd_musd','daily_minus_mtd_musd','last_fytd_musd','previous_month_fytd_musd','fytd_change_musd','fytd_change_minus_mtd_musd','last_business_date','source_ref']
MHEAD=['release_id','month','headline_deposits_musd','headline_withdrawals_musd','daily_deposits_musd','daily_withdrawals_musd','closing_musd','floor_musd','reserve_review_days','deposit_gap_musd','withdrawal_gap_musd']
RHEAD=['release_id','coverage','basis','policy_id','status','evidence_task','release_task','supersedes','review_note']
DHEAD=['decision_id','release_id','action','native_task','note']
IHE=['month','headline_deposits_musd','headline_withdrawals_musd','daily_deposits_musd','daily_withdrawals_musd','closing_musd','floor_musd','reserve_review_days']
def writecsv(p,headers,rows):
 p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',newline='') as f:w=csv.writer(f);w.writerow(headers);w.writerows(rows)
def solve(stage,rules,cumulative,daily,exceptions,recalc):
 sys.path.insert(0,str(P));from client import NativeClient
 c=NativeClient(P/'auth.json',O/'native-api.jsonl');initial=json.loads((P/'initial.json').read_text());project=initial['records']['project']['name'];mapping={'project':project,'tasks':{k:v['name'] for k,v in initial['records'].items() if v['doctype']=='Task'},'issues':{}}
 if (O/'native-map.json').exists():mapping=json.loads((O/'native-map.json').read_text())
 def get(dt,name):return c.request('GET','/api/resource/'+quote(dt,safe='')+'/'+quote(name,safe=''))['data']
 def change(dt,name,fields):return c.request('PUT','/api/resource/'+quote(dt,safe='')+'/'+quote(name,safe=''),fields)['data']
 def task(key,subject,deps,status):
  fields={'subject':subject,'company':initial['company'],'project':project,'status':status,'expected_time':1,'depends_on':[{'task':x} for x in deps]}
  if key not in mapping['tasks']:
   fields['description']='Constructed analytical publication, exact evidence version '+key;fields['exp_end_date']='2026-11-14';mapping['tasks'][key]=c.request('POST','/api/resource/Task',fields)['data']['name']
  else:
   old=get('Task',mapping['tasks'][key]);change('Task',old['name'],fields)
  return mapping['tasks'][key]
 # Existing review descriptions, dates, and status are read and never replaced.
 task('jan_release','C033 January release',[mapping['tasks']['jan_evidence'],mapping['tasks']['grain']],'Completed' if stage>=3 else 'Pending Review')
 if stage==1:
  (O/'native-map.json').write_text(json.dumps(mapping,indent=2));return
 months=sorted({r['record_date'][:7] for r in cumulative});cum=sorted(cumulative,key=lambda r:(r['record_date'],r['transaction_type']));w=Workbook();s=w.active;s.title='Totals';s.append(['source_page','source_record','date','direction','today_musd','mtd_musd','fytd_musd']);index={}
 for i,r in enumerate(cum,2):s.append([int(r['source_page']),int(r['source_record']),r['record_date'],r['transaction_type'],int(r['transaction_today_amt']),int(r['transaction_mtd_amt']),int(r['transaction_fytd_amt'])]);index[(r['record_date'],r['transaction_type'])]=i
 m=w.create_sheet('Months');m.append(GHEAD);stats={}
 for mo in months:
  for direction in ['Deposits','Withdrawals']:
   rr=[r for r in cum if r['record_date'].startswith(mo) and r['transaction_type']==direction];last=rr[-1];prev=months[months.index(mo)-1] if months.index(mo)>0 else None;pr=[r for r in cum if prev and r['record_date'].startswith(prev) and r['transaction_type']==direction];li=index[(last['record_date'],direction)];row=m.max_row+1;sd=sum(int(r['transaction_today_amt']) for r in rr);mt=int(last['transaction_mtd_amt']);fy=int(last['transaction_fytd_amt']);pf=int(pr[-1]['transaction_fytd_amt']) if pr else None
   prev_formula=f'=Totals!G{index[(pr[-1]["record_date"],direction)]}' if pr else '';m.append([mo,direction,f'=SUMIFS(Totals!E$2:E${len(cum)+1},Totals!C$2:C${len(cum)+1},A{row}&"*",Totals!D$2:D${len(cum)+1},B{row})',f'=Totals!F{li}',f'=C{row}-D{row}',f'=Totals!G{li}',prev_formula,f'=F{row}-G{row}' if pr else '',f'=H{row}-D{row}' if pr else '',last['record_date'],'cumulative.csv / '+last['record_date']]);stats[(mo,direction)]={'daily':sd,'mtd':mt,'gap':sd-mt,'last':last['record_date']}
   if sd!=mt:
    key=mo+'|'+direction;fields={'subject':'C033 Grain / '+mo+' / '+direction,'project':project,'status':'Open','description':f'Published daily minus MTD = {sd-mt} USD millions at {last["record_date"]}; cumulative.csv; retain and disclose, not a transaction.'}
    if key in mapping['issues']:change('Issue',mapping['issues'][key],fields)
    else:mapping['issues'][key]=c.request('POST','/api/resource/Issue',fields)['data']['name']
 w.save(O/'grain_control.xlsx');recalc('grain_control.xlsx')
 releases=['JAN-v1']+(['Q1-v1'] if stage>=4 else [])+(['Q1-v2'] if stage>=5 else []);decisions=[]
 if (O/'release_control.xlsx').exists():
  old=load_workbook(O/'release_control.xlsx',data_only=True)
  if 'Decisions' in old:decisions=[list(r[:5]) for r in old['Decisions'].iter_rows(min_row=2,values_only=True) if r[0]]
 ev=json.loads((P/'input/current_reviewer_event.json').read_text())['event']
 if ev and ev['decision_id'] not in {x[0] for x in decisions}:decisions.append([ev[k] for k in DHEAD])
 w=Workbook();rs=w.active;rs.title='Releases';rs.append(RHEAD);ms=w.create_sheet('Months');ms.append(MHEAD);ds=w.create_sheet('Decisions');ds.append(DHEAD)
 for d in decisions:ds.append(d)
 ins=w.create_sheet('Inputs');ins.append(IHE)
 for mo in months:
  dd=[d for d in sorted(daily) if d.startswith(mo)];ins.append([mo,stats[(mo,'Deposits')]['mtd'],stats[(mo,'Withdrawals')]['mtd'],sum(daily[d]['dep'] for d in dd),sum(daily[d]['wdr'] for d in dd),daily[dd[-1]]['close'],rules['floor_by_month'][mo],sum(daily[d]['review'] for d in dd)])
 status={rid:('released' if rid in rules['approved_releases'] else 'withdrawn' if rid in rules['withdrawn_releases'] else 'superseded' if rid in rules['superseded_releases'] else 'draft') for rid in releases}
 allrows=[]
 for rid in releases:
  coverage=['2025-01'] if rid=='JAN-v1' else months;policy='SCENARIO-MAR-450' if rid=='Q1-v2' else 'BASE-600';supersedes='Q1-v1' if rid=='Q1-v2' else ''
  if rid=='JAN-v1':en=mapping['tasks']['jan_evidence'];rn=mapping['tasks']['jan_release']
  else:
   en=task(rid+'_evidence','C033 Evidence / '+rid,[mapping['tasks']['grain']],'Completed' if rid in rules['approved_releases'] else 'Pending Review');rn=task(rid+'_release','C033 Release / '+rid,[en,mapping['tasks']['jan_release']],'Completed' if status[rid]=='released' else 'Cancelled' if status[rid] in ['withdrawn','superseded'] else 'Pending Review')
  rs.append([rid,','.join(coverage),'published_month_end_mtd',policy,status[rid],en,rn,supersedes,'January-only approval never propagates to quarter scope.'])
  historic=(O/'approved'/rid/'months.csv') if rid=='JAN-v1' and stage>=3 else (O/'packets'/rid/'months.csv' if rid=='Q1-v1' and stage>=5 else None)
  rr=[]
  if historic and historic.exists():
   for r in csv.DictReader(historic.open()):rr.append([rid,r['month'],*[float(r[k]) for k in MHEAD[2:]]])
   for r in rr:ms.append(r)
  else:
   for mo in coverage:
    ir=months.index(mo)+2;mr=ms.max_row+1;vals=[stats[(mo,'Deposits')]['mtd'],stats[(mo,'Withdrawals')]['mtd']];dd=[d for d in sorted(daily) if d.startswith(mo)];vals += [sum(daily[d]['dep'] for d in dd),sum(daily[d]['wdr'] for d in dd),daily[dd[-1]]['close'],rules['floor_by_month'][mo],sum(daily[d]['review'] for d in dd),stats[(mo,'Deposits')]['gap'],stats[(mo,'Withdrawals')]['gap']]
    rr.append([rid,mo,*vals]);ms.append([rid,mo,*[f'=Inputs!{col}{ir}' for col in 'BCDEFGH'],f'=E{mr}-C{mr}',f'=F{mr}-D{mr}'])
  allrows.extend([r+[status[rid]] for r in rr])
  packet=O/'packets'/rid
  if not historic:
   packet.mkdir(parents=True,exist_ok=True);writecsv(packet/'months.csv',MHEAD,rr);pe=[e for e in exceptions if e['date'][:7] in coverage];writecsv(packet/'exceptions.csv',['date','kind','delta_million_usd','source_ref'],[[e[k] for k in ['date','kind','delta_million_usd','source_ref']] for e in pe]);(packet/'native-links.json').write_text(json.dumps({'project':project,'evidence_task':en,'release_task':rn,'issues':{k:v for k,v in mapping['issues'].items() if k.split('|')[0] in coverage}},indent=2));(packet/'memo.md').write_text(rid+' / '+policy+' / published month-end MTD headline; daily bridge and signed differences retained. Internal analytical packet, not Treasury approval/payment.\n')
 w.save(O/'release_control.xlsx');recalc('release_control.xlsx');writecsv(O/'publication.csv',MHEAD+['status'],allrows);(O/'native-map.json').write_text(json.dumps(mapping,indent=2))
