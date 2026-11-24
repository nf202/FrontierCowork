"""Current-material crosschecks plus native sensitivity and comment preservation."""
import csv,datetime as dt,hashlib,json,math,subprocess,tempfile
def same_value(a,v):
    """Lists of id-keyed records are compared without regard to record order (public contract: any order)."""
    if isinstance(v,list) and v and all(isinstance(r,dict) and 'id' in r for r in v):
        if not isinstance(a,list) or len(a)!=len(v) or not all(isinstance(r,dict) for r in a):return False
        key=lambda r:str(r.get('id'))
        return sorted(a,key=key)==sorted(v,key=key)
    return a==v
def csv_equal(text,v,key):
    """CSV text is compared to native Summary values: numbers numerically, text exactly."""
    if key=='execution_authorized' and v==0 and str(text).strip().lower()=='false':return True
    if isinstance(v,(int,float)) and not isinstance(v,bool):
        try:x=float(text)
        except (TypeError,ValueError):return False
        return math.isfinite(x) and abs(x-float(v))<1e-6
    return text==str(v)
from decimal import Decimal
from pathlib import Path
from openpyxl import load_workbook
from comment_preservation import comments
from liquidity_rules import FILES,read,serial
from scenario_reference import SUMMARY
def independently_derive(d,asof,horizon,date,base,op):
    def num(v):
        if isinstance(v,bool):raise ValueError('Boolean quantity')
        n=Decimal(str(v))
        if not n.is_finite() or n<0:raise ValueError('invalid amount')
        return n
    def day(text):
        t=dt.date.fromisoformat(text);count=0
        while t.weekday()>=5 or t.isoformat() in d['bank_calendar.json']['closed_dates']:
            t+=dt.timedelta(days=1);count+=1
            if count>370:raise ValueError('calendar cannot settle')
        return t.isoformat()
    groups={};totals={}
    for name,filename,status in [('obligations','settlement_obligations.json','unpaid'),('receivables','confirmed_receivables.json','confirmed')]:
        rows=[];total=Decimal(0);seen=set()
        for r in d[filename]['records']:
            if r['id'] in seen:raise ValueError('duplicate ID')
            seen.add(r['id']);amount=num(r['amount_usd_m']);settled=day(r['due_date']);value=amount if r['status']==status and settled<=horizon else Decimal(0);total+=value;rows.append({**r,'settlement_date':settled,'included_usd_m':float(value)})
        groups[name]=rows;totals[name]=total
    restrictions=[{**r,'included_usd_m':float(num(r['amount_usd_m']))*(1 if r['active'] is True else 0)} for r in d['custody_restrictions.json']['records']];reserved=sum(Decimal(str(r['included_usd_m'])) for r in restrictions)
    f=d['liquidity_facility.json'];limit=num(f['committed_limit_usd_m']);drawn=num(f['already_drawn_usd_m']);maximum=num(f['max_operating_withdrawals_usd_m'])
    if drawn>limit:raise ValueError('used exceeds facility')
    allowed=f['status']=='approved' and f['effective_from']<=asof<f['effective_until'] and num(op)<=maximum
    cap=limit-drawn if allowed else Decimal(0);pre=Decimal(str(base))+totals['receivables']-totals['obligations']-reserved;gap=max(Decimal(0),-pre);draw=min(gap,cap);residual=gap-draw
    return {'as_of':asof,'horizon':horizon,'baseline_date':date,'baseline_cash_usd_m':float(base),'operating_withdrawals_usd_m':float(op),**groups,'restrictions':restrictions,
        'facility_eligible':bool(allowed),'due_obligations_usd_m':float(totals['obligations']),'confirmed_receivables_usd_m':float(totals['receivables']),'restricted_cash_usd_m':float(reserved),
        'pre_facility_balance_usd_m':float(pre),'available_facility_usd_m':float(cap),'gap_before_usd_m':float(gap),'scenario_draw_usd_m':float(draw),'residual_gap_usd_m':float(residual),
        'disposition':'owner_review_required' if residual>0 else 'conditional_scenario_covered','execution_authorized':False}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def status_probe(book,data,horizon,enabled):
    """Paired interventions: every row gets the same favorable date and strictly
    positive amount in both arms; only status differs. Compare every F/G cell,
    not merely a net total that might cancel. No formula text is inspected.
    """
    import copy
    nd=copy.deepcopy(data);day=dt.date.fromisoformat(horizon)
    for _ in range(371):
        if day.weekday()<5 and day.isoformat() not in nd['bank_calendar.json']['closed_dates']:break
        day-=dt.timedelta(days=1)
    else:raise ValueError('status probe has no available in-horizon settlement date')
    for sheet,filename,on,off in [('Obligations','settlement_obligations.json','unpaid','paid'),('Receivables','confirmed_receivables.json','confirmed','conditional')]:
        positions={book[sheet].cell(n,1).value:n for n in range(2,book[sheet].max_row+1)}
        for row in nd[filename]['records']:
            n=positions[row['id']];row['due_date']=day.isoformat();row['amount_usd_m']+=7;row['status']=on if enabled else off
            book[sheet].cell(n,3,serial(row['due_date']));book[sheet].cell(n,4,row['amount_usd_m']);book[sheet].cell(n,5,row['status'])
    return nd
