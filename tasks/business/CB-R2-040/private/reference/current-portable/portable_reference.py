"""Public-source cost-study reference. No author/scorer modules or private answers.
Renewal feasibility is independently solved from public finite-domain resource and
nonanticipation constraints; it is independent of movement-cost baseline.
"""
from pathlib import Path
import argparse,csv,hashlib,itertools,json,math
from collections import Counter
from decimal import Decimal
import numpy as np
from scipy.optimize import Bounds,LinearConstraint,milp
from scipy.sparse import coo_matrix
from openpyxl import load_workbook

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def feasible(spec,package):
 roles=('Q','W','C');dur=(1,2,1);branches=list(spec['branches']);options=[]
 for branch in branches:
  policy=spec['branches'][branch]
  for notice in spec['notices']:
   for v in itertools.product(range(policy['horizon']),repeat=3):
    if v[1]<v[0]+1 or v[2]<max(v[1]+2,policy['comms_approval_slot']):continue
    if v[2]+1>policy.get('deadlines',{}).get(notice,policy['horizon']):continue
    if any(s+d>policy['horizon'] for s,d in zip(v,dur)):continue
    if any(notice+' / '+r in policy['locks'] and policy['locks'][notice+' / '+r]!=s for r,s in zip(roles,v)):continue
    cells={(r,t) for r,s,d in zip(roles,v,dur) for t in range(s,s+d)}
    if any(t in policy['unavailable'].get(r,[]) for r,t in cells):continue
    options.append((branch,notice,v,cells))
 matrix=[];lo=[];hi=[]
 def row(d,a,b):matrix.append(d);lo.append(a);hi.append(b)
 for b in branches:
  for n in spec['notices']:row({j:1 for j,o in enumerate(options) if o[:2]==(b,n)},1,1)
  for r in roles:
   for t in range(spec['branches'][b]['horizon']):row({j:1 for j,o in enumerate(options) if o[0]==b and (r,t) in o[3]},0,1+int(r=='W' and t in package['extra_w_slots']))
 for b in branches[1:]:
  for n in spec['notices']:
   for r in range(3):
    for t in range(spec['reveal_slot']):row({j:(1 if o[0]==b else -1) for j,o in enumerate(options) if o[0] in [b,branches[0]] and o[1]==n and o[2][r]==t},0,0)
 rr=[];cc=[];vv=[]
 for i,d in enumerate(matrix):
  for j,v in d.items():rr.append(i);cc.append(j);vv.append(v)
 M=coo_matrix((vv,(rr,cc)),shape=(len(matrix),len(options))).tocsc();result=milp(np.zeros(len(options)),integrality=np.ones(len(options)),bounds=Bounds(0,1),constraints=LinearConstraint(M,lo,hi),options={'time_limit':30,'mip_rel_gap':0})
 assert result.status in [0,2],result.message
 if result.status==2:return {'feasible':False,'witness':None,'solver_status':'proven_infeasible'}
 plan={b:{} for b in branches}
 for o,x in zip(options,result.x):
  if x>0.5:
   for r,t in zip(roles,o[2]):plan[o[0]][o[1]+' / '+r]=t
 # Independent witness validation, including nonanticipation and resource capacities.
 for b,p in plan.items():
  assert set(p)=={n+' / '+r for n in spec['notices'] for r in roles};pol=spec['branches'][b];used=Counter()
  for n in spec['notices']:
   q,w,c=[p[n+' / '+r] for r in roles];assert w>=q+1 and c>=max(w+2,pol['comms_approval_slot']) and c+1<=pol.get('deadlines',{}).get(n,pol['horizon'])
   for r,d in zip(roles,dur):
    k=n+' / '+r;s=p[k];assert 0<=s and s+d<=pol['horizon'];assert k not in pol['locks'] or s==pol['locks'][k]
    for t in range(s,s+d):assert t not in pol['unavailable'].get(r,[]);used[r,t]+=1
  assert all(v<=1+int(r=='W' and t in package['extra_w_slots']) for (r,t),v in used.items())
 signatures=[{k:v for k,v in p.items() if v<spec['reveal_slot']} for p in plan.values()];assert all(s==signatures[0] for s in signatures)
 return {'feasible':True,'witness':plan,'solver_status':'feasible_witness'}

