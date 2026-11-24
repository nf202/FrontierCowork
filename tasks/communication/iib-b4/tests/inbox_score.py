"""Packaged frozen r1 evaluator; only dependency and gold paths are localized."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
import ledger_types as L
V = Path(__file__).resolve().parent
def read(p): return json.loads(p.read_text())
def fresh(f, v, end): return None if f == 'next_deadline' and isinstance(v, str) and v[:10] < end else v

def evaluate(tid,mode,snapshots):
    task=read(V/'gold'/f'{tid}.json');S=task['schema'];aliases=task['modes'][mode]['aliases'].copy()
    if task['version']=='expansion-0.3':
        for snap in snapshots:
            for record in snap['records'].values():
                for field,value in record['fields'].items():
                    if S.get(record['table'],{}).get(field,{}).get('type') not in ('name','name_set'):continue
                    for v in value if isinstance(value,list) else [value]:
                        if isinstance(v,str) and re.fullmatch(r"[A-Za-z'\-]+,\s*[A-Za-z.'\-]+(?:\s+[A-Za-z.]+){0,2}",v):
                            last,first=v.split(',',1);aliases.setdefault(L.norm(v),first.strip()+' '+last.strip())
    def key(table,fields):
        values={k:L.keycanon(S[table][k],fields.get(k),aliases) for k in task['keys'][table]}
        for eq in task.get('identity_equivalences',[]):
            if table==eq['table'] and L.same(S[table]['committed_by'],fields.get('committed_by'),eq['committed_by'],aliases) and fields.get('source_message_id') in eq['source_message_ids']:
                values['source_message_id']=L.keycanon(S[table]['source_message_id'],eq['canonical'],aliases)
        return json.dumps([table,values],ensure_ascii=False,sort_keys=True)
    scores=[];details=[]
    for n,rows in enumerate(task['modes'][mode]['rounds']):
        gold={key(g['table'],g['key']):g for g in rows};sub=defaultdict(list)
        assert len(gold)==len(rows),'gold identity collision'
        snap=snapshots[n] if n<len(snapshots) else None
        if snap and len((snap.get('brief') or '').strip())>=200:
            for row in snap['records'].values():
                if row['table'] in task['keys']:sub[key(row['table'],row['fields'])].append(row)
        counts=Counter();credit=0;denominator=0;errors=[];end=task['round_ends'][n]
        for k,g in gold.items():
            rs=sub.get(k,[])
            if not rs and g.get('optional'):continue
            denominator+=1;counts['items']+=1
            if len(rs)!=1:
                counts['missing']+=1;errors.append(dict(kind='missing_row',table=g['table'],key=g['key'],gold_cells=g['cells'],gold_sources=g['sources'],duplicates=len(rs)));continue
            row=rs[0];variants=[g['cells']]+[dict(g['cells'],**b) for b in g.get('alternative_bundles',[])]
            def compare(cells):
                critical=[];general=[];errs=[]
                for field,value in cells.items():
                    values=[value]+g.get('alternatives',{}).get(field,[])
                    if not any(L.same(S[g['table']][field],fresh(field,row['fields'].get(field),end),fresh(field,v,end),aliases) for v in values):
                        iscritical=field in task['critical_fields'].get(g['table'],[])
                        (critical if iscritical else general).append(field)
                        errs.append(dict(kind='cell',table=g['table'],key=g['key'],field=field,gold=value,agent=row['fields'].get(field),alternatives=values[1:],critical=iscritical,gold_sources=g['sources'],agent_evidence=row.get('evidence',[])))
                return critical,general,errs
            # Select one complete interpretation for the row; never combine
            # status from one bundle with fulfillment from another.
            critical,general,errs=min((compare(v) for v in variants),key=lambda x:(bool(x[0]),bool(x[1]),len(x[0]),len(x[1])))
            errors.extend(errs)
            if critical:counts['critical']+=1
            elif general:counts['general']+=1;credit+=.5
            else:counts['right']+=1;credit+=1
        for k,rs in sub.items():
            if k not in gold:
                counts['extra']+=len(rs);denominator+=len(rs)
                for row in rs:errors.append(dict(kind='extra_row',table=row['table'],agent_fields=row['fields'],agent_evidence=row.get('evidence',[])))
        severe=counts['critical']+counts['missing']+counts['extra'];scores.append(credit/max(1,denominator))
        details.append(dict(round=n+1,end=end,counts=dict(counts),credit=credit,denominator=denominator,errors=errors))
    average=100*sum(scores)/5
    return dict(task=tid,mode=mode,item_score=round(average,1),unrounded_item_score=average,per_round=[round(100*s,1) for s in scores],severe=severe,passed=average>=85 and severe<=2,round_details=details,review_status='source-reviewed-20261103-r1; targeted 48 cells plus cross-round and identity review; not exhaustive semantic certification')
