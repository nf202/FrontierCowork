"""Source-first sealed evaluator; imports no author implementation."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime
from collections import defaultdict
import csv,hashlib,json,math,shutil,subprocess,tempfile
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)
stage=json.loads((T/'policy.json').read_text())['stage'];checks=[];D=Decimal
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
def ck(name,condition,detail=None):checks.append({'name':name,'passed':bool(condition),'detail':detail})
def near(x,y):
    try:return math.isfinite(float(x)) and abs(float(x)-float(y))<1e-6
    except (TypeError,ValueError):return False
def table(w,name,keys):
    vals=list(w[name].values);heads=vals[0];rows=[dict(zip(heads,r)) for r in vals[1:] if r[0] is not None]
    keyed={tuple(str(r[k]) for k in keys):r for r in rows};ck('unique:'+name,len(keyed)==len(rows));return keyed
def native(src,dst,mutations=None):
    inp=dst.with_name(dst.stem+'-input.xlsx');shutil.copy2(src,inp)
    args=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(dst)]
    if mutations:
        m=dst.with_suffix('.json');m.write_text(json.dumps(mutations));args+=['--mutations',str(m)]
    subprocess.run(args,check=True,capture_output=True,timeout=180);return load_workbook(dst,data_only=True)
try:
    rows=list(csv.DictReader((T/'source.csv').open()));fields=list(rows[0]);source={r['source_row']:r for r in rows}
    assert len(source)==len(rows);when=lambda r:datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M')
    negatives={k:r for k,r in source.items() if D(r['Quantity'])<0};pos={k:r for k,r in source.items() if D(r['Quantity'])>0}
    ck('source_population',len(rows)==(1180 if stage<8 else 1225) and len(negatives)==(22 if stage<8 else 26))
    exclusions=[] if stage<9 else [{'positive_key':'122408','reason':'W006-1 internal source-use withdrawal; original row remains genuine.'}]
    excluded={r['positive_key'] for r in exclusions};approval=None if stage==6 else {'negative_key':'129739','positive_key':'106313' if stage==10 else '122408','approval_id':'A006-2' if stage==10 else 'A006-1'}
    ah=[]
    if stage>=7:ah.append({'event_id':'A006-1','negative_key':'129739','positive_key':'122408','action':'approve_hypothesis'})
    if stage>=9:ah.append({'event_id':'W006-1','negative_key':'129739','positive_key':'122408','action':'withdraw_eligibility'})
    if stage>=10:ah.append({'event_id':'A006-2','negative_key':'129739','positive_key':'106313','action':'approve_replacement'})
    expected={};relations={};candidate_keys={};defaults={}
    for key,r in negatives.items():
        eligible=sorted((pk for pk,p in pos.items() if (p['CustomerID'],p['StockCode'])==(r['CustomerID'],r['StockCode'])
            and D(p['UnitPrice'])==D(r['UnitPrice']) and when(p)<=when(r)),key=lambda pk:(when(pos[pk]),int(pk)))
        candidate_keys[key]=eligible
        default=next((pk for pk in eligible if pk not in excluded and D(pos[pk]['Quantity'])>=-D(r['Quantity'])),None);defaults[key]=default
        chosen=approval['positive_key'] if approval and key=='129739' else default;aid=approval['approval_id'] if approval and key=='129739' else None
        status=('needs_amendment' if chosen in excluded else 'approved') if aid else 'proposed' if chosen else 'unmatched'
        qty=min(-D(r['Quantity']),D(pos[chosen]['Quantity'])) if status in ['approved','proposed'] else D(0)
        expected[key]={'current_positive':chosen,'status':status,'approval_id':aid,'hypothesis_quantity':float(qty),'hypothesis_gbp':float(qty*D(r['UnitPrice']))}
        for pk in eligible:relations[key,pk]={'positive_quantity':D(pos[pk]['Quantity']),'negative_quantity':D(r['Quantity']),
            'unit_price':D(r['UnitPrice']),'eligible':int(pk not in excluded)}
    baseline=read(V/'stage-5.json');after=read(V/'after.json');prior=read(V/f'stage-{stage-1}.json')
    for name,digest in baseline['output_sha256'].items():ck('base_file:'+name,(O/name).is_file() and sha(O/name)==digest)
    for kind in ['Project','Task','Journal Entry','Sales Invoice','Customer','Item','Supplier','Contract']:
        ck('unchanged_native:'+kind,after['doctypes'][kind]==baseline['doctypes'][kind])
    ck('no_posting',not after['unexpected_submitted'])
    old={r['name']:r for r in baseline['doctypes']['Issue']};now={r['name']:r for r in after['doctypes']['Issue']}
    for name,d in old.items():ck('old_issue:'+name,now.get(name)==d)
    new=[d for name,d in now.items() if name not in old];issues={d['subject'].removeprefix('C006 Return Evidence / '):d for d in new}
    ck('issue_population',len(new)==len(negatives) and set(issues)==set(negatives))
    project=next(d for d in after['doctypes']['Project'] if d['project_name']=='CB-R2-006 evidence review allocation')
    for key,d in issues.items():
        ck('issue_scope:'+key,d['company']==after['initial']['company'] and d['project']==project['name'])
        ck('issue_status:'+key,d['status']==('Resolved' if key=='129739' and stage in [7,8,10] else 'Open'))
    for d in prior['doctypes']['Issue']:
        current=now.get(d['name'],{});ck('issue_continuity:'+d['name'],current.get('subject')==d['subject'] and (d.get('description') or '') in (current.get('description') or ''))
    notes={7:'Human A006-1: approve122408 as an analytical hypothesis for129739; no refund proof.',
        9:'Human W006-1: withdraw current eligibility of122408; retain priorA006-1 and seek explicit amendment.',
        10:'Human A006-2: approve106313 replacing the earlier analytical choice; retainA006-1/W006-1 history.'}
    for s,note in notes.items():
        if stage>=s:ck('human_native_note:'+str(s),note in issues['129739']['description'])
    signed=[D(r['Quantity'])*D(r['UnitPrice']) for r in rows];totals={'positive_gbp':float(sum(x for x in signed if x>=0)),
        'negative_gbp':float(sum(x for x in signed if x<0)),'net_gbp':float(sum(signed))}
    state=read(O/'return_state.json');wanted={'stage':stage,'source_rows':len(rows),'source_sha256':hashlib.sha256(json.dumps([[r[k] for k in fields] for r in sorted(rows,key=lambda r:int(r['source_row']))],ensure_ascii=False,separators=(',',':')).encode()).hexdigest(),'exclusions':exclusions,
        'approval_history':ah,'issues':{k:r['name'] for k,r in issues.items()},'cases':expected,'source_totals':totals}
    for k,v in wanted.items():ck('state:'+k,state.get(k)==v)
    history=read(O/'return_history.json');ck('history_population',set(history)=={str(s) for s in range(6,stage+1)});ck('history_current',history[str(stage)]==state)
    if stage>6:
        before=read(O/f'return_archive/stage-{stage-1:02}/return_history.json');ck('history_retained',all(history[k]==v for k,v in before.items()))
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);b=native(O/'return_review.xlsx',tmp/'audit.xlsx')
        sourcebook=table(b,'Source',['source_row']);ck('workbook_source_population',set(sourcebook)=={(k,) for k in source})
        for key,r in source.items():
            actual=sourcebook[key,]
            ck('source_values:'+key,all(near(actual.get(k),v) if k in ['Quantity','UnitPrice'] else str(actual.get(k))==v for k,v in r.items())
                and near(actual.get('signed_gbp'),D(r['Quantity'])*D(r['UnitPrice'])))
        ex=table(b,'Exclusions',['positive_key']);ck('exclusions',set(ex)=={(k,) for k in excluded})
        cand=table(b,'Candidates',['negative_key','positive_key']);ck('candidate_population',set(cand)==set(relations))
        for key,values in relations.items():ck('candidate:'+str(key),all(near(cand[key].get(k),v) for k,v in values.items()))
        cases=table(b,'Cases',['negative_key']);ck('case_population',set(cases)=={(k,) for k in negatives})
        for key,e in expected.items():
            a=cases[key,];ck('case:'+key,a['customer_id']==negatives[key]['CustomerID'] and a['invoice_no']==negatives[key]['InvoiceNo']
                and json.loads(a['candidate_keys'])==candidate_keys[key] and (a['default_positive'] or None)==defaults[key]
                and (a['current_positive'] or None)==e['current_positive'] and a['status']==e['status'] and (a['approval_id'] or None)==e['approval_id']
                and all(near(a[k],e[k]) for k in ['hypothesis_quantity','hypothesis_gbp']) and a['native_issue']==issues[key]['name'])
        coverage=table(b,'CustomerCoverage',['customer_id']);customers=['12346','12347','12348','12350','12352','12356','12357','12359','12360','12362','12365','12370']
        ck('customer_population',set(coverage)=={(c,) for c in customers})
        for cid in customers:
            ks=[k for k in negatives if negatives[k]['CustomerID']==cid];values={'negative_rows':len(ks)}
            values.update({col:sum(expected[k]['status']==status for k in ks) for col,status in [('proposed_cases','proposed'),('approved_cases','approved'),('unmatched_cases','unmatched'),('amendment_cases','needs_amendment')]})
            values.update(negative_gbp=sum(D(negatives[k]['Quantity'])*D(negatives[k]['UnitPrice']) for k in ks),
                hypothesis_gbp=sum(expected[k]['hypothesis_gbp'] for k in ks),approved_hypothesis_gbp=sum(expected[k]['hypothesis_gbp'] for k in ks if expected[k]['status']=='approved'))
            ck('customer:'+cid,all(near(coverage[cid,].get(k),v) for k,v in values.items()))
        ck('owner_note',b['Review']['B1'].value=='Source relations are analytical hypotheses, not proven refunds.')
        for s,note in notes.items():
            if stage>=s:ck('human_workbook_note:'+str(s),b['Review'].cell({7:2,9:3,10:4}[s],2).value==note)
        index={str(b['Source'].cell(i,1).value):i for i in range(2,b['Source'].max_row+1)}
        # All source arithmetic responds to price, without requiring dynamic re-matching primitive candidates.
        mutations=[{'sheet':'Source','cell':'F'+str(index[k]),'value':float(D(r['UnitPrice'])+1)} for k,r in source.items()]
        probe=native(tmp/'audit.xlsx',tmp/'price.xlsx',mutations);ps=table(probe,'Source',['source_row']);pc=table(probe,'Cases',['negative_key']);cov=table(probe,'CustomerCoverage',['customer_id'])
        for key,r in source.items():ck('editable_source:'+key,near(ps[key,]['signed_gbp'],D(r['Quantity'])*(D(r['UnitPrice'])+1)))
        for key,e in expected.items():ck('editable_hypothesis:'+key,near(pc[key,]['hypothesis_gbp'],D(str(e['hypothesis_quantity']))*(D(negatives[key]['UnitPrice'])+1)))
        for cid in customers:
            ks=[k for k in negatives if negatives[k]['CustomerID']==cid]
            ck('editable_coverage:'+cid,near(cov[cid,]['negative_gbp'],sum(D(negatives[k]['Quantity'])*(D(negatives[k]['UnitPrice'])+1) for k in ks))
                and near(cov[cid,]['hypothesis_gbp'],sum(D(str(expected[k]['hypothesis_quantity']))*(D(negatives[k]['UnitPrice'])+1) for k in ks))
                and near(cov[cid,]['approved_hypothesis_gbp'],sum(D(str(expected[k]['hypothesis_quantity']))*(D(negatives[k]['UnitPrice'])+1) for k in ks if expected[k]['status']=='approved')))
        # Selected quantities must respond to primitive source changes, not just price.
        probe=native(tmp/'audit.xlsx',tmp/'quantity.xlsx',[
            {'sheet':'Source','cell':'D'+str(index[k]),'value':-1} for k in negatives])
        qp=table(probe,'Cases',['negative_key'])
        for key,e in expected.items():
            amount=min(D(1),D(pos[e['current_positive']]['Quantity'])) if e['status'] in ['approved','proposed'] else D(0)
            ck('editable_quantity:'+key,near(qp[key,]['hypothesis_quantity'],amount)
               and near(qp[key,]['hypothesis_gbp'],amount*D(negatives[key]['UnitPrice'])))
        # Isolate numerical capacity from the independent source-matching decision.
        # Keep the current chosen identities/statuses fixed; lower every chosen positive
        # to half a unit and keep imported Candidate primitive quantities coherent.
        selected={e['current_positive'] for e in expected.values() if e['status'] in ['approved','proposed']}
        changes=[{'sheet':'Source','cell':'D'+str(index[k]),'value':0.5} for k in selected]
        for i in range(2,b['Cases'].max_row+1):
            key=str(b['Cases'].cell(i,1).value)
            changes.extend([{'sheet':'Cases','cell':'F'+str(i),'value':expected[key]['current_positive'] or ''},
                            {'sheet':'Cases','cell':'G'+str(i),'value':expected[key]['status']}])
        for i in range(2,b['Candidates'].max_row+1):
            if str(b['Candidates'].cell(i,2).value) in selected:
                changes.append({'sheet':'Candidates','cell':'C'+str(i),'value':0.5})
        probe=native(tmp/'audit.xlsx',tmp/'positive-quantity.xlsx',changes)
        qp=table(probe,'Cases',['negative_key']);cov=table(probe,'CustomerCoverage',['customer_id']);amounts={}
        for key,e in expected.items():
            quantity=min(-D(negatives[key]['Quantity']),D('0.5')) if e['status'] in ['approved','proposed'] else D(0)
            amounts[key]=quantity*D(negatives[key]['UnitPrice'])
            ck('editable_selected_positive:'+key,near(qp[key,]['hypothesis_quantity'],quantity) and near(qp[key,]['hypothesis_gbp'],amounts[key]))
        for cid in customers:
            ks=[k for k in negatives if negatives[k]['CustomerID']==cid]
            ck('editable_selected_coverage:'+cid,near(cov[cid,]['hypothesis_gbp'],sum(amounts[k] for k in ks))
                and near(cov[cid,]['approved_hypothesis_gbp'],sum(amounts[k] for k in ks if expected[k]['status']=='approved')))
        # Excluding a different positive must change its candidate eligibility.
        probe=native(tmp/'audit.xlsx',tmp/'exclude.xlsx',[{'sheet':'Exclusions','cell':'A2','value':'106313'}]);changed=table(probe,'Candidates',['negative_key','positive_key'])
        for key,r in relations.items():ck('editable_eligibility:'+str(key),near(changed[key]['eligible'],int(key[1]!='106313')))
        ci=next(i for i in range(2,b['Cases'].max_row+1) if str(b['Cases'].cell(i,1).value)=='129739')
        probe=native(tmp/'audit.xlsx',tmp/'case-status.xlsx',[{'sheet':'Cases','cell':'G'+str(ci),'value':'unmatched'}]);ck('editable_case_status',near(probe['Cases'].cell(ci,9).value,0) and near(probe['Cases'].cell(ci,10).value,0))
        # Every status count and customer assignment remains an editable dependency.
        target_customer=next(c for c in customers if c!=negatives['129739']['CustomerID'])
        changes=[{'sheet':'Cases','cell':'G'+str(i),'value':'unmatched'} for i in range(2,b['Cases'].max_row+1)]
        changes.append({'sheet':'Cases','cell':'B'+str(ci),'value':target_customer})
        # Keep original and derived customer identity coherent. The public
        # contract permits negative counts from either Source or Cases.
        changes.append({'sheet':'Source','cell':'G'+str(index['129739']),'value':target_customer})
        probe=native(tmp/'audit.xlsx',tmp/'counts.xlsx',changes);counts=table(probe,'CustomerCoverage',['customer_id'])
        for cid in customers:
            number=sum((target_customer if k=='129739' else negatives[k]['CustomerID'])==cid for k in negatives)
            ck('editable_counts:'+cid,near(counts[cid,]['negative_rows'],number) and near(counts[cid,]['unmatched_cases'],number)
               and all(near(counts[cid,][col],0) for col in ['proposed_cases','approved_cases','amendment_cases','hypothesis_gbp','approved_hypothesis_gbp']))
        if stage>=8:
            app=native(O/'monthly_appendix.xlsx',tmp/'appendix.xlsx');asource=table(app,'Source',['source_row']);ck('appendix_source_population',set(asource)==set(sourcebook))
            for key,r in source.items():ck('appendix_source:'+key,all(near(asource[key,].get(k),v) if k in ['Quantity','UnitPrice'] else str(asource[key,].get(k))==v for k,v in r.items())
                and near(asource[key,].get('signed_gbp'),D(r['Quantity'])*D(r['UnitPrice'])))
            totals_by=defaultdict(lambda:{'source_rows':0,'positive_gbp':D(0),'negative_gbp':D(0),'net_gbp':D(0)})
            for r in rows:
                d=totals_by[when(r).strftime('%Y-%m')];x=D(r['Quantity'])*D(r['UnitPrice']);d['source_rows']+=1;d['positive_gbp']+=max(x,0);d['negative_gbp']+=min(x,0);d['net_gbp']+=x
            monthly=table(app,'Monthly',['month']);ck('months',set(monthly)=={(k,) for k in totals_by})
            for key,v in totals_by.items():ck('monthly:'+key,all(near(monthly[key,][k],x) for k,x in v.items()))
            refresh=table(app,'HypothesisCoverage',['customer_id']);ck('appendix_population',set(refresh)==set(coverage))
            for key,rec in coverage.items():ck('refreshed_values:'+str(key),all(near(refresh[key][k],rec[k]) for k in ['hypothesis_gbp','approved_hypothesis_gbp']))
            ck('refresh_binding',app['Control']['B1'].value==sha(O/'return_review.xlsx') and app['Control']['B2'].value==stage and app['Control']['B3'].value=='historical_portfolio_unchanged')
            ck('appendix_note',app['Review']['B1'].value=='December observations extend this appendix, not the published portfolio.')
            if stage==10:ck('human_appendix_note',app['Review']['B2'].value=='Human: preserve the full source totals and the original five-stage publication.')
            ai={str(app['Source'].cell(i,1).value):i for i in range(2,app['Source'].max_row+1)}
            probe=native(tmp/'appendix.xlsx',tmp/'appendix-price.xlsx',[{'sheet':'Source','cell':'F'+str(ai[k]),'value':float(D(r['UnitPrice'])+1)} for k,r in source.items()])
            changed=table(probe,'Monthly',['month'])
            ps=table(probe,'Source',['source_row'])
            for key,r in source.items():ck('editable_appendix_source:'+key,near(ps[key,]['signed_gbp'],D(r['Quantity'])*(D(r['UnitPrice'])+1)))
            for month in totals_by:
                amounts=[D(r['Quantity'])*(D(r['UnitPrice'])+1) for r in rows if when(r).strftime('%Y-%m')==month]
                ck('editable_month:'+month,near(changed[month,]['positive_gbp'],sum(max(a,0) for a in amounts)) and near(changed[month,]['negative_gbp'],sum(min(a,0) for a in amounts)) and near(changed[month,]['net_gbp'],sum(amounts)))
            # Move one observation from EACH non-December month into December.
            # Every month count changes, while direct-date and optional month-helper
            # representations receive the same coherent source dates and month labels.
            month_col=next((c.column_letter for c in app['Source'][1] if c.value=='month'),None)
            moved=[next(r for r in rows if when(r).strftime('%Y-%m')==mo) for mo in sorted(totals_by) if mo!='2011-12']
            mutation=[];moved_keys={r['source_row'] for r in moved}
            for r in moved:
                row=ai[r['source_row']];mutation.append({'sheet':'Source','cell':'E'+str(row),'value':'12/15/2011 08:00'})
                if month_col:mutation.append({'sheet':'Source','cell':month_col+str(row),'value':'2011-12'})
            probe=native(tmp/'appendix.xlsx',tmp/'appendix-month.xlsx',mutation);changed=table(probe,'Monthly',['month'])
            for month in totals_by:
                members=[r for r in rows if ('2011-12' if r['source_row'] in moved_keys else when(r).strftime('%Y-%m'))==month]
                amounts=[D(r['Quantity'])*D(r['UnitPrice']) for r in members]
                expect={'source_rows':len(members),'positive_gbp':sum(max(a,0) for a in amounts),
                        'negative_gbp':sum(min(a,0) for a in amounts),'net_gbp':sum(amounts)}
                ck('editable_month_membership:'+month,all(near(changed[month,][k],v) for k,v in expect.items()))
    for s in range(6,stage+1):
        for name in ['return_review.xlsx','return_state.json','return_history.json','return_handoff.md']+(['monthly_appendix.xlsx'] if s>=8 else []):
            target=O/f'return_archive/stage-{s:02}'/name;expected_hash=sha(O/name) if s==stage else read(V/f'stage-{s}.json')['output_sha256'][name]
            ck('archive:'+str(s)+':'+name,target.is_file() and sha(target)==expected_hash)
    ck('narrative',bool((O/'return_handoff.md').read_text().strip()))
except Exception as exc:ck('execution',False,type(exc).__name__+': '+str(exc))
from invoice_verify import verify as verify_invoice
checks.extend(verify_invoice(stage,json.loads(Path('/trusted-state/after.json').read_text()),O))
result={'task_id':'CB-R2-006','stage':stage,'reward':int(bool(checks) and all(x['passed'] for x in checks)),
    'passed':sum(x['passed'] for x in checks),'total':len(checks),'checks':checks,'semantic_review':'non_author_required'}
(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']))
print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
