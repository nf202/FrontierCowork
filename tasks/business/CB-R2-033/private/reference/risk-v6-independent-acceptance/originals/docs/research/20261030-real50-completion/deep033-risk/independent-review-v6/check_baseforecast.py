"""Non-author reference from original FiscalData response records; no author imports."""
from pathlib import Path
from fractions import Fraction as F
import csv,json,hashlib,math,statistics
from openpyxl import load_workbook
R=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parent;H=D.parent;T=Path('/Users/xfz/enisia/CoworkAgent/bench/business-real50-v2/construction/candidates/root033-risk-ready-v6/CB-R2-033');RAW=R/'docs/materials/20261029-business-real50-v2/raw';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();report={'checks':0,'issues':[],'source_sha256':{},'evidence_sha256':{}}
def ck(ok,name):
 report['checks']+=1
 if not ok:report['issues'].append(name)
def eq(a,b):
 if isinstance(b,(int,float,F)):
  try:return math.isfinite(float(a)) and abs(float(a)-float(b))<1e-6
  except (ValueError,TypeError):return False
 return a==b
def fields(got,expected,label):
 for k,v in expected.items():ck(eq(got.get(k),v),label+':'+k)
def sheet(book,name,keys):
 s=book[name];hs=[c.value for c in s[1]];items=[dict(zip(hs,row)) for row in s.iter_rows(min_row=2,values_only=True) if row[0] is not None];out={tuple(str(r[k]) for k in keys):r for r in items};ck(len(items)==len(out),'unique:'+name);return out
record=json.loads((T/'source_record.json').read_text());raw=[]
for n,r in zip(['treasury-cash','treasury-flows','treasury-flows-p2'],record['sources']):
 p=RAW/(n+'.response');ck(sha(p)==r['sha256'],'rawsha:'+n);report['source_sha256'][str(p.relative_to(R))]=sha(p);raw.append(json.loads(p.read_text()))
ck(len(raw[0]['data'])==244,'raw_balances244');ck(sum(len(j['data']) for j in raw[1:])==11163,'raw_flows11163')
for kind,file in [('balances','source_balances.csv'),('flows','source_flows.csv')]:
 rows=list(csv.DictReader((T/'steps/stage-10/tests'/file).open()));ck(len(rows)==(244 if kind=='balances' else 11163),'projection_count:'+kind)
 for r in rows:
  src=raw[0]['data'][int(r['source_record'])] if kind=='balances' else raw[int(r['source_page'])]['data'][int(r['source_record'])]
  for k,v in r.items():
   if k in ['source_page','source_record']:continue
   ck(v==('null' if src[k] is None else str(src[k])),'projection:'+kind+':'+r['source_record']+':'+k)
