"""Current delivery, trusted question, native Task and Calc causal checks."""
import csv
import hashlib
import json
import tempfile
from pathlib import Path
from openpyxl import load_workbook
from liquidity_reference import derive, LEDGER, DAILY, DECISION
from commitment_bridge import canonical, valid_question


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def table(sheet):
    vals=list(sheet.values)
    head=[str(x) if x is not None else '' for x in vals[0]]
    if len(set(x for x in head if x)) != len([x for x in head if x]):
        raise ValueError('duplicate_header:'+sheet.title)
    return [dict(zip(head,r)) for r in vals[1:] if any(v is not None for v in r)]


def same(a,b):
    if isinstance(b,(float,int)):
        try:
            return abs(float(a)-b) <= max(1e-7,abs(b)*1e-10)
        except (TypeError,ValueError):
            return False
    return a==b


def check_rows(name, actual, expected, keys, ck):
    def key(r):
        return tuple(float(r[k]) if k=='nominal' else r[k] for k in keys)
    seen={key(r):r for r in actual};want={key(r):r for r in expected}
    ck(name+':membership',len(actual)==len(seen)==len(expected) and set(seen)==set(want))
    for k,r in want.items():
        for col,val in r.items():
            ck(name+':'+str(k)+':'+col,same(seen.get(k,{}).get(col),val))


