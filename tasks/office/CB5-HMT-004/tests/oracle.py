"""Independent accepted-event fold and monthly dependency allocation; Decimal only."""
from decimal import Decimal as D
from copy import deepcopy

def evaluate(source,probe=None):
 c=deepcopy(source)
 if probe:
  headers=c['package_headers']if probe['table']=='packages'else c['change_headers'];j=headers.index(probe['column_name'])
  next(r for r in c[probe['table']]if r[0]==probe['row_id'])[j]=probe['value']
 close=c['close_month'];horizon=c['horizon_months'];byid={p[0]:p for p in c['packages']}
 accepted={k:[D(0),D(0)]for k in byid};audit={}
 for rid,pid,month,status,signed,qty,amount in c['postings']:
  disposition='draft'if status=='DRAFT'else'rejected'if status=='REJECTED'else'unsigned'if signed!=1 else'after-close'if month>close else'accepted'
  audit[rid]=disposition
  if disposition=='accepted':accepted[pid][0]+=D(str(qty));accepted[pid][1]+=D(str(amount))
 selected={};changeaudit={}
 for row in c['changes']:
  rid,pid,revision,status,month,qty,price=row
  if status=='APPROVED'and month<=close and(pid not in selected or revision>selected[pid][2]):selected[pid]=row
 for rid,pid,revision,status,month,qty,price in c['changes']:
  changeaudit[rid]='draft'if status=='DRAFT'else'after-close'if month>close else'accepted'if selected[pid][0]==rid else'superseded'
 packages={};monthly={};pending=list(byid)
 while pending:
  progressed=False
  for pid in list(pending):
   p=byid[pid];deps=p[8]
   if any(d not in packages for d in deps):continue
   approved=selected.get(pid);whole=D(str(approved[5]if approved else p[3]));rate=D(str(approved[6]if approved else p[4]));qty,actual=accepted[pid];remaining=max(D(0),whole-qty);excess=max(D(0),qty-whole)
   capacity=D(str(p[5]));duration=int((remaining/capacity).to_integral_value(rounding='ROUND_CEILING'))if remaining else 0
   start=max([close+1,p[6],*[packages[d]['dependency_completion']+1 for d in deps]])if remaining else 0;end=start+duration-1 if remaining else 0;completion=end if remaining else p[7]
   allocation=[];left=remaining
   for month in range(start,end+1)if remaining else[]:
    units=min(left,capacity);left-=units;allocation.append([month,units,units*rate])
   future_in=sum((a[2]for a in allocation if a[0]<=horizon),D(0));future_out=sum((a[2]for a in allocation if a[0]>horizon),D(0))
   packages[pid]={'closed_quantity':qty,'closed_cost':actual,'authorized_quantity':whole,'prospective_unit':rate,'remaining_quantity':remaining,'excess_quantity':excess,'start':start,'end':end,'duration':duration,'dependency_completion':completion,'future_cost_in_horizon':future_in,'future_cost_after_horizon':future_out,'total_committed_cost':actual+future_in+future_out};monthly[pid]=allocation;pending.remove(pid);progressed=True
  if not progressed:raise ValueError('invalid cyclic dependency fixture')
 launch=max(packages[p]['dependency_completion']for p in c['enabling_packages'])+1;receipt_start=launch+c['revenue_ramp_months'];categories=[5,6,7,12,13,14,15,16,17,24,25]
 annual={cat:[D(0)]*5 for cat in categories}
 for p in c['packages']:
  annual[p[2]][0]+=packages[p[0]]['closed_cost']
  for month,qty,cost in monthly[p[0]]:
   if month<=horizon:annual[p[2]][(month-1)//12]+=cost
 for cat,amount in c['closed_recurring']:annual[cat][0]+=D(str(amount))
 for month in range(13,horizon+1):
  if month>=launch:annual[14][(month-1)//12]+=D(str(c['support_monthly_gbp']))
  if month>=receipt_start:annual[24][(month-1)//12]+=D(str(c['revenue_monthly_gbp']))
 annex={}
 for oid in ['O1','O2','O3']:
  rows=annual if oid=='O2'else{r[0]:[D(str(v))for v in r[1:]]for r in c['baseline_other_options'][oid]}
  rows={k:list(v)for k,v in rows.items()}
  for total,parts in [(8,[5,6,7]),(18,[12,13,14,15,16,17]),(21,[8,18]),(26,[24,25])]:rows[total]=[sum((rows[r][y]for r in parts),D(0))for y in range(5)]
  rows[29]=[rows[21][y]-rows[26][y]for y in range(5)];annex[oid]=rows
 actual_cost=annual[21][0]if 21 in annual else annex['O2'][21][0]
 future_cost=sum(annex['O2'][21][1:],D(0));outside=sum((v['future_cost_after_horizon']for v in packages.values()),D(0));total=actual_cost+future_cost+outside
 summary={'Actual closed cost':actual_cost,'Future cost within horizon':future_cost,'Beyond-horizon work commitment':outside,'Total committed cost including horizon support':total,'Cost envelope variance':total-D(str(c['approved_cost_envelope_gbp'])),'Service launch month':launch,'Five-year earned revenue':sum(annex['O2'][26],D(0))}
 return {'posting_audit':audit,'change_audit':changeaudit,'packages':packages,'monthly':monthly,'annex':annex,'summary':summary,'source_case':c}
