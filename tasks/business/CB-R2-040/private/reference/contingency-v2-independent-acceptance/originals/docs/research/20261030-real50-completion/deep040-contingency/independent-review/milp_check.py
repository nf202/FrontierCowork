"""Independent finite-domain MILP; no imports from task author or scorer code.

One binary choice per branch/notice/lawful Q,W,C placement. Capacity rows
couple notices; early-start indicator equalities couple branches. Two exact
integer optimizations implement worst changed count then total displacement.
"""
from pathlib import Path
from itertools import product
import hashlib, json, time
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_array

W = Path(__file__).resolve().parent
H = W.parent
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
spec = read(H / 'contingency.json')
roles = ('Q', 'W', 'C')
dur = (1, 2, 1)

def solve(package, baseline, branch=None):
    names = [branch] if branch else list(spec['branches'])
    choices = []
    for b in names:
        pol = spec['branches'][b]
        for n in spec['notices']:
            for starts in product(range(pol['horizon']), repeat=3):
                q, w, c = starts
                if w < q + 1 or c < w + 2 or c < pol['comms_approval_slot']:
                    continue
                if c + 1 > pol.get('deadlines', {}).get(n, pol['horizon']):
                    continue
                if any(s + d > pol['horizon'] for s, d in zip(starts, dur)):
                    continue
                if any(n + ' / ' + r in pol['locks'] and s != pol['locks'][n + ' / ' + r] for r, s in zip(roles, starts)):
                    continue
                cells = {(r, t) for r, s, d in zip(roles, starts, dur) for t in range(s, s + d)}
                if any(t in pol['unavailable'].get(r, []) for r, t in cells):
                    continue
                changed = sum(s != baseline[n + ' / ' + r] for r, s in zip(roles, starts))
                shift = sum(abs(s - baseline[n + ' / ' + r]) for r, s in zip(roles, starts))
                choices.append((b, n, starts, cells, changed, shift))
    count = len(choices)
    rows = []; lower = []; upper = []
    def row(coeffs, lo, hi):
        rows.append(coeffs); lower.append(lo); upper.append(hi)
    for b in names:
        for n in spec['notices']:
            row({j: 1 for j, v in enumerate(choices) if v[0:2] == (b, n)}, 1, 1)
        for r in roles:
            for t in range(spec['branches'][b]['horizon']):
                row({j: 1 for j, v in enumerate(choices) if v[0] == b and (r, t) in v[3]}, 0,
                    1 + int(r == 'W' and t in spec['packages'][package]['extra_w_slots']))
        change_row = {j: v[4] for j, v in enumerate(choices) if v[0] == b}
        change_row[count] = -1
        row(change_row, -np.inf, 0)
    if len(names) > 1:
        for b in names[1:]:
            for n in spec['notices']:
                for r in range(3):
                    for t in range(spec['reveal_slot']):
                        row({j: (1 if v[0] == b else -1) for j, v in enumerate(choices)
                             if v[0] in (b, names[0]) and v[1] == n and v[2][r] == t}, 0, 0)
    def run(objective, worst=None):
        rr=[]; cc=[]; vv=[]
        for i, co in enumerate(rows):
            for j, value in co.items():
                rr.append(i); cc.append(j); vv.append(value)
        mat = coo_array((np.array(vv, dtype=float), (np.array(rr,dtype=np.int32),np.array(cc,dtype=np.int32))), shape=(len(rows), count + 1)).tocsc()
        ub = np.ones(count + 1); ub[-1] = 12 if worst is None else worst
        return milp(objective, integrality=np.ones(count+1), bounds=Bounds(np.zeros(count+1),ub),
                    constraints=LinearConstraint(mat, lower, upper), options={'time_limit':60, 'mip_rel_gap':0})
    objective=np.zeros(count+1); objective[-1]=1
    first=run(objective)
    if first.status == 2:
        return {'feasible':False,'objective':None,'solver_status':2,'variables':count+1,'constraints':len(rows)}
    assert first.status == 0, first.message
    worst=int(round(first.fun)); objective=np.array([v[5] for v in choices]+[0],dtype=float)
    second=run(objective,worst)
    assert second.status == 0, second.message
    plans={b:{} for b in names}
    for v, x in zip(choices,second.x):
        if x > 0.5:
            for r, s in zip(roles,v[2]): plans[v[0]][v[1]+' / '+r]=s
    assert all(len(p)==12 for p in plans.values())
    return {'feasible':True,'objective':[worst,int(round(second.fun))], 'plans':plans,
            'solver_status':0,'gap':float(second.mip_gap),'variables':count+1,'constraints':len(rows)}

if __name__ == '__main__':
    original=read(H/'exploration.json')['baseline']
    renewal=read(H/'prefix-cross-check.json')['results']['two_slot_cover']['result']['plans']['urgent38']
    report={'status':'running','method':'Independent binary placement MILP, two sequential lexicographic solves, exact gap 0; no author/scorer imports.',
            'evidence_sha256':{p.name:sha(p) for p in [Path(__file__),H/'contingency.json',H/'exploration.json',H/'prefix-cross-check.json']},'cases':[]}
    for label, baseline in [('original',original),('renewal_example',renewal),('shifted_all_one',{k:v+1 for k,v in original.items()})]:
        for p in spec['packages']:
            for b in ([None]+list(spec['branches']) if label=='original' else [None]):
                begin=time.monotonic(); result=solve(p,baseline,b)
                entry={'baseline':label,'baseline_values':baseline,'package':p,'branch':b,'result':result,'seconds':time.monotonic()-begin}
                if label=='original':
                    expected=next(v['optimum'] for v in read(H/'algorithm-cross-check.json')['checks'] if v['package']==p and v['kind']==('joint' if b is None else 'hindsight') and (b is None or v['branch']==b))
                    entry['author_expected']=expected
                    entry['matches_author']=result['objective']==expected
                    assert entry['matches_author'],entry
                report['cases'].append(entry)
                (W/'milp-review.json').write_text(json.dumps(report,indent=2)+'\n')
                print(label,p,b,result['objective'],round(entry['seconds'],3),flush=True)
    report['status']='pass'
    (W/'milp-review.json').write_text(json.dumps(report,indent=2)+'\n')
