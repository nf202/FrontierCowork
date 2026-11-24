"""Deterministic item-level ledger scoring (Dense50 scoring protocol ledger-item-v1; no LLM).

Answer: answer_ledger.json — per round, every expected row (identity key + scored fields, with accepted
alternatives), field types, identity fields and the critical (reference-checked conclusion) fields.
Item = one answer row. Per round each answer row earns
  1    matched and every scored field right
  0.5  critical fields right, some general field wrong (including a differently worded descriptive key)
  0    missing, duplicated, or a critical field wrong
Submitted rows that match no answer row count as extra items earning 0. A round without a saved
handoff (or with a brief under 200 characters) earns 0.
Round score = credit / (answer rows + extra rows); item score = mean over rounds x 100.
Severe errors (final round) = missing + extra + critical-error items. Pass = item score >= 85 and severe <= 2.
"""
import json
from ledger_types import keycanon, same, unknown, norm

PASS_SCORE = 85.0
PASS_SEVERE = 2
PARTIAL = 0.5
TEXTKEY = {'text', 'name', 'text_set', 'name_set', 'url'}


def _key(led, al, table, fields):
    S = led['schema'][table]
    return json.dumps([table, {k: keycanon(S[k], fields.get(k), al) for k in led['keys'][table]}],
                      ensure_ascii=False, sort_keys=True, default=str)


def _ok(led, al, table, field, cell, value):
    sp = led['schema'][table][field]
    return any(same(sp, value, x, al) for x in [cell['value'], *cell.get('accepted', [])])


def _submitted(led, al, snap):
    rows = {}
    for r in (snap or {}).get('records', {}).values():
        if r.get('table') in led['keys']:
            rows.setdefault(_key(led, al, r['table'], r.get('fields', {})), []).append(r.get('fields', {}))
    return rows


def _pair_renamed(led, al, gold, sub, unmatched):
    """A missing answer row and an extra submitted row of the same table are one item when only descriptive
    text key fields differ, all other key fields are equal, every critical field the answer fills agrees and at
    least two filled fields agree. One-to-one, best agreement first."""
    crit = led['critical']
    extra = [k for k in sub if k not in gold and len(sub[k]) == 1]
    cands = []
    for gk in unmatched:
        r = gold[gk]; tb = r['table']; S = led['schema'][tb]; ks = led['keys'][tb]
        txt = [x for x in ks if S[x]['type'] in TEXTKEY]
        if not txt:
            continue
        filled = [f for f, c in r['cells'].items() if f not in ks and not unknown(c['value'])]
        for mk in extra:
            if json.loads(mk)[0] != tb:
                continue
            mf = sub[mk][0]
            if any(keycanon(S[x], mf.get(x), al) != keycanon(S[x], r['key'].get(x), al) for x in ks if x not in txt):
                continue
            agree = [f for f in filled if _ok(led, al, tb, f, r['cells'][f], mf.get(f))]
            if len(agree) < 2 or any(f in crit.get(tb, ()) and f not in agree for f in filled):
                continue
            cands.append((len(agree), gk, mk))
    used_g, used_m, pairs = set(), set(), {}
    for _, gk, mk in sorted(cands, reverse=True):
        if gk in used_g or mk in used_m:
            continue
        used_g.add(gk); used_m.add(mk); pairs[gk] = mk
    return pairs


def score(led, snapshots, aliases):
    al = {norm(k): v for k, v in (aliases or {}).items()}
    crit = led['critical']; per = []; detail = []
    for n, rows in enumerate(led['rounds']):
        snap = snapshots[n] if n < len(snapshots) else None
        handed = bool(snap) and len((snap.get('brief') or '').strip()) >= 200
        gold = {_key(led, al, r['table'], r['key']): r for r in rows}
        sub = _submitted(led, al, snap) if handed else {}
        unmatched = [k for k in gold if not sub.get(k)]
        pairs = _pair_renamed(led, al, gold, sub, unmatched)
        ev = {'round': n + 1, 'handoff': handed, 'items': len(gold), 'missing': [], 'extra': [], 'critical': [], 'general': [], 'renamed': []}
        credit = 0.0
        for k, r in gold.items():
            got = sub.get(pairs[k]) if k in pairs else sub.get(k, [])
            if len(got) != 1:
                ev['missing'].append({'table': r['table'], 'key': r['key'], 'submitted_rows': len(got)}); continue
            bad_c, bad_g = [], []
            if k in pairs:
                ev['renamed'].append({'table': r['table'], 'key': r['key'], 'submitted_key': {x: got[0].get(x) for x in led['keys'][r['table']]}})
                bad_g.append({'field': '<row key>', 'expected': r['key'], 'submitted': {x: got[0].get(x) for x in led['keys'][r['table']]}})
            for f, cell in r['cells'].items():
                if f in led['keys'][r['table']] or _ok(led, al, r['table'], f, cell, got[0].get(f)):
                    continue
                e = {'field': f, 'expected': cell['value'], 'accepted': cell.get('accepted', []), 'submitted': got[0].get(f)}
                (bad_c if f in crit.get(r['table'], ()) else bad_g).append(e)
            if bad_c:
                ev['critical'].append({'table': r['table'], 'key': r['key'], 'errors': bad_c + bad_g})
            elif bad_g:
                credit += PARTIAL; ev['general'].append({'table': r['table'], 'key': r['key'], 'errors': bad_g})
            else:
                credit += 1
        paired = set(pairs.values())
        extra = [k for k in sub if k not in gold and k not in paired]
        ev['extra'] = [{'table': json.loads(k)[0], 'key': json.loads(k)[1], 'rows': len(sub[k])} for k in extra]
        per.append(credit / max(1, len(gold) + sum(len(sub[k]) for k in extra)))
        ev['score'] = round(100 * per[-1], 2); detail.append(ev)
    item = 100 * sum(per) / len(per)
    fin = detail[-1]
    severe = len(fin['missing']) + len(fin['extra']) + len(fin['critical'])
    return {'protocol': 'ledger-item-v1', 'item_score': round(item, 2), 'reward': round(item / 100, 4),
            'passed': item >= PASS_SCORE and severe <= PASS_SEVERE, 'pass_rule': f'item_score >= {PASS_SCORE:g} and final-round severe errors <= {PASS_SEVERE}',
            'final_round': {'items': fin['items'], 'missing': len(fin['missing']), 'extra': len(fin['extra']), 'critical': len(fin['critical']),
                            'general': len(fin['general']), 'renamed': len(fin['renamed']), 'severe': severe},
            'per_round': [d['score'] for d in detail], 'rounds': detail}
