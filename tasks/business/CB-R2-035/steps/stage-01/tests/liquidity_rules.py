"""Constructed scenario decisions from current public inputs; no future inputs."""
import csv,datetime as dt,hashlib,json
from decimal import Decimal as D
from pathlib import Path
FILES=['settlement_obligations.json','confirmed_receivables.json','custody_restrictions.json','liquidity_facility.json','bank_calendar.json']
EPOCH=dt.date(1899,12,30)
def serial(s):return (dt.date.fromisoformat(s)-EPOCH).days
def settle(text,closed):
    day=dt.date.fromisoformat(text)
    for _ in range(370):
        if day.weekday()<5 and day.isoformat() not in closed:return day.isoformat()
        day+=dt.timedelta(days=1)
    raise ValueError('no bank settlement day within370 days')
def amount(v):
    if isinstance(v,bool):raise ValueError('Boolean money')
    n=D(str(v))
    if not n.is_finite() or n<0:raise ValueError('invalid nonnegative money')
    return n
def read(workspace):
    i=Path(workspace)/'input';docs={n:json.loads((i/n).read_text()) for n in FILES}
    if any(d['origin']!='constructed_internal_scenario' for d in docs.values()):raise ValueError('missing scenario disclosure')
    request=json.loads((i/'commission.json').read_text());asof=request['as_of'];horizon=(dt.date.fromisoformat(asof)+dt.timedelta(days=3)).isoformat()
    balances=[r for r in csv.DictReader((i/'balances.csv').open()) if r['account_type']=='Treasury General Account (TGA) Closing Balance']
    last=max(balances,key=lambda r:r['record_date']);base=amount(last['open_today_bal']);return docs,asof,horizon,last['record_date'],base
def derive(d,asof,horizon,date,base,operating_withdrawals):
    closed=set(d['bank_calendar.json']['closed_dates']);obligations=[];receipts=[]
    for file,target,include_status in [('settlement_obligations.json',obligations,'unpaid'),('confirmed_receivables.json',receipts,'confirmed')]:
        seen=set()
        for row in d[file]['records']:
            if row['id'] in seen:raise ValueError('duplicate responsibility record')
            seen.add(row['id']);a=amount(row['amount_usd_m']);day=settle(row['due_date'],closed);included=a if row['status']==include_status and day<=horizon else D(0)
            target.append({**row,'settlement_date':day,'included_usd_m':float(included)})
    restrictions=[]
    for row in d['custody_restrictions.json']['records']:
        a=amount(row['amount_usd_m']);restrictions.append({**row,'included_usd_m':float(a if row['active'] is True else 0)})
    facility=d['liquidity_facility.json'];limit=amount(facility['committed_limit_usd_m']);used=amount(facility['already_drawn_usd_m']);ceiling=amount(facility['max_operating_withdrawals_usd_m'])
    if used>limit:raise ValueError('facility drawn exceeds limit')
    eligible=facility['status']=='approved' and facility['effective_from']<=asof<facility['effective_until'] and amount(operating_withdrawals)<=ceiling
    available=limit-used if eligible else D(0)
    outflow=sum((D(str(r['included_usd_m'])) for r in obligations),D(0));inflow=sum((D(str(r['included_usd_m'])) for r in receipts),D(0));restricted=sum((D(str(r['included_usd_m'])) for r in restrictions),D(0))
    before=base+inflow-outflow-restricted;gap=max(D(0),-before);draw=min(gap,available);residual=gap-draw
    return {'as_of':asof,'horizon':horizon,'baseline_date':date,'baseline_cash_usd_m':float(base),'operating_withdrawals_usd_m':float(operating_withdrawals),
        'obligations':obligations,'receivables':receipts,'restrictions':restrictions,'facility_eligible':bool(eligible),
        'due_obligations_usd_m':float(outflow),'confirmed_receivables_usd_m':float(inflow),'restricted_cash_usd_m':float(restricted),'pre_facility_balance_usd_m':float(before),
        'available_facility_usd_m':float(available),'gap_before_usd_m':float(gap),'scenario_draw_usd_m':float(draw),'residual_gap_usd_m':float(residual),
        'disposition':'owner_review_required' if residual>0 else 'conditional_scenario_covered','execution_authorized':False}

def citations(workspace):
    i=Path(workspace)/'input';return [{'file':name,'sha256':hashlib.sha256((i/name).read_bytes()).hexdigest()} for name in FILES]