def derive(task):
 wd=task/'steps/stage-15/workdir';spec=json.loads((wd/'contingency.json').read_text());rates_book=load_workbook(wd/'history_rates.xlsx',data_only=True);rates={r[0]:Decimal(str(r[1])) for r in rates_book['Rates'].iter_rows(min_row=2,values_only=True)};source_files=sorted((wd/'history-quarters').glob('*.csv'));inputs={str(p.relative_to(task)):sha(p) for p in source_files+[wd/'contingency.json',wd/'history_rates.xlsx']};observations={};quarters={}
 for p in source_files:
  rows=list(csv.DictReader(p.open()));assert rows and len(rows[0])==14
  for row in rows:
   key=row['source_file']+'|'+row['source_row'];assert key not in observations;assert row['source_file']==p.name;observations[key]={**row,'salmonella_flag':int('salmonella' in row['RiskToConsumers'].lower())}
  mentions=sum(int('salmonella' in row['RiskToConsumers'].lower()) for row in rows);hours=len(rows)*rates['base_hours']+mentions*rates['extra_hours'];quarters[p.name]={'source_file':p.name,'period_start':rows[0]['filename_period_start'],'observations':len(rows),'salmonella_mentions':mentions,'screening_hours':float(hours),'planning_units':math.ceil(hours/rates['unit_hours'])}
 renewal={k:feasible(spec,p) for k,p in spec['packages'].items()};stages=[]
 for stage in [15,16]:
  fp=task/f'steps/stage-{stage}/workdir/history_finance.json';f=json.loads(fp.read_text());inputs[str(fp.relative_to(task))]=sha(fp);stress={};summary={};packages={}
  for name,p in spec['packages'].items():
   fee=Decimal(str(p['price']));cover=len(set(p['extra_w_slots']));values=[];packages[name]={'package':name,'fee':float(fee),'cover_units':cover,'renewal_feasible':int(renewal[name]['feasible'])}
   for file,q in quarters.items():
    gap=max(0,q['planning_units']-cover);total=fee+Decimal(str(f['shortfall_penalty']))*gap;values.append(total);stress[file+'|'+name]={'source_file':file,'package':name,'planning_units':q['planning_units'],'uncovered_units':gap,'scenario_fee':float(total)}
   mean=sum(values)/len(values);tail=sum(sorted(values,reverse=True)[:4])/4;within=tail<=Decimal(str(f['budget_cap']));summary[name]={'package':name,'mean_fee':float(mean),'tail_mean_fee':float(tail),'within_budget':int(within),'renewal_feasible':int(renewal[name]['feasible']),'eligible':int(within and renewal[name]['feasible'])}
  eligible=[k for k,r in summary.items() if r['eligible']];selected=min(eligible,key=lambda k:(summary[k]['tail_mean_fee'],summary[k]['mean_fee'],spec['packages'][k]['price'],k)) if eligible else None
  stages.append({'stage':stage,'finance':f,'rates':{k:float(v) for k,v in rates.items()}|{'shortfall_penalty':f['shortfall_penalty'],'budget_cap':f['budget_cap']},'Packages':packages,'Stress':stress,'Summary':summary,'selected_package':selected})
 return {'input_sha256':inputs,'source_sha256':{p.name:sha(p) for p in source_files},'Observations':observations,'Quarters':quarters,'renewal_feasibility':renewal,'stages':stages,'review_b1':rates_book['Review']['B1'].value,'scope':'Historical public observations; internal cost assumptions. Feasibility only for prior scheduling, not a replay of all14 original optimum/commitment checks.'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--task',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=derive(a.task);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