def verify(T,O,V,stage,expected_risk,after,ck,recalc,risk_derive,data,method):
    ledger=list(csv.DictReader((T/'commitments.csv').open()))
    cfg=json.loads((T/'commitment-config.json').read_text());answer=cfg['answer'];digest=sha(T/'commitments.csv')
    receipt=json.loads((O/'commitment_answer.json').read_text())
    trusted=after.get('commitment_bridge',{});tr=trusted.get('receipt')
    ck('commitment:trusted_receipt',isinstance(tr,dict) and tr==receipt)
    ck('commitment:epoch',receipt.get('epoch')==after.get('commitment_epoch'))
    ck('commitment:ledger_digest',receipt.get('ledger_sha256')==digest==cfg['ledger_sha256'])
    ck('commitment:prior_stage_binding',receipt.get('stage12_sha256')==sha(V/'stage-12.json'))
    ck('commitment:scope_answer',receipt.get('answer')==answer)
    ck('commitment:valid_question',valid_question(receipt.get('question'),digest))
    check_receipt=dict(receipt);rid=check_receipt.pop('receipt_id',None)
    ck('commitment:receipt_id',rid==hashlib.sha256(canonical(check_receipt)).hexdigest())
    events=trusted.get('events',[]);accepted=[e for e in events if e.get('accepted')]
    ck('commitment:question_before_answer',bool(accepted) and accepted[0].get('seq')==receipt.get('accepted_seq')
       and accepted[0].get('request')==receipt.get('question') and accepted[0].get('epoch')==receipt.get('epoch'))
    if stage==14:
        prev=json.loads((V/'stage-13.json').read_text())
        ck('commitment:stage13_receipt_preserved',prev.get('commitment_bridge',{}).get('receipt')==receipt)
    ck('commitment:delivered_ledger_bytes',sha(O/'commitments.csv')==digest)
    def values(er,led):
        return derive(led,list(er['Bands'].values()),answer,list(er.get('Decision',{}).values()))
    rows,dec=values(expected_risk,ledger)
    def check_book(book,er,led,prefix):
        rr,dd=values(er,led)
        check_rows(prefix+'Liquidity',table(book['Liquidity']),rr,['target_date','mode','nominal'],ck)
        if stage==14:check_rows(prefix+'UseDecision',table(book['UseDecision']),dd,['mode','nominal'],ck)
    baseline=load_workbook(O/'risk.xlsx',data_only=True)
    check_rows('commitment:ledger_rows',table(baseline['Commitments']),[{**r,'amount_musd':float(r['amount_musd'])} for r in ledger],['commitment_id'],ck)
    scopes=table(baseline['CommitmentScope'])
    check_rows('commitment:scope_rows',scopes,[{'status':s,'included':v} for s,v in answer['status_included'].items()],['status'],ck)
    ck('commitment:floor',same(baseline['CommitmentScope']['C2'].value,answer['floor_musd']))
    check_book(baseline,expected_risk,ledger,'commitment:cached:')
    check_rows('commitment:csv',list(csv.DictReader((O/'liquidity.csv').open())),rows,['target_date','mode','nominal'],ck)
    if stage==14:check_rows('commitment:decision_json',json.loads((O/'use_decision.json').read_text()),dec,['mode','nominal'],ck)
    names=['commitments.csv','commitment_answer.json','liquidity.csv']+(['use_decision.json'] if stage==14 else [])
    for name in names:ck('commitment:archive:'+name,sha(O/name)==sha(O/'risk-history'/f'stage-{stage:02}'/name))
    job='diagnostics' if stage==13 else 'recommendation'
    tasks=[x for x in after['doctypes']['Task'] if x.get('subject')=='C033 Risk / '+job]
    marker='Liquidity evidence '+digest+' / '+str(rid)
    ck('commitment:native_task_citation',len(tasks)==1 and marker in (tasks[0].get('description') or ''))
    if stage==14:
        ck('commitment:native_current_decision',len(tasks)==1 and ('Current liquidity decision sha256 '+sha(O/'use_decision.json')) in (tasks[0].get('description') or ''))
    ck('commitment:handoff_citation',marker in (O/'risk_handoff.md').read_text())
    formula=load_workbook(O/'risk.xlsx',data_only=False)
    for sheet,cols in [('Commitments',['effective_key','release_key','included']),('Liquidity',DAILY[3:]),('UseDecision',DECISION[2:])]:
        if sheet=='UseDecision' and stage<14:continue
        for i,row in enumerate(table(formula[sheet]),2):
            for col in cols:ck('commitment:formula:'+sheet+':'+str(i)+':'+col,isinstance(row.get(col),str) and row[col].startswith('='))
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        check_book(recalc(O/'risk.xlsx',work/'base.xlsx'),expected_risk,ledger,'commitment:native:')
        # Positions located by semantic headers and stable IDs, not prescribed formula text.
        ls=formula['Commitments'];h={c.value:c.column_letter for c in ls[1] if c.value}
        lr={str(ls.cell(i,1).value):i for i in range(2,ls.max_row+1)}
        controls=[('amount','CMT-001','amount_musd',390000),('status','CMT-003','status','committed'),
                  ('effective','CMT-002','effective_date','2025-03-01'),('release','CMT-001','release_date','2025-03-10')]
        for name,id_,field,val in controls:
            altered=[{**r,**({field:val} if r['commitment_id']==id_ else {})} for r in ledger]
            changed=values(expected_risk,altered)[0]
            ck('commitment:intervention_changes:'+name,changed!=rows)
            result=recalc(O/'risk.xlsx',work/(name+'.xlsx'),[{'sheet':'Commitments','cell':h[field]+str(lr[id_]),'value':val}])
            check_book(result,expected_risk,altered,'commitment:dependency:'+name+':')
        dr={str(formula['Data'].cell(i,1).value):i for i in range(2,formula['Data'].max_row+1)}
        changed={d:dict(r) for d,r in data.items()};d='2025-03-27';changed[d]['closing_musd']+=123456
        result=recalc(O/'risk.xlsx',work/'treasury.xlsx',[{'sheet':'Data','cell':'B'+str(dr[d]),'value':changed[d]['closing_musd']}])
        check_book(result,risk_derive(changed,method,stage),ledger,'commitment:dependency:treasury:')
        # A zero-ledger counterfactual must recover the unencumbered screen.
        zero=[{**r,'amount_musd':0} for r in ledger]
        muts=[{'sheet':'Commitments','cell':h['amount_musd']+str(lr[r['commitment_id']]),'value':0} for r in ledger]
        check_book(recalc(O/'risk.xlsx',work/'zero.xlsx',muts),expected_risk,zero,'commitment:dependency:zero:')
