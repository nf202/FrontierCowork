"""Independent grant verifier arithmetic: cumulative cap differences and cash recursion."""
from pathlib import Path
import json,itertools,xml.etree.ElementTree as ET,re

def load(root):
    root=Path(root);c=json.loads((root/'case.json').read_text())
    text=' '.join(ET.parse(root/'sources/CB2-BD-005-cfr-definitions.xml').getroot().itertext())
    if not re.search(r'first\s+\$50,000',text):raise RuntimeError('Source MTDC cap not found')
    return c,50000

def reconcile(c):
    accepted={};audit={}
    for p in c['projects']:
        for phase in [1,2,3]:
            rs=[r for r in c['revisions'] if r['project']==p['id'] and r['phase']==phase]
            valid=[r for r in rs if r['approval']=='approved' and r['effective_month']<=c['decision_month']]
            accepted[p['id'],phase]=max(valid,key=lambda r:r['version'])
            for r in rs:
                audit[r['record']]='accepted' if r==accepted[p['id'],phase] else r['approval'] if r['approval']!='approved' else 'not_effective' if r['effective_month']>c['decision_month'] else 'superseded'
    return accepted,audit

def evaluate(c,cap,levels,changed=False):
    approved,audit=reconcile(c);rate=.12 if changed else c['elected_indirect_rate'];federal=c['federal_share'];cum={};lines=[];violations=[]
    for h in c['history']:
        if h['category']=='subaward':cum[h['subaward']]=cum.get(h['subaward'],0)+h['amount']
    eligible={'services'};benefit=0;monthly_direct=[0]*4;monthly_indirect=[0]*4;monthly_federal=[0]*4
    for p in c['projects']:
        n=levels[p['id']]
        if n not in range(p['minimum'],4):violations.append(p['id']+': range/minimum')
        for phase in [1,2,3]:
            r=approved[p['id'],phase];take=phase<=n;amount=r['amount'] if take else 0
            prior=cum.get(p['subaward'],0)
            if p['category']=='subaward':
                base=min(cap,prior+amount)-min(cap,prior);cum[p['subaward']]=prior+amount
            else:base=amount if p['category'] in eligible else 0
            indirect=base*rate;charge=(amount+indirect)*federal;local=(amount+indirect)-charge
            month=p['phase_months'][phase-1];monthly_direct[month-1]+=amount;monthly_indirect[month-1]+=indirect;monthly_federal[month-1]+=charge
            benefit+=p['benefits'][phase-1] if take else 0
            lines.append(dict(project=p['id'],phase=phase,record=r['record'],selected=int(take),base_cost=r['amount'],direct=amount,prior=prior,base=base,indirect=indirect,federal=charge,local=local,month=month))
    if sum(levels[p]>=2 for p in ['NORTH','SOUTH','EAST','WEST'])<2:violations.append('two regional phase2 minimum')
    if levels['TRAIN']>=2 and levels['ACCESS']<2:violations.append('training access prerequisite')
    if levels['EAST']==3 and levels['TRAIN']<1:violations.append('east training prerequisite')
    total_fed=sum(x['federal'] for x in lines);match=sum(x['local'] for x in lines)
    if total_fed>c['grant_headroom']+.005:violations.append('federal headroom')
    if match>c['local_match_available']+.005:violations.append('local match')
    # Advance offsets earliest reimbursement claims; month 4 reconciles residual advance.
    advance_remaining=c['initial_advance'];cash=c['opening_cash'];drawn=0;debt=0;cashrows=[]
    local=[6000,1000 if changed else 6000,6000,6000]
    for m in range(1,5):
        claim=monthly_federal[m-2] if m>=2 else 0
        offset=min(advance_remaining,claim);advance_remaining-=offset;receipt=claim-offset
        advance=c['initial_advance'] if m==1 else 0
        refund=advance_remaining if m==4 else 0
        if m==4:advance_remaining=0
        before=cash+local[m-1]+advance+receipt-monthly_direct[m-1]-monthly_indirect[m-1]-refund
        draw=max(0,-before);drawn+=draw;debt+=draw
        repayment=min(debt,max(0,before));debt-=repayment;cash=before+draw-repayment
        cashrows.append([m,local[m-1],advance,claim,offset,receipt,monthly_direct[m-1],monthly_indirect[m-1],refund,draw,repayment,cash,debt,drawn])
    if drawn>c['working_capital_limit']+.005:violations.append('nonrevolving capacity')
    return dict(lines=lines,cash=cashrows,audit=audit,violations=violations,benefit=benefit,federal=total_fed,match=match,direct=sum(monthly_direct),indirect=sum(monthly_indirect),drawn=drawn,closing_debt=debt)

def best(c,cap):
    high=None;plans=[];n=0
    for vals in itertools.product(*(range(p['minimum'],4) for p in c['projects'])):
        plan=dict(zip((p['id'] for p in c['projects']),vals));r=evaluate(c,cap,plan)
        if r['violations']:continue
        n+=1
        if high is None or r['benefit']>high:high=r['benefit'];plans=[plan]
        elif r['benefit']==high:plans.append(plan)
    if high is None:raise RuntimeError('No feasible grant programme')
    return high,plans,n
