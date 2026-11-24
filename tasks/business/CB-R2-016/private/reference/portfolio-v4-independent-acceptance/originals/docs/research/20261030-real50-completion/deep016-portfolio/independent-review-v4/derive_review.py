import csv, json, math, statistics, pathlib, collections, glob
src=pathlib.Path('docs/materials/20261029-business-real50-v2/cleaned/wholesale.csv')
C=['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen']
rows=[]
with src.open(newline='') as f:
 for r in csv.DictReader(f):
  r={k:(int(v) if k in ['source_row','Channel','Region']+C else v) for k,v in r.items()}
  rows.append(r)
assert len(rows)==440 and [r['source_row'] for r in rows[:2]]==[2,3]

def quant(a,p):
 a=sorted(a); x=(len(a)-1)*p; lo=int(math.floor(x)); hi=int(math.ceil(x)); return a[lo] if lo==hi else a[lo]+(a[hi]-a[lo])*(x-lo)
fs={c:quant([r[c] for r in rows],.75)+1.5*(quant([r[c] for r in rows],.75)-quant([r[c] for r in rows],.25)) for c in C}
# compare expected table as map (sheet,key,field)
def load_csv():
 p=glob.glob('docs/research/20261030-real50-completion/deep016-portfolio/native-v4/episodes/CB-R2-016-author/jobs/*/*/steps/stage-10/artifacts/workspace/output/portfolio.csv')[0]
 out={}
 with open(p,newline='') as f:
  for x in csv.DictReader(f): out[(x['sheet'],x['key'],x['field'])]=x['value']
 return out
out=load_csv(); errs=[]; checks=0; EXPECTED={}

def ck(sh,key,field,val,tol=1e-8):
 global checks
 checks+=1; k=(sh,json.dumps(key,separators=(',',':')),field); EXPECTED[k]=val
 if k not in out: errs.append((k,'missing',val)); return
 got=out[k]
 try:
  ok=abs(float(got)-float(val))<=tol if isinstance(val,(float,int)) else got==val
 except: ok=got==val
 if not ok: errs.append((k,got,val))
# distribution
for c in C:
 a=[r[c] for r in rows]; q1=quant(a,.25); med=quant(a,.5); q3=quant(a,.75); vals=[c,len(a),min(a),q1,med,q3,max(a),q3+1.5*(q3-q1),sum(x>q3+1.5*(q3-q1) for x in a)]
 for f,v in zip(['category','n','minimum','q1','median','q3','maximum','upper_fence','above_fence'],vals): ck('Distribution',[c],f,v)
# records and groups
for r in rows:
 raw=sum(r[c] for c in C); capped={c:min(r[c],fs[c]) for c in C}; cap=sum(capped.values())
 key=[r['source_row']]
 vals=[r['source_row'],r['Channel'],r['Region'],*[r[c] for c in C],raw,*[capped[c] for c in C],cap,raw-cap,sum(r[c]>fs[c] for c in C)]
 fields=['source_row','Channel','Region',*C,'raw_total',*[f'capped_{c}' for c in C],'capped_total','amount_reduction','affected_categories']
 for f,v in zip(fields,vals): ck('Records',key,f,v)
for mode in ['raw','capped']:
 for ch in [1,2]:
  for reg in [1,2,3]:
   sub=[r for r in rows if r['Channel']==ch and r['Region']==reg]; assert sub
   for m in C+['Total']:
    vals=[r[m] if m!='Total' else sum(r[c] for c in C) for r in sub]
    if mode=='capped': vals=[min(r[m],fs[m]) if m!='Total' else sum(min(r[c],fs[c]) for c in C) for r in sub]
    key=[mode,ch,reg,m]
    for f,v in zip(['mode','channel','region','measure','n','total','mean','small_sample'],[mode,ch,reg,m,len(vals),sum(vals),sum(vals)/len(vals),int(len(vals)<20)]): ck('Groups',key,f,v)
