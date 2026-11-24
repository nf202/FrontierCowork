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
summaryserial={str(k):{f:float(v) if isinstance(v,F) else v for f,v in row.items()} for k,row in expected_summary.items()};report['independent_expected_summary']=summaryserial;report['stages']=[]
for role in ['author','reset']:
 root=next((H/'native-v6').glob(f'episodes/CB-R2-033-{role}/jobs/*/*/steps'))
 for stage in range(11,15):
  P=root/f'stage-{stage:02}';O=P/'artifacts/workspace/output';V=P/'artifacts/trusted-state';book=load_workbook(O/'risk.xlsx',data_only=True);formulas=load_workbook(O/'risk.xlsx',data_only=False);data=sheet(book,'Data',['date']);ck(set(data)=={(d,) for d in dates},'all61dates')
  for date in dates:fields(data[date,],dict(date=date,closing_musd=stock[date]['close'],deposits_musd=flow[date]['Deposits'],withdrawals_musd=flow[date]['Withdrawals'],net_musd=net[date]),'data:'+role+str(stage)+date)
  points=sheet(book,'Points',['target_date']);ck(set(points)=={(d,) for d in residual},'all40points')
  for date,value in residual.items():fields(points[date,],dict(target_date=date,origin_date=allf[date,'mean5']['origin_date'],predicted_musd=allf[date,'mean5']['predicted_closing_musd'],actual_musd=stock[date]['close'],residual_musd=value,period='calibration' if date[:7]=='2025-02' else 'diagnostic'),'point:'+role+str(stage)+date)
  calibration=sheet(book,'Calibration',['nominal']);ck(set(calibration)=={(str(float(x)),) for x in levels},'calibration_levels')
  record=json.loads((O/'calibration.json').read_text());fields(record,{'method':'mean5','selection_sha256':sha(O/'selection.json'),'period':'2025-02','n':19,'quantile_rule':'nearest_rank_no_interpolation'},'calibration_record');ck(len(record['levels'])==2,'calibration_record_levels')
  for level in levels:
   row=expected_bands[march[0],'fixed',str(float(level))];expect={k:row[k] for k in ['nominal','n','lower_rank','upper_rank','lower_offset_musd','upper_offset_musd']};fields(calibration[str(float(level)),],expect,'calibration');fields(next(v for v in record['levels'] if eq(v['nominal'],level)),{k:v for k,v in expect.items() if k!='n'},'record_level')
  bands=sheet(book,'Bands',['target_date','mode','nominal']);modes=['fixed'] if stage==11 else ['fixed','rolling19'];wanted={k:v for k,v in expected_bands.items() if k[1] in modes};ck(set(bands)==set(wanted),'bands_population:'+role+str(stage))
  for key,values in wanted.items():fields(bands[key],values,'band:'+role+str(stage)+str(key))
  rows=list(csv.DictReader((O/'risk_intervals.csv').open()));export={(r['target_date'],r['mode'],str(float(r['nominal']))):r for r in rows};ck(len(rows)==len(export)==len(wanted) and set(export)==set(wanted),'export_keys')
  for key,values in wanted.items():fields(export[key],values,'csv:'+role+str(stage)+str(key))
  summary=sheet(book,'Summary',['mode','nominal','calendar_group']);wanted_s={k:v for k,v in expected_summary.items() if k[0] in modes and (stage>=13 or k[2]=='all')};ck(set(summary)==set(wanted_s),'summary_keys')
  for key,values in wanted_s.items():fields(summary[key],values,'summary:'+role+str(stage)+str(key))
  if stage==14:
   decision=sheet(book,'Decision',['mode','nominal']);ck(set(decision)=={(m,str(float(l))) for m in modes for l in levels},'decision_keys')
   for m in modes:
    for l in levels:
     a,b,c=[expected_summary[m,str(float(l)),g] for g in ['all','first_half','second_half']];status='meets_screen' if b['n']>=8 and c['n']>=8 and a['coverage']>=l-F(5,100) and b['coverage']>=l-F(10,100) and c['coverage']>=l-F(10,100) else 'review_required';expect=dict(mode=m,nominal=l,overall_n=a['n'],overall_coverage=a['coverage'],first_half_n=b['n'],first_half_coverage=b['coverage'],second_half_n=c['n'],second_half_coverage=c['coverage'],status=status);fields(decision[m,str(float(l))],expect,'decision:'+m+str(l))
  baseline=json.loads((V/'stage-10.json').read_text());after=json.loads((V/'after.json').read_text());start=json.loads((V/f'stage-{stage}.json').read_text())
  for rel,h in baseline['output_sha256'].items():ck(sha(O/rel)==h,'baseline_file:'+role+str(stage)+rel)
  for typ in ['Task','Issue','Project']:
   current={x['name']:x for x in after['doctypes'][typ]};ck(len(current)==len(after['doctypes'][typ]),'native_unique')
   for old in baseline['doctypes'][typ]:
    ck(old['name'] in current,'native_old_identity');fields(current[old['name']],{k:old.get(k) for k in ['name','subject','project_name','status','description','notes','exp_start_date','exp_end_date','expected_start_date','expected_end_date','project','company','depends_on'] if k in old},'baseline_native:'+typ)
  now={x['name']:x for x in after['doctypes']['Task']}
  for old in start['doctypes']['Task']:
   fields(now[old['name']],{k:old.get(k) for k in ['name','subject','description','exp_start_date','exp_end_date','project','company','depends_on']},'protected_current_start')
   if old['status']=='Completed':ck(now[old['name']]['status']=='Completed','completed_unchanged')
  tasks={x['subject']:x for x in after['doctypes']['Task']};control=json.loads((O/'risk_control.json').read_text());last=tasks['C033 Forecast / holdout']['name'];ck(len(tasks)==len(baseline['doctypes']['Task'])+4,'exact_four_new');ck(len(after['doctypes']['Issue'])==len(baseline['doctypes']['Issue']),'no_new_issues');ck(len(after['doctypes']['Project'])==len(baseline['doctypes']['Project']),'no_new_projects')
  for ix,job in enumerate(['calibration','monitoring','diagnostics','recommendation'],11):
   task=tasks['C033 Risk / '+job];ck(task['status']==('Completed' if stage>ix else 'Working' if stage==ix else 'Pending Review'),'risk_status:'+job);ck([d['task'] for d in task['depends_on']]==[last],'risk_dependency:'+job);ck(control['tasks'][job]==task['name'],'risk_map:'+job);last=task['name']
  fields(control,dict(stage=stage,project=after['doctypes']['Project'][0]['name'],method='mean5',selection_sha256=sha(O/'selection.json'),calibration_approved=stage>=12,calibration_sha256=sha(O/'calibration.json') if stage>=12 else None),'control_fields')
  if stage>=12:ck(sha(O/'calibration.json')==sha(O/'risk-approved/calibration.json')==baseline.get('output_sha256',{}).get('calibration.json',sha(root/'stage-11/artifacts/workspace/output/calibration.json')),'exact_calibration_approval')
  for prior in range(11,stage+1):
   po=root/f'stage-{prior:02}/artifacts/workspace/output'
   for name in ['risk.xlsx','risk_intervals.csv','calibration.json','risk_control.json','risk_handoff.md']:ck(sha(O/'risk-history'/f'stage-{prior:02}'/name)==sha(po/name),'exact_risk_history')
  # All imported primitives are allowed values. Derived facts must be native formulas.
  derive={'Data':['net_musd'],'Points':['predicted_musd','actual_musd','residual_musd'],'Calibration':['n','lower_rank','upper_rank','lower_offset_musd','upper_offset_musd'],'Bands':['n','lower_rank','upper_rank','predicted_musd','actual_musd','lower_offset_musd','upper_offset_musd','lower_musd','upper_musd','covered','width_musd','interval_score_musd'],'Summary':['n','covered','coverage','mean_width_musd','mean_interval_score_musd']}
  if stage==14:derive['Decision']=['overall_n','overall_coverage','first_half_n','first_half_coverage','second_half_n','second_half_coverage','status']
  for name,cols in derive.items():
   heads=[x.value for x in formulas[name][1]]
   for row in list(formulas[name].values)[1:]:
    if row[0] is None:continue
    for field in cols:ck(isinstance(row[heads.index(field)],str) and row[heads.index(field)].startswith('='),'formula:'+role+str(stage)+name+field)
  report['stages'].append({'role':role,'stage':stage,'bands':len(wanted),'summary':len(wanted_s),'workbook_sha256':sha(O/'risk.xlsx'),'handoff':(O/'risk_handoff.md').read_text(),'review_notes':list(book['Review'].values)})
report['status']='pass' if not report['issues'] else 'needs_fix';report['scope']='Independent original source derivation, exact rational quantile ranks, causal residual windows, native state and archive checks on author/fresh reset outputs; no author solver/reference/scorer imported.';report['evidence_sha256']={str(p.relative_to(R)):sha(p) for p in [T/'release_manifest.json',T/'EXECUTION-FROZEN.json',H/'contract.md',H/'native-v6/collection.json']};(D/'independent-source-native.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['stages','independent_expected_summary','evidence_sha256','source_sha256']},indent=2))
