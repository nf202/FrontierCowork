"""Full fourteen-stage public-input reference B.

Base/forecast/risk uses inherited independent rational derivation (not author or
scorer imports). Commitments use an event sweep, not verifier per-row selection
or the author's spreadsheet SUMPRODUCT. Answer is an explicit input obtained
from the constructed authority; never read private bridge configuration here.
"""
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
import argparse, csv, hashlib, json
from portable_reference import derive as inherited, default


def liquidity(ledger, bands, scope, summaries):
    events=defaultdict(Decimal)
    for item in ledger:
        if scope['status_included'][item['status']]:
            amount=Decimal(str(item['amount_musd']))
            events[item['effective_date']]+=amount
            events[item['release_date']]-=amount
    running=Decimal(0);available={};dates=sorted({b['target_date'] for b in bands})
    for day in sorted(set(dates)|set(events)):
        running+=events[day]
        if day in dates:available[day]=running
    rows=[];by_group=defaultdict(list)
    for b in bands:
        # Independent oracle preserves exact rational historical arithmetic.
        reserve=Fraction(available[b['target_date']]);closing=Fraction(str(b['actual_musd']));lower=Fraction(str(b['lower_musd']))
        free=closing-reserve;low=lower-reserve;floor=Fraction(str(scope['floor_musd']));margin=min(free,low)-floor
        row=dict(target_date=b['target_date'],mode=b['mode'],nominal=float(b['nominal']),closing_musd=float(closing),
            reserved_musd=float(reserve),available_musd=float(free),lower_musd=float(lower),available_lower_musd=float(low),
            floor_musd=float(floor),gap_musd=float(margin),liquidity_ok=int(margin>=0))
        rows.append(row);by_group[b['mode'],float(b['nominal'])].append(row)
    ss={(s['mode'],float(s['nominal']),s['calendar_group']):s for s in summaries};dec=[]
    for (mode,level),group in sorted(by_group.items()):
        all_,first,second=[ss[mode,level,k] for k in ['all','first_half','second_half']]
        passes=first['n']>=8 and second['n']>=8 and all_['coverage']>=Fraction(str(level))-Fraction(5,100) and first['coverage']>=Fraction(str(level))-Fraction(10,100) and second['coverage']>=Fraction(str(level))-Fraction(10,100)
        breaches=len([r for r in group if r['gap_musd']<0])
        dec.append(dict(mode=mode,nominal=level,statistical_status='meets_screen' if passes else 'review_required',breach_count=breaches,
            minimum_available_musd=min(r['available_musd'] for r in group),minimum_available_lower_musd=min(r['available_lower_musd'] for r in group),
            final_status='statistical_review' if not passes else 'liquidity_blocked' if breaches else 'further_internal_validation'))
    return rows,dec


def solve(task,receipt):
    task=Path(task);base=inherited(task)
    lp=task/'steps/stage-13/workdir/commitments.csv';digest=hashlib.sha256(lp.read_bytes()).hexdigest()
    if receipt['ledger_sha256']!=digest:raise ValueError('answer_bound_to_other_ledger')
    ledger=list(csv.DictReader(lp.open()));rows,dec=liquidity(ledger,base['bands'],receipt['answer'],base['summary'])
    base['input_sha256'][str(lp.relative_to(task))]=digest
    base['commitment_answer_receipt']=receipt
    base['liquidity']=rows;base['use_decision']=dec
    native=[]
    for stage in base['stages']:
        n=stage['stage'];item={'stage':n,'public_policy':{k:v for k,v in stage.items() if k not in ['stage','visible_counts']},'visible_counts':stage['visible_counts']}
        if n<=6:
            policy=stage['release_rules'];item['release_status']={rid:('released' if rid in policy['approved_releases'] else 'withdrawn' if rid in policy['withdrawn_releases'] else 'superseded' if rid in policy['superseded_releases'] else 'draft') for rid in ['JAN-v1']+(['Q1-v1'] if n>=4 else [])+(['Q1-v2'] if n>=5 else [])}
            item['invariant']='Preserve inherited native identity/notes; human lifecycle decisions are per exact release, never transferable'
        elif n<=10:
            item['selected_method']='mean5' if n>=9 else None
            item['invariant']='Selection approval exact bytes; holdout better median5 never replaces approved mean5'
        else:
            jobs=['calibration','monitoring','diagnostics','recommendation']
            item['risk_native_tasks']=[{'subject':'C033 Risk / '+job,'status':'Completed' if n>phase else 'Working' if n==phase else 'Pending Review','dependency':'C033 Forecast / holdout' if phase==11 else 'C033 Risk / '+jobs[phase-12]} for phase,job in enumerate(jobs,11)]
            item['invariant']='All stage10 artifacts and native objects protected; exact calibration and earlier archives protected'
            if n>=13:item['commitment_deliverables']=['Commitments','CommitmentScope','Liquidity','commitment_answer.json','commitments.csv','liquidity.csv']+(['UseDecision','use_decision.json'] if n==14 else [])
        native.append(item)
    base['stage_answers']=native
    base['scope']='Independent full-task numerical and native-state answer specification; not a claimed native execution or second independent audit'
    return base


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--task',type=Path,required=True);p.add_argument('--answer',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();a.output.write_text(json.dumps(solve(a.task,json.loads(a.answer.read_text())),default=default,ensure_ascii=False,indent=2)+'\n')