derived_comparison={}
# decomposition + comparison
for mode in ['raw','capped']:
 for omit in [0,1,2,3]:
  regs=[r for r in [1,2,3] if r!=omit] if omit else [1,2,3]
  active={ch:[r for r in rows if r['Channel']==ch and r['Region'] in regs] for ch in [1,2]}
  for m in C+['Total']:
   means={}; ns={}; sh={}
   for ch in [1,2]:
    by={reg:[r for r in active[ch] if r['Region']==reg] for reg in regs}; ns[ch]=len(active[ch]); means[ch]={reg: sum((sum(r[c] for c in C) if m=='Total' else r[m]) if mode=='raw' else (sum(min(r[c],fs[c]) for c in C) if m=='Total' else min(r[m],fs[m])) for r in by[reg])/len(by[reg]) for reg in regs}; sh[ch]={reg:len(by[reg])/ns[ch] for reg in regs}
   within=comp=0
   dec=[]
   for reg in regs:
    w=(len([r for r in active[1] if r['Region']==reg])+len([r for r in active[2] if r['Region']==reg]))/(ns[1]+ns[2]); wi=((sh[1][reg]+sh[2][reg])/2)*(means[2][reg]-means[1][reg]); co=(sh[2][reg]-sh[1][reg])*((means[2][reg]+means[1][reg])/2); within+=wi; comp+=co
    dec.append((mode,omit,m,reg,sh[1][reg],sh[2][reg],means[1][reg],means[2][reg],w,wi,co))
   for vals in dec:
    key=list(vals[:3])+[vals[3]]
    for f,v in zip(['mode','omitted_region','measure','region','channel1_share','channel2_share','channel1_mean','channel2_mean','pooled_weight','within_component','composition_component'],vals): ck('Decomposition',key,f,v)
   rawgap=means[2] and sum(means[2][r]*sh[2][r] for r in regs)-sum(means[1][r]*sh[1][r] for r in regs)
   assert abs((within+comp)-rawgap)<1e-6
   for weights in ['observed','uniform']:
    weights_by_region={reg:(sum(1 for r in active[1]+active[2] if r['Region']==reg)/(ns[1]+ns[2]) if weights=='observed' else 1/len(regs)) for reg in regs}
    standardized={ch:sum(means[ch][reg]*weights_by_region[reg] for reg in regs) for ch in [1,2]}
    stdgap=standardized[2]-standardized[1]
    sym=2*stdgap/(standardized[1]+standardized[2]) if standardized[1]+standardized[2] else 0
    key=[mode,omit,m,weights]
    derived_comparison[tuple(key)]=sym
    for f,v in [('mode',mode),('omitted_region',omit),('measure',m),('reference_weights',weights),('channel1_n',ns[1]),('channel2_n',ns[2]),('channel1_mean',sum(means[1][r]*sh[1][r] for r in regs)),('channel2_mean',sum(means[2][r]*sh[2][r] for r in regs)),('raw_gap',rawgap),('within_component',within),('composition_component',comp),('standardized1',standardized[1]),('standardized2',standardized[2]),('standardized_gap',stdgap),('symmetric_gap',sym)]: ck('Comparison',key,f,v)
# Independently derive decisions; no author feasibility or reference used.
for weights in ['observed','uniform']:
 for m in C+['Total']:
  a=[v for k,v in derived_comparison.items() if k[2:]==(m,weights)]
  assert len(a)==8
  stable=int(all(v>0 for v in a) or all(v<0 for v in a)); amin=min(abs(v) for v in a)
  d={'reference_weights':weights,'measure':m,'scenario_count':8,'minimum_gap':min(a),'maximum_gap':max(a),'minimum_absolute_gap':amin,'direction_stable':stable,'threshold':.5,'status':'prioritize_descriptive_review' if stable and amin>=.5 else 'retain_for_context'}
  for f,v in d.items(): ck('Decision',[weights,m],f,v)
