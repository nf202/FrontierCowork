"""Independent chronological state machine and settlement oracle for new fleet case."""
from pathlib import Path
import json,itertools
def load(root):
    root=Path(root);case=json.loads((root/'case.json').read_text());facts=set()
    for p in (root/'sources').glob('*facts*.json'):
        for r in json.loads(p.read_text()):facts.add((r['Make'],r['Model'],int(r['ModelYear']),r['NHTSACampaignNumber']))
    if not facts:raise RuntimeError('Missing NHTSA source facts')
    return case,facts
def baseline(c,facts):
    fleet={v['vehicle']:v for v in c['vehicles']};rows=[];audit={}
    for b in c['bookings']:
        es=[e for e in c['scope_evidence'] if e['job']==b['job']];eligible=[e for e in es if e['status']=='approved' and e['signed_day']<=c['asof_day']]
        e=max(eligible,key=lambda e:e['version'])
        for q in es:audit[q['evidence']]='accepted' if q==e else q['status'] if q['status']!='approved' else 'future' if q['signed_day']>0 else 'superseded'
        v=fleet[b['vehicle']];published=(v['make'],v['model'],v['year'],b['campaign']) in facts
        events=[p for p in c['prior_events'] if p['job']==b['job'] and p['approved'] and p['day']<=0]
        prior=max(events,key=lambda e:e['day'])['state'] if events else 'open'
        status='source_mismatch' if not published else 'out_of_scope' if e['determination']=='not_applies' else 'hold_unknown' if e['determination']=='unknown' else 'already_accepted' if prior=='accepted' else 'active'
        rows.append(dict(job=b['job'],vehicle=b['vehicle'],campaign=b['campaign'],scope=e['evidence'],status=status,day=b['approved_day'] if status=='active' else 0,vendor=b['vendor'],deposit=b['deposit'],refund=b['deposit'] if status!='active' else 0,price=b['transport_price']))
    return rows,audit
def final_work(c,facts):
    initial,_=baseline(c,facts);active={r['job']:r for r in initial if r['status']=='active'};work=[]
    accepted={a['job'] for a in c['locked_actual'] if a['accepted']}
    reopened={e['job'] for e in c['updates'] if e['approved'] and e['type']=='reopened'}
    for jid,row in active.items():
        if jid not in accepted:work.append(dict(key=jid+'-1',job=jid,vehicle=row['vehicle'],attempt=1,earliest=2,price=row['price'],deposit=row['deposit']))
        elif jid in reopened:work.append(dict(key=jid+'-2',job=jid,vehicle=row['vehicle'],attempt=2,earliest=c['reopening_release_day'][jid],price=c['reopened_transport_price'],deposit=0))
    return work
def assess(c,facts,plan,mult=1,rental_mult=1):
    initial,audit=baseline(c,facts);work=final_work(c,facts);look={r['job']:r for r in initial};fleet={v['vehicle']:v for v in c['vehicles']};viol=[];rows=[];occupancy={d:set() for d in range(1,6)}
    locked=[(r['job']+'-'+str(r['attempt']),r['job'],r['day'],r['vendor'],r['transport'],look[r['job']]['deposit']) for r in c['locked_actual']]
    if set(plan)!={w['key'] for w in work}:return {'violations':['remaining work coverage']}
    for item in work:
        day,vendor=plan[item['key']]
        if day not in c['final_window'] or day<item['earliest'] or vendor not in ['North','South']:viol.append(item['key']+': invalid appointment')
        if day==2 and vendor=='North':viol.append('North unavailable day 2')
        if vendor!=look[item['job']]['vendor']:viol.append('unapproved workshop/transport supplier')
        locked.append((item['key'],item['job'],day,vendor,item['price']*mult,item['deposit']))
    for key,jid,day,vendor,price,deposit in locked:
        if day not in occupancy:continue
        veh=look[jid]['vehicle'];occupancy[day].add(veh)
        rental=fleet[veh]['rental_daily']*(rental_mult if day>=2 else 1)
        rows.append(dict(key=key,job=jid,vehicle=veh,day=day,vendor=vendor,transport=price,deposit=deposit,rental=rental,balance=price-deposit))
    for d in range(1,6):
        if len(occupancy[d])>len(fleet)-c['minimum_fleet_available']:viol.append('minimum operating fleet')
        for vendor in ['North','South']:
            if sum(r['day']==d and r['vendor']==vendor for r in rows)>c['vendor_capacity']:viol.append('workshop capacity')
        vehicles=[r['vehicle'] for r in rows if r['day']==d]
        if len(vehicles)!=len(set(vehicles)):viol.append('same vehicle two jobs on same day')
    # Approved original appointments moved by operator incur 25; supplier closure is free.
    fees=[]
    for w in work:
        old=look[w['job']];day,vendor=plan[w['key']]
        fee=0 if w['attempt']==2 or day==old['day'] else 0 if old['vendor']=='North' and old['day']==2 else 25
        fees.append((w['key'],fee))
    refunds=sum(r['refund'] for r in initial);deposits=sum(r['deposit'] for r in initial)
    transport=sum(r['transport'] for r in rows);rental=sum(r['rental'] for r in rows);fee=sum(f[1] for f in fees)
    # Deposits were paid at day 0. Invalid bookings refund; active deposits are offsets,
    # not additional transport expense. All later accepted balances are settled once.
    daily=[];cash=c['initial_cash']-deposits;total_balance=0
    for day in range(1,6):
        refund=refunds if day==1 else 0;balance=sum(r['balance'] for r in rows if r['day']==day);hire=sum(r['rental'] for r in rows if r['day']==day);admin=fee if day==2 else 0
        cash+=refund-balance-hire-admin;total_balance+=balance;daily.append([day,refund,balance,hire,admin,cash,len(occupancy[day]),len(fleet)-len(occupancy[day])])
    objective=sum(r['rental'] for r in rows if r['day']>=2)+fee # replacement-day counts are one per job
    # Primary objective is earliest completion: sum of remaining job days. Logistics
    # cost is reported, not minimised, because this case restricts the named suppliers.
    completion=sum(plan[w['key']][0] for w in work)
    return dict(violations=viol,initial=initial,audit=audit,work=work,rows=rows,fees=dict(fees),daily=daily,transport=transport,rental=rental,fee=fee,refunds=refunds,deposits=deposits,total_balance=total_balance,total_expense=transport+rental+fee,end_cash=cash,completion=completion)
def best(c,facts):
    work=final_work(c,facts);lookup={r['job']:r for r in baseline(c,facts)[0]};valid=[];goal=None
    for ds in itertools.product(*(range(w['earliest'],6) for w in work)):
        plan={w['key']:(d,lookup[w['job']]['vendor']) for w,d in zip(work,ds)};r=assess(c,facts,plan)
        if r['violations']:continue
        if goal is None or r['completion']<goal:goal=r['completion'];valid=[plan]
        elif r['completion']==goal:valid.append(plan)
    if goal is None:raise RuntimeError('No feasible reopening schedule')
    return goal,valid
