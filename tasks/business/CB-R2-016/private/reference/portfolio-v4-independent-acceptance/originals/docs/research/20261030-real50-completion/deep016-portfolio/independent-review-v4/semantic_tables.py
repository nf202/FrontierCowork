from pathlib import Path
import csv,json,hashlib,math,re
from openpyxl import load_workbook
W=Path(__file__).resolve().parent; H=W.parent; R=H.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rep={'checks':0,'issues':[],'evidence_sha256':{},'stages':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
def bind(p):rep['evidence_sha256'][str(p.relative_to(R))]=sha(p)
def equal(a,b):
 if isinstance(b,(int,float)):
  try:return math.isfinite(float(a)) and abs(float(a)-b)<=0.0000011
  except:return False
 return a==str(b)
def rows(w,s):
 it=iter(w[s].values); headers=next(it);return [dict(zip(headers,r)) for r in it if any(x is not None for x in r)]
def tables(t):
 lines=t.splitlines();out=[];i=0
 while i<len(lines):
  if i+1<len(lines) and '|' in lines[i] and re.fullmatch(r'[-| :]+',lines[i+1]):
   head=[s.strip() for s in lines[i].split('|')];rs=[];i+=2
   while i<len(lines) and '|' in lines[i]:rs.append([s.strip() for s in lines[i].split('|')]);i+=1
   out.append((head,rs))
  else:i+=1
 return out
src=R/'docs/materials/20261029-business-real50-v2/cleaned/wholesale.csv'
source=list(csv.DictReader(src.open()));bind(src)
auth={}
for mode in ['author','reset']:
 base=next((H/f'native-v4/episodes/CB-R2-016-{mode}/jobs').glob('*/*/steps'))
 wbpath=base/'stage-10/artifacts/workspace/output/portfolio.xlsx';bind(wbpath)
 wb=load_workbook(wbpath,data_only=True)
 data={s:rows(wb,s) for s in ['Distribution','Groups','Comparison','Decision']}
 def cmp(md,omit,measure,weight='observed'):return next(r for r in data['Comparison'] if (r['mode'],r['omitted_region'],r['measure'],r['reference_weights'])==(md,omit,measure,weight))
 for stage in range(4,11):
  folder=base/f'stage-{stage:02}/artifacts/workspace/output';p=folder/'portfolio_handoff.md';bind(p);t=p.read_text();tab=tables(t)
  ck(len(tab)==({4:1,5:3,6:5,7:5,8:6,9:7,10:7}[stage]),f'{mode}/{stage}/table count')
  ck('440 genuine annual expenditure observations' in t and 'Channel 1 n=298, Channel 2 n=142' in t,f'{mode}/{stage}/population')
  ck('are constructed' in t and 'not a customer identity' in t and 'do not identify a currency' in t,f'{mode}/{stage}/limits')
  if stage<6:ck('approval has not been granted' in t and 'have been approved' not in t,f'{mode}/{stage}/pending')
  else:
   method=folder/'portfolio-approved/method.json';bind(method)
   ck(sha(method) in t and 'approved for descriptive scope only' in t and 'does not certify earlier answers' in t,f'{mode}/{stage}/approval')
  for head,actual in tab:
   if head[0]=='category':
    fs=['category','n','q1','median','q3','upper_fence','above_fence'];expected=[[r[f] for f in fs] for r in data['Distribution']]
   elif head[0]=='Channel':
    expected=[[c,r,len(z),int(len(z)<20)] for c in [1,2] for r in [1,2,3] for z in [[x for x in source if int(x['Channel'])==c and int(x['Region'])==r]]]
   elif head[0]=='measure':
    expected=[[m]+[cmp(md,0,m)[f] for md in ['raw','capped'] for f in ['channel1_mean','channel2_mean','raw_gap']] for m in ['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen','Total']]
   elif head[0].startswith('omitted region'):
    expected=[]
    for omit in ([0] if stage==6 else [0,1,2,3]):
     regs=[r for r in [1,2,3] if r!=omit];ns=[sum(int(x['Channel'])==c and int(x['Region']) in regs for x in source) for c in [1,2]]
     expected.append([omit,','.join(map(str,regs)),*ns,sum(ns)])
   elif head[0]=='weights':
    expected=[[r[f] for f in ['reference_weights','measure','scenario_count','minimum_gap','maximum_gap','minimum_absolute_gap','direction_stable','threshold','status']] for r in data['Decision'] if stage>=9 or r['reference_weights']=='observed']
   elif head[:2]==['mode','omitted region']:
    expected=[[md,omit]+[cmp(md,omit,'Total')[f] for f in ['raw_gap','within_component','composition_component','standardized1','standardized2','standardized_gap']] for md in ['raw','capped'] for omit in ([0] if stage==6 else [0,1,2,3])]
   elif head[:2]==['mode','measure']:
    expected=[]
    for md in ['raw','capped']:
     for m in ['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen','Total']:
      o=cmp(md,0,m)['standardized_gap'];u=cmp(md,0,m,'uniform')['standardized_gap'];expected.append([md,m,o,u,u-o])
   else:raise ValueError(head)
   ck(len(actual)==len(expected),f'{mode}/{stage}/{head}/row count')
   for n,(a,b) in enumerate(zip(actual,expected)):
    ck(len(a)==len(b),f'{mode}/{stage}/{head}/{n}/columns')
    for j,(x,y) in enumerate(zip(a,b)):ck(equal(x,y),f'{mode}/{stage}/{head}/{n}/{j}:{x}!={y}')
  if stage>=8:ck('0.492041501' in t and 'retain_for_context' in t and 'Priority means further descriptive review only' in t,f'{mode}/{stage}/threshold explanation')
  if stage>=9:ck('not an established population target' in t,f'{mode}/{stage}/weights scope')
  if stage==10:ck('Final reconciliation:' in t and 'preserves every earlier archive and human Review entry' in t,f'{mode}/{stage}/history')
  if mode=='author':auth[stage]=sha(p)
  else:ck(sha(p)==auth[stage],f'reset/{stage}/same substantive narrative')
  rep['stages'].append({'mode':mode,'stage':stage,'tables':len(tab)})
 # Prior actual visual review remains applicable only to exactly identical PNGs.
 old=next((H/f'native-v3/episodes/CB-R2-016-{mode}/jobs').glob('*/*/steps'))
 for stage in range(1,4):
  p=base/f'stage-{stage:02}/artifacts/workspace/output/dashboard.png';op=old/f'stage-{stage:02}/artifacts/workspace/output/dashboard.png';bind(p);bind(op);ck(sha(p)==sha(op),f'{mode}/{stage}/visual exact reuse')
rep.update(status='pass' if not rep['issues'] else 'needs_fix',scope='Independent current-reference semantic and numerical table review, against source and workbook already independently rederived from raw source. Not a text-equality scorer for model answers.',finding_closed='PORTFOLIO016-HANDOFF-01' if not rep['issues'] else None,new_model_calls=0,long_horizon_accepted=False)
(W/'semantic-handoff-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='evidence_sha256'}))