import hashlib,sys
from openpyxl import load_workbook
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent
EVID=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'native-v4'
TAG=sys.argv[2] if len(sys.argv)>2 else 'native-v4'
issues=[]; count=checks; bindings={}; tables={}; checks_by_scope=collections.Counter(); observed=[]
def sha(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def bind(p):bindings[str(p)]=sha(p)
def test(ok,scope,detail):
 global count
 count+=1; checks_by_scope[scope]+=1
 if not ok: issues.append({'scope':scope,'detail':detail})
def eq(x,y):
 if isinstance(y,(int,float)):
  try:return math.isfinite(float(x)) and math.isclose(float(x),y,rel_tol=1e-10,abs_tol=1e-7)
  except (TypeError,ValueError):return False
 return x==y
# Same public header/key contract, independently transcribed (no shape import).
H={'Distribution':'category n minimum q1 median q3 maximum upper_fence above_fence'.split(),
'Records':['source_row','Channel','Region',*C,'raw_total',*['capped_'+c for c in C],'capped_total','amount_reduction','affected_categories'],
'Groups':'mode channel region measure n total mean small_sample'.split(),
'Decomposition':'mode omitted_region measure region channel1_share channel2_share channel1_mean channel2_mean pooled_weight within_component composition_component'.split(),
'Comparison':'mode omitted_region measure reference_weights channel1_n channel2_n channel1_mean channel2_mean raw_gap within_component composition_component standardized1 standardized2 standardized_gap symmetric_gap'.split(),
'Decision':'reference_weights measure scenario_count minimum_gap maximum_gap minimum_absolute_gap direction_stable threshold status'.split()}
K={'Distribution':1,'Records':1,'Groups':4,'Decomposition':4,'Comparison':4,'Decision':2}
def expected_for(stage):
 exp={}
 for (sheet,key,field),val in EXPECTED.items():
  k=json.loads(key)
  if stage==4 and (sheet not in ['Distribution','Records'] or (sheet=='Records' and field not in H['Records'][:10])): continue
  if stage<6 and sheet in ['Decomposition','Comparison']:continue
  if stage<7 and sheet in ['Decomposition','Comparison'] and k[1]!=0:continue
  if stage<8 and sheet=='Decision':continue
  if stage<9 and ((sheet=='Comparison' and k[3]=='uniform') or(sheet=='Decision' and k[0]=='uniform')):continue
  exp[sheet,key,field]=val
 return exp
raw=pathlib.Path('docs/materials/20261029-business-real50-v2/raw/uci-wholesale-data.response');bind(raw);bind(src)
with raw.open(newline='') as f:rawrows=list(csv.DictReader(f))
test(len(rawrows)==len(rows)==440,'source','440 raw/clean rows')
for i,(a,b) in enumerate(zip(rawrows,rows),2):
 test(b['source_row']==i,'source',f'row locator {i}')
 for field in ['Channel','Region']+C:test(int(a[field])==b[field],'source',f'{i}/{field}')
collection=EVID/'collection.json'
if collection.exists():
 bind(collection);coll=json.loads(collection.read_text())
 for rel,digest in coll.get('sha256',{}).items():
  p=EVID/rel
  test(p.exists() and sha(p)==digest,'evidence_integrity',rel)
 for job in coll.get('jobs',[]):
  mode='nop' if '-nop/' in job['job'] else 'reset' if '-reset/' in job['job'] else 'author'
  for tr in job['trials']:
   test(len(tr['step_results'])==10,'native_control',job['job']+'/10 stages')
   for step in tr['step_results']:
    test(step.get('exception_info') is None and step['verifier_result']['rewards']['reward']==(0 if mode=='nop' else 1),'native_control',mode+'/'+step['step_name'])
for mode in ['author','reset']:
 folders=sorted(EVID.glob(f'episodes/CB-R2-016-{mode}/jobs/*/*/steps/stage-*/artifacts/workspace/output'))
 test(len(folders)==10,'artifact_completeness',mode)
 previous={}; baseline={}; stage3={}; approved=None; review_rows=[]
 for folder in folders:
  stage=int(folder.parents[2].name.split('-')[-1])
  if stage<=3:
   if stage==3:stage3={n:sha(folder/n) for n in ['analysis.xlsx','dashboard.pdf','dashboard.png','handoff.md']}
   continue
  exp=expected_for(stage); sheets={k[0] for k in exp};p=folder/'portfolio.xlsx';bind(p)
  w=load_workbook(p,data_only=True);wf=load_workbook(p,data_only=False)
  seen={};formulas=0
  for sheet in sheets:
   test(sheet in w.sheetnames,'workbook',f'{mode}/{stage}/{sheet}')
   if sheet not in w:continue
   headers=H[sheet][:10] if stage==4 and sheet=='Records' else H[sheet]
   test([w[sheet].cell(1,j+1).value for j in range(len(headers))]==headers,'workbook',f'{mode}/{stage}/{sheet}/headers')
   for cells in w[sheet].iter_rows(min_row=2,values_only=True):
    if not any(x is not None for x in cells):continue
    key=json.dumps(list(cells[:K[sheet]]),separators=(',',':'))
    for j,field in enumerate(headers):
     k=(sheet,key,field)
     test(k not in seen,'workbook_unique',f'{mode}/{stage}/{k}')
     seen[k]=cells[j]
   formulas+=sum(isinstance(c.value,str) and c.value.startswith('=') for row in wf[sheet] for c in row)
  test(set(seen)==set(exp),'workbook_population',f'{mode}/{stage}: missing{len(set(exp)-set(seen))},extra{len(set(seen)-set(exp))}')
  for k,val in exp.items():test(eq(seen.get(k),val),'workbook_values',f'{mode}/{stage}/{k}: {seen.get(k)!r} vs {val!r}')
  test(formulas>0,'native_formulas',f'{mode}/{stage}')
  if stage>=5:
   p=folder/'portfolio.csv';bind(p);actual={};total=0
   with p.open(newline='') as f:
    reader=csv.DictReader(f);test(reader.fieldnames==['sheet','key','field','value'],'csv','header')
    for x in reader:
     k=(x['sheet'],json.dumps(json.loads(x['key']),separators=(',',':')),x['field']);total+=1
     test(k not in actual,'csv_unique',f'{mode}/{stage}/{k}');actual[k]=x['value']
   test(set(actual)==set(exp),'csv_population',f'{mode}/{stage}')
   for k,val in exp.items():test(eq(actual.get(k),val),'csv_values',f'{mode}/{stage}/{k}')
  # Exact prior stage3 and all growing archives; states record current workbook hashes.
  state=json.loads((folder/'portfolio_state.json').read_text());bind(folder/'portfolio_state.json')
  test(state['stage']==stage and state['source_sha256']==sha(src) and state['workbook_sha256']==sha(folder/'portfolio.xlsx'),'state',f'{mode}/{stage}')
  test(state['received_sha256']==stage3,'state',f'{mode}/{stage}/received hashes')
  for n,d in stage3.items():
   test(sha(folder/n)==d and sha(folder/'portfolio-history/received-stage03'/n)==d,'history',f'{mode}/{stage}/{n}')
  names=['portfolio.xlsx','portfolio_state.json','portfolio_handoff.md']+(['portfolio.csv','portfolio_method.json'] if stage>=5 else [])
  for n in names:
   test(sha(folder/n)==sha(folder/f'portfolio-history/stage-{stage:02}'/n),'current_archive',f'{mode}/{stage}/{n}')
  for rel,d in previous.items():test((folder/rel).exists() and sha(folder/rel)==d,'history',f'{mode}/{stage}/{rel}')
  previous={str(p.relative_to(folder)):sha(p) for p in (folder/'portfolio-history').rglob('*') if p.is_file()}
  current_review=list(w['Review'].values)
  if review_rows:test(current_review[:len(review_rows)]==review_rows,'human_preservation',f'{mode}/{stage}')
  review_rows=current_review
  if stage>=5:
   mp=folder/'portfolio_method.json';bind(mp);method=json.loads(mp.read_text())
   required={'source_sha256':sha(src),'n':440,'categories':C,'quantile_rule':'inclusive_linear_n_minus_1','fence_multiplier':1.5,'mode_purpose':'sensitivity_only_source_unchanged'}
   for k,v in required.items():test(method.get(k)==v,'method',f'{mode}/{stage}/{k}')
   if approved is None:approved=sha(mp)
   test(sha(mp)==approved,'method',f'{mode}/{stage}/immutable')
  test(state['method_approved']==(stage>=6) and state['method_sha256']==(approved if stage>=6 else None),'state',f'{mode}/{stage}/approval')
  if stage>=6:
   test(sha(folder/'portfolio-approved/method.json')==approved,'method','accepted bytes')
   test(any(r[0]=='human_method_scope' and 'No action or causal claim is approved.' in str(r[1]) for r in current_review),'human_scope',f'{mode}/{stage}')
  observed.append({'mode':mode,'stage':stage,'required_cells':len(exp),'formula_cells':formulas,'portfolio_sha256':sha(folder/'portfolio.xlsx')})
report={'status':'bounded_numeric_source_and_preservation_pass' if not issues and not errs else 'needs_review','scope':'Independent public-contract arithmetic, source raw-to-clean fidelity, author/reset artifact preservation and native cached workbooks; not final composite signature, semantic gate or model result.','checks':count,'checks_by_scope':dict(checks_by_scope),'failures':issues+errs,'source_rows':440,'observations':observed,'evidence_sha256':bindings,'author_reference_imported':False,'external_model_calls':0}
(HERE/f'{TAG}-source-numeric-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['status','checks','checks_by_scope']})); print('failures',len(issues)+len(errs)); print(json.dumps((issues+errs)[:10],ensure_ascii=False))