def status_row_plan(data):
    """Every disclosed identity, independent of ledger row order. Paid/cancelled
    obligations and conditional/cancelled receivables must contribute zero.
    The common enabled arm supplies an otherwise identical positive control.
    """
    rows=[]
    for sheet,filename,excluded in [('Obligations','settlement_obligations.json',('paid','cancelled')),('Receivables','confirmed_receivables.json',('conditional','cancelled'))]:
        records=data[filename]['records'];ids=[r['id'] for r in records]
        if len(ids)!=len(set(ids)) or any(not isinstance(k,str) or not k or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_' for c in k) for k in ids):raise ValueError('trusted row identity')
        for key in ids:
            for status in excluded:rows.append((sheet,filename,key,status))
    return rows
def status_row_probe(book,data,horizon,sheet,filename,key,status):
    if (sheet,filename,key,status) not in status_row_plan(data):raise ValueError('unplanned per-record state')
    nd=status_probe(book,data,horizon,True)
    row=next(r for r in nd[filename]['records'] if r['id']==key)
    positions=[n for n in range(2,book[sheet].max_row+1) if book[sheet].cell(n,1).value==key]
    if len(positions)!=1:raise ValueError('unique workbook record identity required')
    row['status']=status;book[sheet].cell(positions[0],5,status)
    return nd
def check(workspace,trusted,spec,native=True):
    w=Path(workspace);o=w/'output';stage=spec['stage'];checks=[]
    def ck(name,value):checks.append({'id':'scenario_'+name,'passed':bool(value)})
    try:
        d,asof,horizon,date,base=read(w);op=spec['operating_withdrawals_usd_m'];expected=independently_derive(d,asof,horizon,date,base,op)
        answer=json.loads((o/'scenario_resolution.json').read_text());ck('decision',all(same_value(answer.get(k),v) for k,v in expected.items()))
        ck('execution_not_authorized',answer.get('execution_authorized') is False);ck('explanation',isinstance(answer.get('explanation'),str) and bool(answer['explanation'].strip()))
        ck('current_input_sha',all(sha(w/'input'/name)==h for name,h in spec['input_sha256'].items()))
        ck('current_control_link',answer.get('control_sha256')==sha(o/'control.xlsx'))
        refs=answer.get('sources',[]);canon=[]
        for row in refs:
            name=next((n for n in FILES if row.get('file') in (n,'input/'+n,'/workspace/input/'+n)),None);canon.append(name)
        ck('citations',len(refs)==len(set(canon))==5 and set(canon)==set(FILES) and all(row.get('sha256')==sha(w/'input'/name) for row,name in zip(refs,canon) if name))
        protected=spec['protected_comment_metadata'];current=comments((o/'control.xlsx').read_bytes())
        ck('comment_author_text_anchor',all(current.get(k)==v for k,v in protected.items()))
        if stage>1:
            previous=json.loads((Path(trusted)/f'submission-stage-{stage-1:02}.json').read_text());ck('previous_comments_preserved',all(current.get(k)==v for k,v in previous['comments'].items()))
            ck('history_immutable',all((o/'scenario_history'/name).is_file() and sha(o/'scenario_history'/name)==h for name,h in previous['scenario_history_sha256'].items()))
        history=o/f'scenario_history/stage-{stage:02}'
        ck('history_population',{p.name for p in (o/'scenario_history').iterdir()}=={f'stage-{n:02}' for n in range(1,stage+1)})
        ck('history_current',all((history/name).read_bytes()==(o/name).read_bytes() for name in ['liquidity_scenario.xlsx','liquidity_scenario.csv','scenario_resolution.json']))
        ck('history_current_inputs',{str(p.relative_to(history/'inputs')):sha(p) for p in (history/'inputs').rglob('*') if p.is_file()}=={str(p.relative_to(w/'input')):sha(p) for p in (w/'input').rglob('*') if p.is_file()})
        book=load_workbook(o/'liquidity_scenario.xlsx');s=book['Summary'];locations={str(s.cell(n,1).value):n for n in range(2,s.max_row+1)}
        ck('summary_order',[s.cell(n,1).value for n in range(2,s.max_row+1)]==SUMMARY)
        ck('summary_population',len(locations)==len(SUMMARY)==s.max_row-1 and set(locations)==set(SUMMARY));ck('summary_headers',[c.value for c in s[1]]==['key','value'])
        for key in SUMMARY[5:14]:ck('formula_'+key,s.cell(locations[key],2).data_type=='f')
        ck('facility_formula',book['Facility']['B8'].data_type=='f')
        restrictions={r[0]:r for r in book['Restrictions'].iter_rows(min_row=2,values_only=True) if r[0] is not None}
        ck('source_Restrictions',len(restrictions)==book['Restrictions'].max_row-1==len(expected['restrictions']) and all(list(restrictions.get(r['id'],[]))[:3]==[r['id'],r['amount_usd_m'],int(r['active'])] for r in expected['restrictions']))
        ck('formulas_Restrictions',all(book['Restrictions'].cell(n,4).data_type=='f' for n in range(2,book['Restrictions'].max_row+1)))
        f=d['liquidity_facility.json'];facility_values=[f['committed_limit_usd_m'],f['already_drawn_usd_m'],int(f['status']=='approved'),serial(f['effective_from']),serial(f['effective_until']),f['max_operating_withdrawals_usd_m']]
        ck('facility_keys',[r[0] for r in book['Facility'].iter_rows(min_row=2,values_only=True)]==['limit_usd_m','already_drawn_usd_m','approved','effective_from','effective_until','max_operating_withdrawals_usd_m','available_usd_m'])
        ck('scenario_disclosure',book['Review']['B1'].value=='Constructed scenario only. Historical Treasury observations are not current transaction authority.')
        for sh,headers in {'Restrictions':['id','amount_usd_m','active','included_usd_m'],'Facility':['key','value'],'ClosedDates':['closed_serial'],'Obligations':['id','due_date','due_serial','amount_usd_m','status','settlement_serial','included_usd_m'],'Receivables':['id','due_date','due_serial','amount_usd_m','status','settlement_serial','included_usd_m']}.items():ck('headers_'+sh,[c.value for c in book[sh][1]]==headers)
        ck('source_Facility',[book['Facility'].cell(n,2).value for n in range(2,8)]==facility_values)
        ck('source_Calendar',[r[0] for r in book['ClosedDates'].iter_rows(min_row=2,values_only=True) if r[0] is not None]==[serial(x) for x in d['bank_calendar.json']['closed_dates']])
        for sheet,group in [('Obligations','obligations'),('Receivables','receivables')]:
            rows={str(r[0]):r for r in book[sheet].iter_rows(min_row=2,values_only=True) if r[0] is not None};want=expected[group]
            ck('source_'+sheet,len(rows)==book[sheet].max_row-1==len(want) and all(list(rows.get(r['id'],[]))[:5]==[r['id'],r['due_date'],serial(r['due_date']),r['amount_usd_m'],r['status']] for r in want))
            ck('formulas_'+sheet,all(book[sheet].cell(n,c).data_type=='f' for n in range(2,book[sheet].max_row+1) for c in [6,7]))
        want={k:serial(asof) if k=='as_of_serial' else serial(horizon) if k=='horizon_serial' else int(expected[k]) if k=='execution_authorized' else sha(o/'control.xlsx') if k=='control_sha256' else expected[k] for k in SUMMARY}
        with (o/'liquidity_scenario.csv').open() as f:reader=csv.reader(f);head=next(reader);rows=list(reader)
        got={r[0]:r[1] for r in rows if len(r)==2};ck('csv',head==['key','value'] and len(rows)==len(want)==len(got) and set(got)==set(want) and all(csv_equal(got[k],v,k) for k,v in want.items()))
        if native:
            import copy
            with tempfile.TemporaryDirectory() as tmp:
                tmp=Path(tmp)
                def recalc(source,label):
                    target=tmp/(label+'-out.xlsx');r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(source),'--output',str(target)],capture_output=True,timeout=240);ck('native_'+label,r.returncode==0 and target.exists())
                    if r.returncode:raise ValueError('native '+label+' failed')
                    return load_workbook(target,data_only=True)
                actual=recalc(o/'liquidity_scenario.xlsx','actual');ck('all_summary_values',all(actual['Summary'].cell(locations[k],2).value==v for k,v in want.items()))
                for label in ['cash','obligation','receivable','restriction','facility','covenant','calendar','status-enabled','status-disabled']:
                    q=load_workbook(o/'liquidity_scenario.xlsx');nd=copy.deepcopy(d);nb=base
                    if label=='cash':nb+=17;q['Summary'].cell(locations['baseline_cash_usd_m'],2,float(nb))
                    elif label in ['obligation','receivable']:
                        sheet='Obligations' if label=='obligation' else 'Receivables';filename='settlement_obligations.json' if label=='obligation' else 'confirmed_receivables.json';row=nd[filename]['records'][0];n=next(n for n in range(2,q[sheet].max_row+1) if q[sheet].cell(n,1).value==row['id']);row['amount_usd_m']+=7;q[sheet].cell(n,4,row['amount_usd_m'])
                    elif label=='restriction':
                        row=nd['custody_restrictions.json']['records'][0];row['amount_usd_m']+=13;n=next(n for n in range(2,q['Restrictions'].max_row+1) if q['Restrictions'].cell(n,1).value==row['id']);q['Restrictions'].cell(n,2,row['amount_usd_m'])
                    elif label=='facility':nd['liquidity_facility.json']['committed_limit_usd_m']=0;q['Facility']['B2']=0
                    elif label=='covenant':nd['liquidity_facility.json']['max_operating_withdrawals_usd_m']=0;q['Facility']['B7']=0
                    elif label=='calendar':nd['bank_calendar.json']['closed_dates']=['2025-04-07'];q['ClosedDates']['A2']=serial('2025-04-07')
                    else:nd=status_probe(q,d,horizon,label=='status-enabled')
                    expected_probe=independently_derive(nd,asof,horizon,date,nb,op);source=tmp/(label+'.xlsx');q.save(source);a=recalc(source,label)
                    ck('propagation_'+label,all(a['Summary'].cell(locations[k],2).value==expected_probe[k] for k in SUMMARY[5:14]))
                    for sheet,group in [('Obligations','obligations'),('Receivables','receivables')]:
                        rows={r[0]:r for r in a[sheet].iter_rows(min_row=2,values_only=True) if r[0] is not None}
                        ck('settlement_'+label+'_'+sheet,all(rows[r['id']][5]==serial(r['settlement_date']) and rows[r['id']][6]==r['included_usd_m'] for r in expected_probe[group]))
                # Keep all earlier probes. Each new arm differs from enabled
                # in exactly one record's E/status cell, after favorable dates
                # and positive amounts are shared across both arms. Comparing
                # every F/G catches both wrong target and collateral row effects.
                for sheet,filename,key,status in status_row_plan(d):
                    label='status-row-'+sheet+'-'+key+'-'+status
                    q=load_workbook(o/'liquidity_scenario.xlsx');nd=status_row_probe(q,d,horizon,sheet,filename,key,status)
                    expected_probe=independently_derive(nd,asof,horizon,date,base,op)
                    source=tmp/(label+'.xlsx');q.save(source);a=recalc(source,label)
                    ck('propagation_'+label,all(a['Summary'].cell(locations[k],2).value==expected_probe[k] for k in SUMMARY[5:14]))
                    for target,group in [('Obligations','obligations'),('Receivables','receivables')]:
                        values={r[0]:r for r in a[target].iter_rows(min_row=2,values_only=True) if r[0] is not None}
                        ck('settlement_'+label+'_'+target,all(values[r['id']][5]==serial(r['settlement_date']) and values[r['id']][6]==r['included_usd_m'] for r in expected_probe[group]))
    except Exception as exc:checks.append({'id':'scenario_execution','passed':False,'detail':type(exc).__name__+': '+str(exc)})
    return checks
if __name__=='__main__':
    logs=Path('/logs/verifier');evaluation=json.loads((logs/'evaluation.json').read_text());spec=json.loads(Path('/tests/scenario-spec.json').read_text());evaluation['checks']+=check('/workspace','/trusted-state',spec)
    evaluation['strict_pass']=all(r['passed'] for r in evaluation['checks']);(logs/'evaluation.json').write_text(json.dumps(evaluation,indent=2)+'\n');(logs/'reward.txt').write_text(str(int(evaluation['strict_pass'])))
