"""Author finite-domain solver: enumerate shared prefixes, then branch frontiers."""
from collections import Counter, defaultdict
from itertools import product

ROLES = ('Q', 'W', 'C')
DURATION = {'Q': 1, 'W': 2, 'C': 1}


def prefix(plan, cutoff):
    return {k: v for k, v in plan.items() if v < cutoff}


def cost(plan, baseline):
    return (sum(v != baseline[k] for k, v in plan.items()),
            sum(abs(v - baseline[k]) for k, v in plan.items()))


def legal(policy, ids, package, plan):
    if set(plan) != {k + ' / ' + r for k in ids for r in ROLES}:
        return False
    busy = Counter()
    for k in ids:
        q, w, c = [plan[k + ' / ' + r] for r in ROLES]
        if any(type(n) is not int for n in [q, w, c]):
            return False
        if w < q + 1 or c < max(w + 2, policy['comms_approval_slot']):
            return False
        if c + 1 > policy.get('deadlines', {}).get(k, policy['horizon']):
            return False
        for r in ROLES:
            key = k + ' / ' + r
            start = plan[key]
            end = start + DURATION[r]
            if not 0 <= start < end <= policy['horizon']:
                return False
            if key in policy['locks'] and start != policy['locks'][key]:
                return False
            for slot in range(start, end):
                if slot in policy['unavailable'].get(r, []):
                    return False
                busy[r, slot] += 1
    return all(n <= (1 + int(r == 'W' and t in package['extra_w_slots']))
               for (r, t), n in busy.items())


def one_notice(policy, notice, cutoff):
    groups = defaultdict(list)
    h = policy['horizon']
    for q in range(h):
        for w in range(q + 1, h - 1):
            for c in range(max(w + 2, policy['comms_approval_slot']), h):
                plan = dict(zip((notice + ' / ' + r for r in ROLES), [q, w, c]))
                if legal(policy, [notice], {'extra_w_slots': []}, plan):
                    key = tuple(v if v < cutoff else None for v in [q, w, c])
                    groups[key].append(plan)
    return groups


def branch_frontier(policy, ids, package, baseline, choices):
    """All achievable movement counts, each with the smallest absolute shift."""
    order = sorted(ids, key=lambda k: len(choices[k]))
    busy = Counter()
    chosen = {}
    best = {}

    def walk(i, moves, shifts):
        if i == len(order):
            if moves not in best or shifts < best[moves]['shift']:
                best[moves] = {'shift': shifts, 'plan': dict(chosen)}
            return
        notice = order[i]
        for plan in choices[notice]:
            occupied = [(r, t) for r in ROLES
                        for t in range(plan[notice + ' / ' + r],
                                       plan[notice + ' / ' + r] + DURATION[r])]
            if any(busy[r, t] >= 1 + int(r == 'W' and t in package['extra_w_slots'])
                   for r, t in occupied):
                continue
            delta = cost(plan, baseline)
            busy.update(occupied)
            chosen.update(plan)
            walk(i + 1, moves + delta[0], shifts + delta[1])
            busy.subtract(occupied)
            for key in plan:
                chosen.pop(key)
    walk(0, 0, 0)
    return best


def solve(spec, package_name, baseline, shared=True):
    ids = spec['notices']
    policies = spec['branches']
    package = spec['packages'][package_name]
    cutoff = spec['reveal_slot']
    groups = {b: {k: one_notice(p, k, cutoff) for k in ids}
              for b, p in policies.items()}
    if not shared:
        out = {}
        for b, p in policies.items():
            choices = {k: [v for plans in groups[b][k].values() for v in plans] for k in ids}
            frontier = branch_frontier(p, ids, package, baseline, choices)
            if not frontier:
                out[b] = {'feasible': False, 'plan': None, 'objective': None}
            else:
                moves = min(frontier)
                out[b] = {'feasible': True, 'plan': frontier[moves]['plan'],
                          'objective': [moves, frontier[moves]['shift']]}
        return out
    keys = {k: sorted(set.intersection(*(set(groups[b][k]) for b in policies)), key=str)
            for k in ids}
    # Prefix occupancy is common in all branches, including tasks crossing cutoff.
    order = sorted(ids, key=lambda k: len(keys[k]))
    chosen = {}
    busy = Counter()
    best = None
    answer = None
    prefix_count = 0

    def walk(i):
        nonlocal best, answer, prefix_count
        if i == len(order):
            prefix_count += 1
            frontiers = {}
            for b, p in policies.items():
                choices = {k: groups[b][k][chosen[k]] for k in ids}
                frontier = branch_frontier(p, ids, package, baseline, choices)
                if not frontier:
                    return
                frontiers[b] = frontier
            worst = max(min(f) for f in frontiers.values())
            selected = {b: min((v for count, v in f.items() if count <= worst),
                               key=lambda v: v['shift']) for b, f in frontiers.items()}
            score = (worst, sum(v['shift'] for v in selected.values()))
            if best is None or score < best:
                best = score
                answer = {b: v['plan'] for b, v in selected.items()}
            return
        k = order[i]
        for key in keys[k]:
            occupied = [(r, t) for r, v in zip(ROLES, key) if v is not None
                        for t in range(v, v + DURATION[r])]
            if any(busy[r, t] >= 1 + int(r == 'W' and t in package['extra_w_slots'])
                   for r, t in occupied):
                continue
            chosen[k] = key
            busy.update(occupied)
            walk(i + 1)
            busy.subtract(occupied)
            chosen.pop(k)
    walk(0)
    return {'feasible': best is not None, 'objective': list(best) if best else None,
            'plans': answer, 'prefixes_checked': prefix_count}