# Raw account labels, not scorer CSV or author feasibility, define the reference.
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
report['metrics']={str(k):{f:float(v) if isinstance(v,F) else v for f,v in value.items()} for k,value in metrics.items()};report['stages']=[]
for role in ['author','nop','reset']:
 E=H/'native-v6';coll=json.loads((E/'collection.json').read_text())
 for rel,h in coll['sha256'].items():ck(sha(E/rel)==h,'collection:'+role+':'+rel)
 roots=list(E.glob(f'episodes/CB-R2-033-{role}/jobs/*/*/steps'));ck(len(roots)==1,'single_trial:'+role);root=roots[0]
 for stage in range(1,11):
  P=root/f'stage-{stage:02}';ev=json.loads((P/'verifier/evaluation.json').read_text());ck(ev['reward']==(0 if role=='nop' else 1),'reward:'+role+str(stage))
  if stage<7 or role=='nop':continue
  O=P/'artifacts/workspace/output';V=P/'artifacts/trusted-state';book=load_workbook(O/'forecast.xlsx',data_only=True);active=methods[:2] if stage==7 else methods;periods=['selection'] if stage<=8 else ['selection','holdout'];expected={k:v for k,v in allf.items() if k[1] in active and v['period'] in periods}
  data=sheet(book,'Data',['date']);ck(set(data)=={(d,) for d in dates},'data_dates:'+role+str(stage))
  for date in dates:fields(data[date,],{'date':date,'closing_musd':stock[date]['close'],'deposits_musd':flow[date]['Deposits'],'withdrawals_musd':flow[date]['Withdrawals'],'net_musd':net[date]},'raw_data:'+role+str(stage)+date)
  f=sheet(book,'Forecasts',['target_date','method']);ck(set(f)==set(expected),'forecast_keys:'+role+str(stage))
  for key,v in expected.items():fields(f[key],v,'forecast:'+role+str(stage)+str(key))
  export=list(csv.DictReader((O/'forecast.csv').open()));ec={(r['target_date'],r['method']):r for r in export};ck(len(ec)==len(export)==len(expected),'csv_keys:'+role+str(stage))
  for key,v in expected.items():fields(ec[key],v,'csv:'+role+str(stage)+str(key))
  m=sheet(book,'Metrics',['period','method']);ek={(p,x) for p in periods for x in active};ck(set(m)==ek,'metrics_keys')
  for key in ek:fields(m[key],metrics[key],'metric:'+role+str(stage)+str(key))
  selected=min(active,key=lambda x:(metrics['selection',x]['mae_musd'],x));fields(json.loads((O/'selection.json').read_text()),{'method':selected,'selection_period':'2025-02','criterion':'mae','mae_musd':metrics['selection',selected]['mae_musd'],'selection_n':19,'methods':sorted(active)},'selection:'+role+str(stage))
  before=json.loads((V/'stage-6.json').read_text());after=json.loads((V/'after.json').read_text())
  for rel,h in before['output_sha256'].items():ck(sha(O/rel)==h,'base_immutable:'+role+str(stage)+rel)
  for typ in ['Task','Issue']:
   now={x['name']:x for x in after['doctypes'][typ]}
   for old in before['doctypes'][typ]:
    ck(old['name'] in now,'base_id');fields(now[old['name']],{k:old.get(k) for k in ['name','subject','status','description','exp_start_date','exp_end_date','project','company','depends_on','expected_time']},'base_native:'+typ)
  tasks={t['subject']:t for t in after['doctypes']['Task']};mapping=json.loads((O/'native-map.json').read_text());control=json.loads((O/'forecast_control.json').read_text());last=mapping['tasks']['Q1-v2_release']
  for ix,job in enumerate(['development','selection','holdout'],7):
   task=tasks['C033 Forecast / '+job];ck(task['status']==('Completed' if stage>ix else 'Working' if stage==ix else 'Pending Review'),'new_status:'+job);ck([d['task'] for d in task['depends_on']]==[last],'new_deps:'+job);ck(control['tasks'][job]==task['name'],'new_identity:'+job);last=task['name']
  if stage>=9:
   old=json.loads((V/'stage-8.json').read_text());ck(sha(O/'selection.json')==sha(O/'forecast-approved/selection.json')==old['output_sha256']['selection.json'],'exact_approval:'+role+str(stage))
  for st in range(7,stage+1):
   ss=after if st==stage else json.loads((V/f'stage-{st}.json').read_text())
   for name in ['forecast.xlsx','forecast.csv','selection.json','forecast_control.json','forecast_handoff.md']:ck(sha(O/'forecast-history'/f'stage-{st:02}'/name)==ss['output_sha256'][name],'history:'+role+str(stage)+str(st)+name)
  if stage==10:
   sens=sheet(book,'Sensitivity',['target_date']);included=[]
   for ix,date in enumerate(dates):
    if date[:7]!='2025-03':continue
    bridge=stock[date]['open']+net[date]-stock[date]['close'];carry=stock[date]['open']-stock[dates[ix-1]]['close'];inc=int(bridge==carry==0);f=allf[date,selected];fields(sens[date,],{'bridge_gap_musd':bridge,'carry_gap_musd':carry,'included':inc,'predicted_closing_musd':f['predicted_closing_musd'],'actual_closing_musd':stock[date]['close'],'absolute_error_musd':f['absolute_error_musd']},'sensitivity:'+date)
    if inc:included.append(f['absolute_error_musd'])
   sm=sheet(book,'SensitivityMetrics',['metric']);vals={'full_n':21,'full_mae_musd':metrics['holdout',selected]['mae_musd'],'included_n':len(included),'included_mae_musd':sum(included)/len(included) if included else None}
   for k,v in vals.items():fields(sm[k,],{'value':v},'sensitivity_metrics:'+k)
   report['sensitivity']={k:float(v) if isinstance(v,F) else v for k,v in vals.items()}
  report['stages'].append({'role':role,'stage':stage,'forecast_rows':len(expected),'selection':selected,'handoff':(O/'forecast_handoff.md').read_text(),'workbook_sha256':sha(O/'forecast.xlsx')})
report['status']='pass' if not report['issues'] else 'needs_fix';(D/'base-forecast-source-native.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['stages','metrics','evidence_sha256','source_sha256']},indent=2))
