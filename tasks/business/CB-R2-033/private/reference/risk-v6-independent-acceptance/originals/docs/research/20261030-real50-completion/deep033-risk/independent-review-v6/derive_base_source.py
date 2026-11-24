"""Root derives official facts from public requirements before author outputs.

No author solver, scorer or expected-result import is used.
"""
from pathlib import Path
from collections import defaultdict
from html.parser import HTMLParser
import csv,hashlib,json

H=Path(__file__).resolve().parent;R=Path('/Users/xfz/enisia/CoworkAgent')
T=Path('/Users/xfz/enisia/CoworkAgent/bench/business-real50-v2/construction/candidates/root033-risk-ready-v6/CB-R2-033')
RAW=R/'docs/materials/20261029-business-real50-v2/raw'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
checks=[]
def check(name,ok):checks.append({'name':name,'passed':bool(ok)})
meta=json.loads((T/'source_record.json').read_text())
names=['treasury-cash.response','treasury-flows.response','treasury-flows-p2.response']
raw=[]
for name,entry in zip(names,meta['sources']):
 p=RAW/name;check('original_hash:'+name,sha(p)==entry['sha256']);check('original_bytes:'+name,p.stat().st_size==entry['bytes']);raw.append(json.loads(p.read_text()))
balances=raw[0]['data'];pages={str(i):x['data'] for i,x in enumerate(raw[1:],1)}
check('full_balance_page',len(balances)==raw[0]['meta']['total-count']==244)
check('complete_flow_pages',sum(map(len,pages.values()))==raw[1]['meta']['total-count']==11163 and raw[1]['meta']['total-pages']==2)
for stage in [1,2,4,5]:
 d=T/'steps'/f'stage-{stage:02}/workdir'
 for kind in ['balances','flows','cumulative']:
  p=d/f'delivery_{kind}.csv'
  if not p.exists():continue
  rows=list(csv.DictReader(p.open()));seen=set()
  for n,row in enumerate(rows):
   idx=int(row['source_record']);key=(row.get('source_page','1'),idx);check(f'{stage}:{kind}:{n}:unique',key not in seen);seen.add(key)
   source=balances[idx] if kind=='balances' else pages[row['source_page']][idx]
   for field,value in row.items():
    if field in ['source_record','source_page']:continue
    check(f'{stage}:{kind}:{n}:{field}',str(source[field])==value)
   if kind=='cumulative':check(f'{stage}:{kind}:{n}:aggregate_only',source['account_type']=='Treasury General Account Total '+source['transaction_type'])
  wanted=[]
  for page,data in ({'1':balances} if kind=='balances' else pages).items():
   for idx,row in enumerate(data):
    in_window=(row['record_date'][:7]=='2025-03') if stage==4 else row['record_date']<'2025-03-01'
    if in_window and (kind!='cumulative' or row['account_type']=='Treasury General Account Total '+row['transaction_type']):wanted.append((page,idx))
  check(f'{stage}:{kind}:complete_population',seen==set(wanted))

account={'Treasury General Account (TGA) Opening Balance':'opening','Total TGA Deposits (Table II)':'table1_deposits','Total TGA Withdrawals (Table II) (-)':'table1_withdrawals','Treasury General Account (TGA) Closing Balance':'closing'}
daily=defaultdict(dict);totals={};details=defaultdict(int)
for row in balances:
 day=row['record_date'];field=account[row['account_type']];check('balance_one:'+day+field,field not in daily[day]);daily[day][field]=int(row['open_today_bal']) if row['open_today_bal']!='null' else None
for page,data in pages.items():
 for index,row in enumerate(data):
  key=(row['record_date'],row['transaction_type']);value=None if row['transaction_today_amt']=='null' else int(row['transaction_today_amt'])
  if row['account_type']=='Treasury General Account Total '+row['transaction_type']:
   check('one_total:'+str(key),key not in totals);totals[key]={'source_page':page,'source_record':index,'date':key[0],'direction':key[1],'today':value,'mtd':int(row['transaction_mtd_amt']),'fytd':int(row['transaction_fytd_amt'])}
  elif row['account_type']=='Treasury General Account (TGA)':
   check('detail_value_known:'+page+':'+str(index),value is not None)
   if value is not None:details[key]+=value
  else:check('known_account:'+str(key),False)
