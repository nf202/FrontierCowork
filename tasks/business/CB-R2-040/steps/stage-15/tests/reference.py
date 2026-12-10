"""Verifier-only exact joint-placement search; no author optimizer imports."""
from collections import Counter, defaultdict
from itertools import product

ROLES = ('Q', 'W', 'C')
DURATION = {'Q': 1, 'W': 2, 'C': 1}

def cost(plan, baseline):
    return sum(plan[k] != baseline[k] for k in plan), sum(abs(plan[k] - baseline[k]) for k in plan)

def legal(policy, ids, package, plan):
    if not isinstance(plan, dict) or set(plan) != {k + ' / ' + r for k in ids for r in ROLES}:
        return False
    used = Counter()
    for k in ids:
        q, w, c = (plan[k + ' / ' + r] for r in ROLES)
        if any(type(v) is not int for v in [q, w, c]):
            return False
        if w < q + 1 or c < max(w + 2, policy['comms_approval_slot']):
            return False
        if c + 1 > policy.get('deadlines', {}).get(k, policy['horizon']):
            return False
        for r in ROLES:
            key = k + ' / ' + r; v = plan[key]
            if not 0 <= v < v + DURATION[r] <= policy['horizon']:
                return False
            if key in policy['locks'] and v != policy['locks'][key]:
                return False
            for t in range(v, v + DURATION[r]):
                if t in policy['unavailable'].get(r, []):
                    return False
                used[r, t] += 1
    return all(n <= 1 + (r == 'W' and t in package['extra_w_slots']) for (r, t), n in used.items())

def common(plans, cutoff):
    signatures = [{k: v for k, v in p.items() if v < cutoff} for p in plans.values()]
    return bool(signatures) and all(p == signatures[0] for p in signatures)

def joint_cost(plans, baseline):
    scores = [cost(p, baseline) for p in plans.values()]
    return max(c[0] for c in scores), sum(c[1] for c in scores)

def placements(policy, notice, package, cutoff):
    choices = defaultdict(list); h = policy['horizon']
    for values in product(range(h), range(h - 1), range(h)):
        p = dict(zip([notice + ' / ' + r for r in ROLES], values))
        if legal(policy, [notice], package, p):
            key = tuple(v if v < cutoff else None for v in values)
            slots = tuple((r, t) for r, v in zip(ROLES, values) for t in range(v, v + DURATION[r]))
            choices[key].append((p, slots))
    return choices

def optimum(spec, package_name, baseline, branch=None):
    package = spec['packages'][package_name]; ids = spec['notices']
    names = [branch] if branch is not None else list(spec['branches'])
    options = {}; early_domains = {}
    raw = {k:[placements(spec['branches'][b], k, package, spec['reveal_slot']) for b in names] for k in ids}
    # Capacity propagation removes only placements conflicting with slots that
    # other notices occupy in every remaining placement. It is a necessary
    # finite-domain reduction, not a heuristic or an optimum assumption.
    changed=True
    while changed:
        changed=False
        for b in range(len(names)):
            mandatory={}
            for k in ids:
                cells=[set(slots) for rows in raw[k][b].values() for _,slots in rows]
                if not cells:return None
                mandatory[k]=set.intersection(*cells)
            for k in ids:
                other=Counter(cell for key,cells in mandatory.items() if key!=k for cell in cells)
                revised={}
                for key,rows in raw[k][b].items():
                    keep=[(plan,slots) for plan,slots in rows if all(other[r,t]<1+(r=='W' and t in package['extra_w_slots']) for r,t in slots)]
                    if keep:revised[key]=keep
                if sum(map(len,revised.values()))!=sum(map(len,raw[k][b].values())):changed=True
                raw[k][b]=revised
    for k in ids:
        domains = raw[k]
        if branch is not None:
            choices = [(v,) for rows in domains[0].values() for v in rows]
        else:
            shared_keys = set.intersection(*(set(d) for d in domains))
            early_domains[k] = shared_keys
            choices = (items for key in shared_keys for items in product(*(d[key] for d in domains)))
        candidates = []
        for items in choices:
            costs = tuple(cost(p, baseline) for p, occupied in items)
            candidates.append((tuple(c[0] for c in costs), sum(c[1] for c in costs), tuple(v[1] for v in items)))
        options[k] = sorted(set(candidates), key=lambda x: (max(x[0]), x[1]))
    if any(not v for v in options.values()):
        return None
    if branch is None:
        # A shared early prefix must itself fit resource capacity, including
        # already-started work crossing the reveal slot. Exhausting this
        # relaxed finite domain proves impossibility without enumerating every
        # irrelevant late completion; it never proves complete feasibility.
        early_order = sorted(ids, key=lambda k: len(early_domains[k])); occupied = Counter()
        def early_possible(i):
            if i == len(early_order): return True
            for values in early_domains[early_order[i]]:
                cells = [(r,t) for r,v in zip(ROLES,values) if v is not None for t in range(v,v+DURATION[r])]
                if any(occupied[r,t] >= 1+(r=='W' and t in package['extra_w_slots']) for r,t in cells):continue
                occupied.update(cells)
                found=early_possible(i+1)
                occupied.subtract(cells)
                if found:return True
            return False
        if not early_possible(0): return None
    order = sorted(ids, key=lambda k: len(options[k])); used = [Counter() for _ in names]
    best = None
    def walk(i, counts, shifts):
        nonlocal best
        if best is not None and (max(counts), shifts) >= best:
            return
        if i == len(order):
            best = (max(counts), shifts)
            return
        for delta, movement, occupied in options[order[i]]:
            totals = tuple(a + b for a, b in zip(counts, delta))
            if best is not None and (max(totals), shifts + movement) >= best:
                continue
            if any(used[b][r, t] >= 1 + (r == 'W' and t in package['extra_w_slots'])
                   for b, cells in enumerate(occupied) for r, t in cells):
                continue
            for b, cells in enumerate(occupied): used[b].update(cells)
            walk(i + 1, totals, shifts + movement)
            for b, cells in enumerate(occupied): used[b].subtract(cells)
    walk(0, (0,) * len(names), 0)
    return best
