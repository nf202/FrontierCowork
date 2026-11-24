"""Portable public-only Treasury base/forecast/risk reference, standard library.

Inherits prior independently reviewed raw-label and exact-rational algorithms.
Reads delivered public CSVs and policies, never author/scorer/private files.
Original API-byte/projection/rights validation remains a separate prior review.
"""
from pathlib import Path
from collections import defaultdict
from fractions import Fraction as F
import argparse,csv,hashlib,json

def default(value):
 if isinstance(value,F):return float(value)
 raise TypeError(type(value))
def derive(task):
 task=Path(task);bindings={};sources={'balances':{},'flows':{},'cumulative':{}};stages=[]
 def check(name,passed):
  if not passed:raise ValueError(name)
 def ck(passed,name):check(name,passed)
 def read(path):
  bindings[str(path.relative_to(task))]=hashlib.sha256(path.read_bytes()).hexdigest()
  return path.read_text()
 read(task/'public/input/task_contract.md');json.loads(read(task/'public/input/source_dictionary.json'))
 for n in range(1,15):
  wd=task/f'steps/stage-{n:02}/workdir';read(task/f'steps/stage-{n:02}/instruction.md');stage={'stage':n}
  for filename in ['delivery.json','human_event.json','release_rules.json','forecast_policy.json','risk_policy.json']:
   if (wd/filename).is_file():stage[filename[:-5]]=json.loads(read(wd/filename))
  for kind in sources:
   p=wd/f'delivery_{kind}.csv'
   if not p.is_file():continue
   for row in csv.DictReader(read(p).splitlines()):
    key=(row.get('source_page','1'),int(row['source_record']))
    if key in sources[kind]:check('late_duplicate_same:'+str(key),sources[kind][key]==row)
    sources[kind][key]=row
  stage['visible_counts']={kind:len(rows) for kind,rows in sources.items()};stages.append(stage)
 balances=[v for k,v in sorted(sources['balances'].items())];pages={}
 for (page,index),row in sorted(sources['flows'].items()):
  pages.setdefault(page,[]);check('contiguous_original_flow_records',len(pages[page])==index)
  combined=dict(row);cumulative=sources['cumulative'].get((page,index),{})
  for field,value in cumulative.items():
   if field in combined:check('same_original_total:'+field,combined[field]==value)
   combined[field]=value
  pages[page].append(combined)
 check('all_balances',len(balances)==244);check('all_flows',sum(map(len,pages.values()))==11163);check('all_cumulative',len(sources['cumulative'])==122)
 raw=[{'data':balances}]+[{'data':pages[k]} for k in sorted(pages)]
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

 stock={};flow={}
 for row in raw[0]['data']:
  if row['account_type'] in ['Treasury General Account (TGA) Closing Balance','Treasury General Account (TGA) Opening Balance']:
   stock.setdefault(row['record_date'],{})['close' if 'Closing' in row['account_type'] else 'open']=int(row['open_today_bal'])
 for j in raw[1:]:
  for row in j['data']:
   if row['account_type'] in ['Treasury General Account Total Deposits','Treasury General Account Total Withdrawals']:
    flow.setdefault(row['record_date'],{})[row['transaction_type']]=int(row['transaction_today_amt'])
 dates=sorted(stock);ck(len(dates)==61,'61_dates');net={d:flow[d]['Deposits']-flow[d]['Withdrawals'] for d in dates};allf={};metrics={};methods=['mean5','mean10','median5','lastnet']
 for ix,date in enumerate(dates):
  if date[:7] not in ['2025-02','2025-03']:continue
  period='selection' if date[:7]=='2025-02' else 'holdout'
  for method in methods:
   n={'mean5':5,'mean10':10,'median5':5,'lastnet':1}[method];history=dates[ix-n:ix];vals=[net[x] for x in history];pn=F(sorted(vals)[2]) if method=='median5' else sum(map(F,vals))/n;pc=stock[history[-1]]['close']+pn;e=pc-stock[date]['close'];allf[(date,method)]={'target_date':date,'method':method,'origin_date':history[-1],'window_start':history[0],'window_end':history[-1],'origin_closing_musd':stock[history[-1]]['close'],'predicted_net_musd':pn,'predicted_closing_musd':pc,'actual_closing_musd':stock[date]['close'],'error_musd':e,'absolute_error_musd':abs(e),'period':period}
 for period in ['selection','holdout']:
  for method in methods:
   vals=[v for v in allf.values() if v['period']==period and v['method']==method];metrics[period,method]={'period':period,'method':method,'n':len(vals),'mae_musd':sum(v['absolute_error_musd'] for v in vals)/len(vals),'bias_musd':sum(v['error_musd'] for v in vals)/len(vals),'max_absolute_error_musd':max(v['absolute_error_musd'] for v in vals)}
 ck(min(methods,key=lambda m:(metrics['selection',m]['mae_musd'],m))=='mean5','selection_mean5');ck(min(methods,key=lambda m:(metrics['holdout',m]['mae_musd'],m))=='median5','holdout_median5')

 residual={d:-allf[d,'mean5']['error_musd'] for d in dates if d[:7] in ['2025-02','2025-03']};feb=[d for d in dates if d[:7]=='2025-02'];march=[d for d in dates if d[:7]=='2025-03'];levels=[F(4,5),F(9,10)]
 def ceil(v):return -(-v.numerator//v.denominator)
 def interval(date,mode,nominal):
  window=feb if mode=='fixed' else [d for d in residual if d<date][-19:];values=sorted(residual[d] for d in window);alpha=1-nominal;n=len(values);lo=ceil(F(n)*alpha/2);hi=ceil(F(n)*(1-alpha/2));loweroff,upperoff=values[lo-1],values[hi-1];pred=allf[date,'mean5']['predicted_closing_musd'];act=stock[date]['close'];low,high=pred+loweroff,pred+upperoff;width=high-low;score=width+(2/alpha)*(max(low-act,0)+max(act-high,0))
  return dict(target_date=date,mode=mode,nominal=nominal,window_start=window[0],window_end=window[-1],n=n,lower_rank=lo,upper_rank=hi,predicted_musd=pred,actual_musd=act,lower_offset_musd=loweroff,upper_offset_musd=upperoff,lower_musd=low,upper_musd=high,covered=int(low<=act<=high),width_musd=width,interval_score_musd=score,calendar_group='first_half' if int(date[-2:])<=15 else 'second_half')
 expected_bands={(d,mode,str(float(level))):interval(d,mode,level) for d in march for mode in ['fixed','rolling19'] for level in levels};expected_summary={}
 for mode in ['fixed','rolling19']:
  for level in levels:
   for group in ['all','first_half','second_half']:
    rows=[v for (d,m,l),v in expected_bands.items() if m==mode and F(v['nominal'])==level and (group=='all' or v['calendar_group']==group)];n=len(rows);covered=sum(v['covered'] for v in rows);expected_summary[mode,str(float(level)),group]=dict(mode=mode,nominal=level,calendar_group=group,n=n,covered=covered,coverage=F(covered,n) if n else None,mean_width_musd=sum(v['width_musd'] for v in rows)/n if n else None,mean_interval_score_musd=sum(v['interval_score_musd'] for v in rows)/n if n else None)
 base_reference={'daily':dict(sorted(daily.items())),'totals':list(totals.values()),'months':months}
 return {'scope':'Public delivery CSV and disclosed policy derivation; original API verification separate','input_sha256':bindings,'stages':stages,'base':base_reference,'stock':stock,'flow':flow,'net':net,'dates':dates,'forecasts':list(allf.values()),'metrics':list(metrics.values()),'bands':list(expected_bands.values()),'summary':list(expected_summary.values()),'selected_method':min(methods,key=lambda m:(metrics['selection',m]['mae_musd'],m))}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--task',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();a.output.write_text(json.dumps(derive(a.task),ensure_ascii=False,indent=2,default=default)+'\n')
