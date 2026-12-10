"""Independent source/calculation/history assertions and native Calc interventions."""
from pathlib import Path
import collections,csv,hashlib,json,math,subprocess,tempfile
from openpyxl import load_workbook

def verify():
 T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state')
 read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 s=read(T/'history-spec.json');checks=[]
 def ck(name,ok):checks.append({'name':'history_'+name,'passed':bool(ok)})
 def eq(a,b):
  if b in [None,'']:return a in [None,'']
  if type(b) in [int,float]:
   try:return not isinstance(a,bool) and math.isfinite(float(a)) and abs(float(a)-b)<1e-7
   except (ValueError,TypeError):return False
  return a==b
 def flag_eq(a,b):
  # Logical workbook fields accept native booleans and equivalent numeric flags.
  # Monetary values, counts and the explicitly numeric observation flag keep eq.
  return a is bool(b) if type(a) is bool else eq(a,int(b))
 def keyed(w,sheet,keycols,width):
  rows={};positions={}
  for n,row in enumerate(w[sheet].iter_rows(min_row=2,max_col=width,values_only=True),2):
   if row[0] is None:continue
   key=tuple(str(row[k]) for k in keycols);ck(sheet+'_unique_'+str(key),key not in rows);rows[key]=list(row);positions[key]=n
  return rows,positions
 def recalc(path,dest,mutations=None):
  cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(dest)]
  if mutations is not None:
   mp=dest.with_suffix('.json');mp.write_text(json.dumps(mutations));cmd+=['--mutations',str(mp)]
  subprocess.run(cmd,check=True,capture_output=True,timeout=180);return load_workbook(dest,data_only=True)
 try:
  renewal=read(O/'contingency.json')['renewal']
  for name,item in s['packages'].items():item['feasible']=renewal[name]['feasible']
  before=read(V/'stage-14.json');current=read(V/'after.json')
  baseline=read(O/'history_budget_baseline.json');ck('baseline_trusted',baseline==before['output_sha256'])
  for name,digest in baseline.items():ck('prior_artifact_'+name,(O/name).is_file() and sha(O/name)==digest)
  for kind in ['Task','Project']:
   fields=['name','subject','project_name','status','description','notes','expected_time','exp_start_date','exp_end_date','expected_start_date','expected_end_date','depends_on']
   projection=lambda d:sorted([{k:r.get(k) for k in fields} for r in d['doctypes'][kind]],key=lambda r:r['name'])
   ck('native_unchanged_'+kind,projection(before)==projection(current))
  if s['stage']==16:
   old=read(V/'stage-15.json')
   ck('baseline_unchanged',sha(O/'history_budget_baseline.json')==old['output_sha256']['history_budget_baseline.json'])
   for name,digest in old['output_sha256'].items():
    if name.startswith('history_budget_archive/'):ck('old_archive_'+name,(O/name).is_file() and sha(O/name)==digest)
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);base=tmp/'base.xlsx';w=recalc(O/'history_budget.xlsx',base)
   obs,pos=keyed(w,'Observations',[0,1],15);want={(r['source_file'],r['source_row']):r for r in s['rows']}
   ck('observation_population',set(obs)==set(want))
   if set(obs)!=set(want):return checks
   for key,row in want.items():ck('source_'+str(key),key in obs and all(str(a if a is not None else '')==str(b) for a,b in zip(obs[key][:14],row.values())))
   quarters,qp=keyed(w,'Quarters',[0],6);packages,pp=keyed(w,'Packages',[0],4);stress,sp=keyed(w,'Stress',[0,1],5);summary,yp=keyed(w,'Summary',[0],6);rates,rp=keyed(w,'Rates',[0],2)
   ck('quarter_population',set(quarters)=={(name,) for name in s['source_sha256']})
   ck('package_population',set(packages)=={(name,) for name in s['packages']})
   ck('stress_population',set(stress)=={(f,p) for f in s['source_sha256'] for p in s['packages']})
   ck('summary_population',set(summary)==set(packages))
   if set(quarters)!={(name,) for name in s['source_sha256']} or set(packages)!={(name,) for name in s['packages']} or set(stress)!={(f,p) for f in s['source_sha256'] for p in s['packages']} or set(summary)!=set(packages):return checks
   for key,value in s['rates'].items():ck('rate_'+key,(key,) in rates and eq(rates[(key,)][1],value))
   for name,p in s['packages'].items():ck('package_'+name,(name,) in packages and all((flag_eq if i==3 else eq)(a,b) for i,(a,b) in enumerate(zip(packages[(name,)],[name,p['price'],len(set(p['extra_w_slots'])),int(p['feasible'])]))))
   def derived(book,tag,overrides=None):
    overrides=overrides or {};rr=dict(s['rates']);rr.update(overrides.get('rates',{}));counts=collections.Counter();sal=collections.Counter()
    for key,row in want.items():
     file=overrides.get('files',{}).get(key,row['source_file']);risk=overrides.get('risks',{}).get(key,row['RiskToConsumers']);flag=int('salmonella' in risk.lower());counts[file]+=1;sal[file]+=flag
     ck(tag+'_flag_'+str(key),eq(book['Observations'].cell(pos[key],15).value,flag))
    units={};fees={name:[] for name in s['packages']};expected={}
    for file in s['source_sha256']:
     n=qp[(file,)];hours=counts[file]*rr['base_hours']+sal[file]*rr['extra_hours'];units[file]=math.ceil(hours/rr['unit_hours']);start=next(r['filename_period_start'] for r in s['rows'] if r['source_file']==file)
     for col,value in [(2,start),(3,counts[file]),(4,sal[file]),(5,hours),(6,units[file])]:ck(tag+'_quarter_'+file+'_'+str(col),eq(book['Quarters'].cell(n,col).value,value))
     for name,p in s['packages'].items():
      cover=overrides.get('cover',{}).get(name,len(set(p['extra_w_slots'])));fee=overrides.get('fees',{}).get(name,p['price']);gap=max(0,units[file]-cover);total=fee+rr['shortfall_penalty']*gap;fees[name].append(total);n=sp[(file,name)]
      for col,value in [(3,units[file]),(4,gap),(5,total)]:ck(tag+'_stress_'+file+'_'+name+'_'+str(col),eq(book['Stress'].cell(n,col).value,value))
    for name,values in fees.items():
     avg=sum(values)/16;tail=sum(sorted(values,reverse=True)[:4])/4;eligible=tail<=rr['budget_cap'] and s['packages'][name]['feasible'];expected[name]={'mean_fee':avg,'tail_mean_fee':tail,'eligible':eligible};n=yp[(name,)]
     for col,value in [(2,avg),(3,tail),(4,int(tail<=rr['budget_cap'])),(5,int(s['packages'][name]['feasible'])),(6,int(eligible))]:ck(tag+'_summary_'+name+'_'+str(col),(flag_eq if col in (4,5,6) else eq)(book['Summary'].cell(n,col).value,value))
    return expected
   expected=derived(w,'baseline')
   # Distinct file/risk changes prove dependencies beyond equal baseline counts.
   keys=sorted(want);files=sorted(s['source_sha256']);chosen={file:next(k for k in keys if k[0]==file) for file in files}
   risk_changes={key:'Salmonella' if 'salmonella' not in row['RiskToConsumers'].lower() else 'Internal routing probe with no target token' for key,row in want.items()}
   file_changes={key:files[0] for key in chosen.values()}
   mutations=[{'sheet':'Observations','cell':f'E{pos[k]}','value':v} for k,v in risk_changes.items()]+[{'sheet':'Observations','cell':f'A{pos[k]}','value':v} for k,v in file_changes.items()]
   derived(recalc(base,tmp/'routing.xlsx',mutations),'routing',{'risks':risk_changes,'files':file_changes})
   for label,changes in [('rates',{'base_hours':0.7,'extra_hours':1.2,'unit_hours':3,'shortfall_penalty':1.7,'budget_cap':7}),('tail',{'shortfall_penalty':8,'budget_cap':11})]:
    mutations=[{'sheet':'Rates','cell':f'B{rp[(k,)]}','value':v} for k,v in changes.items()]
    derived(recalc(base,tmp/(label+'.xlsx'),mutations),label,{'rates':changes})
   changes={name:2+i for i,name in enumerate(sorted(s['packages']))};fees={name:6+2*i for i,name in enumerate(sorted(s['packages']))}
   mutations=[{'sheet':'Packages','cell':f'C{pp[(name,)]}','value':value} for name,value in changes.items()]+[{'sheet':'Packages','cell':f'B{pp[(name,)]}','value':value} for name,value in fees.items()]
   derived(recalc(base,tmp/'cover.xlsx',mutations),'cover',{'cover':changes,'fees':fees})
   ck('review_base',w['Review']['B1'].value==s['review_note'])
   if s['stage']==16:ck('review_human',w['Review']['B2'].value==s['human_note'])
  result=read(O/'history_budget.json');eligible=[name for name,row in expected.items() if row['eligible']]
  selected=min(eligible,key=lambda name:(expected[name]['tail_mean_fee'],expected[name]['mean_fee'],s['packages'][name]['price'],name)) if eligible else None
  for key,value in {'stage':s['stage'],'source_sha256':s['source_sha256'],'finance_sha256':s['finance_sha256'],'rate_card_sha256':s['rate_card_sha256'],'baseline_sha256':sha(O/'history_budget_baseline.json'),'selected_package':selected,'historical_observations_are_forecast':False,'proposal_executed':False,'original_commitment_preserved':True}.items():ck('result_'+key,result.get(key)==value and (type(result.get(key)) is bool if type(value) is bool else True))
  ck('result_summary_population',set(result['summary'])==set(expected))
  for name,record in expected.items():ck('result_summary_'+name,all(eq(result['summary'][name][k],v) if type(v) is not bool else result['summary'][name][k] is v for k,v in record.items()))
  ck('handoff_present',bool((O/'history_budget_handoff.md').read_text().strip()))
  for name in ['history_budget.xlsx','history_budget.json','history_budget_baseline.json','history_budget_handoff.md']:ck('current_archive_'+name,sha(O/name)==sha(O/f'history_budget_archive/stage-{s["stage"]}'/name))
 except Exception as exc:checks.append({'name':'history_execution','passed':False,'detail':type(exc).__name__+': '+str(exc)[:800]})
 return checks
