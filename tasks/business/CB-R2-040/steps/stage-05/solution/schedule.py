"""Author-only exact scheduling search for twelve native evidence-review tasks."""
from collections import Counter

ROLES=('Q','W','C');DURATION={'Q':1,'W':2,'C':1}
def validate(policy,ids,plan):
    expected={k+' / '+r for k in ids for r in ROLES}
    if set(plan)!=expected:return False
    occupied={r:Counter() for r in ROLES};h=policy['horizon']
    for k in ids:
        for r in ROLES:
            name=k+' / '+r;s=plan[name];d=DURATION[r]
            if type(s) is not int or not 0<=s<s+d<=h:return False
            if set(range(s,s+d))&set(policy.get('unavailable',{}).get(r,[])):return False
            if name in policy.get('locks',{}) and s!=policy['locks'][name]:return False
            occupied[r].update(range(s,s+d))
        if plan[k+' / W']<plan[k+' / Q']+1:return False
        if plan[k+' / C']<max(plan[k+' / W']+2,policy['comms_approval_slot']):return False
        if plan[k+' / C']+1>policy.get('deadlines',{}).get(k,h):return False
    return all(max(c.values(),default=0)<=policy.get('role_capacity',{}).get(r,1) for r,c in occupied.items())

def objective(plan,baseline):
    return sum(plan[k]!=baseline[k] for k in plan),sum(abs(plan[k]-baseline[k]) for k in plan)

def solve(policy,ids,baseline=None,optimize=False):
    """Accept all optimal schedules; the returned witness is not a canonical order."""
    h=policy['horizon'];order=sorted(ids,key=lambda k:(policy.get('deadlines',{}).get(k,h),not any(k+' / '+r in policy.get('locks',{}) for r in ROLES),k))
    seq=[(k,r) for k in order for r in ROLES];assigned={};busy={r:[0]*h for r in ROLES}
    blocked={r:set(policy.get('unavailable',{}).get(r,[])) for r in ROLES};cap={r:policy.get('role_capacity',{}).get(r,1) for r in ROLES}
    best=None;bestcost=(len(seq)+1,10**9);nodes=0
    # This exact necessary bound makes the impossible approval branch explicit.
    if any(policy['comms_approval_slot']+1>policy.get('deadlines',{}).get(k,h) for k in ids):return {'feasible':False,'plan':None,'objective':None,'search_nodes':0}
    def search(i,cost):
        nonlocal best,bestcost,nodes
        nodes+=1
        if optimize and cost>=bestcost:return
        if not optimize and best is not None:return
        if i==len(seq):best=dict(assigned);bestcost=cost;return
        k,r=seq[i];d=DURATION[r];deadline=policy.get('deadlines',{}).get(k,h)
        earliest=0 if r=='Q' else assigned[k+' / Q']+1 if r=='W' else max(assigned[k+' / W']+2,policy['comms_approval_slot'])
        # All downstream roles must fit before the same notice deadline.
        latest=min(h-d,deadline-(4 if r=='Q' else 3 if r=='W' else 1))
        name=k+' / '+r;candidates=[policy['locks'][name]] if name in policy.get('locks',{}) else list(range(earliest,latest+1))
        if baseline:candidates.sort(key=lambda s:(s!=baseline[name],abs(s-baseline[name]),s))
        for start in candidates:
            if not earliest<=start<=latest:continue
            slots=range(start,start+d)
            if any(s in blocked[r] or busy[r][s]>=cap[r] for s in slots):continue
            delta=(int(start!=baseline[name]),abs(start-baseline[name])) if baseline else (0,0)
            nextcost=(cost[0]+delta[0],cost[1]+delta[1])
            if optimize and nextcost>=bestcost:continue
            assigned[name]=start
            for s in slots:busy[r][s]+=1
            search(i+1,nextcost)
            for s in slots:busy[r][s]-=1
            del assigned[name]
    search(0,(0,0))
    assert best is None or validate(policy,ids,best)
    return {'feasible':best is not None,'plan':best,'objective':list(bestcost) if best is not None and baseline else None,'search_nodes':nodes}

if __name__=='__main__':
    from pathlib import Path
    import hashlib,json,time
    p=Path(__file__).resolve().parent;d=json.loads((p/'scenarios.json').read_text());base=solve(d['scenarios']['current'],d['notices'])['plan'];out={}
    for name,policy in d['scenarios'].items():
        start=time.monotonic();v=solve(policy,d['notices'],base,optimize=True);v['elapsed_seconds']=time.monotonic()-start;out[name]=v;print(name,v['feasible'],v['objective'],v['search_nodes'],round(v['elapsed_seconds'],3),flush=True)
    (p/'author-feasibility.json').write_text(json.dumps({'source_input_sha256':d['source_input_sha256'],'scenarios_sha256':hashlib.sha256((p/'scenarios.json').read_bytes()).hexdigest(),'baseline':base,'cases':out,'native_execution':False,'independent_review':'not_done','long_horizon_accepted':False},indent=2)+'\n')
