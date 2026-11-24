"""Verifier search over complete per-notice placements, independent of author DFS.

The finite legal domain is exhausted with monotone lower bounds. Equal-objective
plans are accepted by predicates; the witness returned here is never required.
"""
from itertools import product
from collections import Counter
ROLES=('Q','W','C');DURATION={'Q':1,'W':2,'C':1}

def cost(plan,baseline):
 return (sum(plan[k]!=baseline[k] for k in plan),sum(abs(plan[k]-baseline[k]) for k in plan))

def legal(policy,ids,plan):
 if not isinstance(plan,dict) or set(plan)!={k+' / '+r for k in ids for r in ROLES}:return False
 usage=Counter()
 for k in ids:
  q,w,c=(plan[k+' / '+r] for r in ROLES)
  if any(type(v) is not int for v in [q,w,c]):return False
  if w<q+1 or c<max(w+2,policy['comms_approval_slot']):return False
  if c+1>policy.get('deadlines',{}).get(k,policy['horizon']):return False
  for r in ROLES:
   name=k+' / '+r;start=plan[name];end=start+DURATION[r]
   if not 0<=start<end<=policy['horizon']:return False
   if name in policy.get('locks',{}) and start!=policy['locks'][name]:return False
   for t in range(start,end):
    if t in policy.get('unavailable',{}).get(r,[]):return False
    usage[r,t]+=1
 return all(n<=policy.get('role_capacity',{}).get(r,1) for (r,_),n in usage.items())

def optimum(policy,ids,baseline):
 options={};h=policy['horizon'];caps=policy.get('role_capacity',{})
 for k in ids:
  choices=[]
  for q,w,c in product(range(h),range(h-1),range(h)):
   plan=dict(zip([k+' / '+r for r in ROLES],[q,w,c]))
   if legal(policy,[k],plan):
    occupied=tuple((r,t) for r in ROLES for t in range(plan[k+' / '+r],plan[k+' / '+r]+DURATION[r]))
    choices.append((cost(plan,baseline),plan,occupied))
  options[k]=sorted(choices,key=lambda x:x[0])
 if any(not x for x in options.values()):return None
 order=sorted(ids,key=lambda k:len(options[k]));used=Counter();best=None
 def walk(i,score):
  nonlocal best
  if best is not None and score>=best:return
  if i==len(order):best=score;return
  for delta,plan,occupied in options[order[i]]:
   total=(score[0]+delta[0],score[1]+delta[1])
   if best is not None and total>=best:continue
   if any(used[r,t]>=caps.get(r,1) for r,t in occupied):continue
   used.update(occupied);walk(i+1,total);used.subtract(occupied)
 walk(0,(0,0));return best