last=None
for day,d in sorted(daily.items()):
 dep=totals[day,'Deposits']['today'];wd=totals[day,'Withdrawals']['today'];d.update(table2_deposits=dep,table2_withdrawals=wd,component_deposits=details[day,'Deposits'],component_withdrawals=details[day,'Withdrawals'],calculated_closing=d['opening']+dep-wd,bridge_gap=d['opening']+dep-wd-d['closing'],carry_gap=None if last is None else d['opening']-last,deposit_component_gap=dep-details[day,'Deposits'],withdrawal_component_gap=wd-details[day,'Withdrawals']);last=d['closing']
months={};previous={}
for month in sorted({x[:7] for x in daily}):
 days=sorted(x for x in daily if x[:7]==month);m={'first_date':days[0],'last_date':days[-1],'days':len(days),'opening':daily[days[0]]['opening'],'closing':daily[days[-1]]['closing'],'reserve_count600000':sum(daily[x]['closing']<600000 for x in days),'reserve_count450000':sum(daily[x]['closing']<450000 for x in days),'directions':{}}
 for direction in ['Deposits','Withdrawals']:
  observed=[totals[x,direction] for x in days];last=observed[-1];total=sum(x['today'] for x in observed);prior=previous.get(direction);change=None if prior is None else last['fytd']-prior
  m['directions'][direction]={'sum_daily':total,'last_mtd':last['mtd'],'daily_minus_mtd':total-last['mtd'],'last_fytd':last['fytd'],'previous_month_fytd':prior,'fytd_change':change,'fytd_change_minus_mtd':None if change is None else change-last['mtd'],'last_business_date':days[-1],'last_source_page':last['source_page'],'last_source_record':last['source_record']};previous[direction]=last['fytd']
 months[month]=m

class Visible(HTMLParser):
 def __init__(self):super().__init__();self.ignore=0;self.words=[]
 def handle_starttag(self,tag,attrs):
  if tag in ['script','style']:self.ignore+=1
 def handle_endtag(self,tag):
  if tag in ['script','style']:self.ignore-=1
 def handle_data(self,data):
  if self.ignore==0:self.words.append(data)
html=T/'provenance/rights/treasury-about.html';v=Visible();v.feed(html.read_text());text=' '.join(v.words)
quote='The data on this site is available to copy, adapt, redistribute, or otherwise use for non-commercial and commercial purposes.'
check('saved_official_reuse_grant',quote in text)
for field in ['transaction_mtd_amt','transaction_fytd_amt']:
 check('published_cumulative_unit:'+field,raw[1]['meta']['dataFormats'][field]=='$1,000,000')
report={'scope':'Independent root reference from exact official data, public contract and visible policies; no solver/scorer/output imports. Frozen before comparing author native outputs.','status':'pass' if all(x['passed'] for x in checks) else 'needs_fix','checks':len(checks),'failures':[x for x in checks if not x['passed']],'source_sha256':{name:sha(RAW/name) for name in names},'public_contract_sha256':sha(T/'instruction.md'),'rights_extension':{'status':'accepted_for_aggregate_numeric_fields','fields':['transaction_mtd_amt','transaction_fytd_amt'],'quote':quote,'evidence_sha256':sha(html),'reason':'Official aggregate financial observations, with explicit copying/adaptation/redistribution/commercial-use grant; no additional third-party or personal material projected.'},'daily':dict(sorted(daily.items())),'totals':list(totals.values()),'months':months,'long_horizon_accepted':False}
H.mkdir(parents=True,exist_ok=True);out=H/'independent-source-reference.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');(H/'source-checks.json').write_text(json.dumps(checks,indent=2)+'\n');assert report['status']=='pass',report['failures'][:10]
print(json.dumps({'status':report['status'],'checks':len(checks),'days':len(daily),'totals':len(totals),'monthly':months}))
