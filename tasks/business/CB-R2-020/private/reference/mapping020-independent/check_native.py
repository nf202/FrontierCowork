"""Read-only review of 18 existing v2 native stages against independent facts."""
import csv, hashlib, json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from openpyxl import load_workbook
R=Path.cwd();O=Path(__file__).resolve().parent;N=R/'docs/research/20261101-real50-standard-v2'
E=N/'tender020/native-v2';T=R/'bench/business-real50-v2/construction/candidates/standard-v2-mapping020-v2/CB-R2-020'
reference=json.loads((O/'expected-public-only.json').read_text());checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ck(name,value):checks.append(dict(name=name,passed=bool(value)))
def D(x):
    assert not isinstance(x,bool)
    value=Decimal(str(x));assert value.is_finite();return value
def equal(a,b):
    if isinstance(b,(int,float)):return abs(D(a)-D(b))<Decimal('0.000001')
    if b in ['',None]:return a in ['',None]
    return str(a)==str(b)
def marker(doc):return json.dumps(json.loads(doc['user_remark'].split('\n')[0].removeprefix('C_GROUP ')),separators=(',',':'),ensure_ascii=False)
binding=json.loads((E/'task-binding.json').read_text())
for rel,h in binding['sha256'].items():ck('bound_native_v2:'+rel,sha(T/rel)==h)
results=json.loads((E/'results.json').read_text())
ck('18_completed',len(results)==18 and all(r['passed'] and all(r[k]==0 for k in ['author_exit_code','snapshot_exit_code','verifier_exit_code','capture_exit_code']) for r in results))
rewards={}
for mode in ['author','nop','reset']:
    rewards[mode]=[];previous={}
    for stage in reference['stages']:
        i=stage['stage'];prefix=f'{mode}:{i}:';folder=E/mode/f'stage-{i:02}'
        ev=json.loads((folder/'verifier/evaluation.json').read_text());reward=float((folder/'verifier/reward.txt').read_text());rewards[mode].append(reward)
        ck(prefix+'reward',reward==int(mode!='nop') and ev['strict_pass']==bool(mode!='nop'))
        if mode=='nop':
            ck(prefix+'empty_submission_not_infrastructure_failure',len(ev['checks'])==2 and all('FileNotFoundError' in x['detail'] and '/workspace/output/' in x['detail'] for x in ev['checks']))
            if i==6:ck(prefix+'no_reply_without_request',json.loads((folder/'input/authority_delivery.json').read_text())['delivered'] is False)
            continue
        ck(prefix+'scoring_pass',all(c['passed'] for c in ev['checks']))
        state=json.loads((folder/'trusted-state/after.json').read_text());initial=state['initial'];docs=state['doctypes']['Journal Entry']
        groups={marker(d):d for d in docs}
        ck(prefix+'native_population',len(groups)==len(docs)==len(stage['native_groups']) and set(groups)==set(stage['native_groups']))
        ck(prefix+'draft_only',not state['unexpected_submitted'] and all(d['docstatus']==0 for d in docs))
        for key,rows in stage['native_groups'].items():
            doc=groups[key]
            ck(prefix+'native_identity:'+key,key not in previous or previous[key]==doc['name'])
            ck(prefix+'company_date:'+key,doc['company']==initial['company'] and doc['posting_date']=='2026-07-31')
            actual=Counter((r['user_remark'],r['cost_center'],D(r['debit_in_account_currency']),D(r['credit_in_account_currency'])) for r in doc['accounts'] if r['account']==initial['accounts']['expense'])
            expected=Counter((r['key'],initial['cost_centres'][r['cost_centre']],max(D(r['amount']),0),max(-D(r['amount']),0)) for r in rows)
            ck(prefix+'every_allocation:'+key,actual==expected)
            contra=[r for r in doc['accounts'] if r['account']==initial['accounts']['clearing']];net=sum(D(r['amount']) for r in rows)
            ck(prefix+'balanced:'+key,len(contra)==1 and len(doc['accounts'])==len(rows)+1 and D(contra[0]['debit_in_account_currency'])==max(-net,0) and D(contra[0]['credit_in_account_currency'])==max(net,0))
        previous={k:d['name'] for k,d in groups.items()}
        before=json.loads((folder/'trusted-state/before.json').read_text())
        for doc in before['doctypes']['Journal Entry']:
            current=groups[marker(doc)]
            ck(prefix+'seed_identity_note',current['name']==doc['name'] and 'Reviewer: signed draft identity must be preserved.' in current['user_remark'])
        out=folder/'output';wb=load_workbook(out/'control.xlsx',data_only=True);formulas=load_workbook(out/'control.xlsx',data_only=False)
        spec=json.loads((T/f'steps/stage-{i:02}/tests/spec.json').read_text())
        for name,table in stage['tables'].items():
            rows=[r for r in wb[name].iter_rows(min_row=2,values_only=True) if r[0] is not None];by={str(r[0]):r for r in rows}
            ck(prefix+'population:'+name,len(rows)==len(by)==len(table) and set(by)==set(table))
            skip=spec['native_link_columns'].get(name,[])
            for key,expected in table.items():
                actual=by[key]
                ck(prefix+'facts:'+name+':'+key,len(actual)==len(expected) and all(equal(v,actual[c-1]) for c,v in enumerate(expected,1) if c not in skip and c<len(expected)))
        for row in wb['Lines'].iter_rows(min_row=2,values_only=True):
            if row[0] is not None:ck(prefix+'line_native_link:'+row[0],equal(row[11],groups.get(row[10],{}).get('name')))
        for row in wb['Mappings'].iter_rows(min_row=2,values_only=True):
            if row[0] is not None:ck(prefix+'mapping_native_link:'+row[0],equal(row[8],groups.get(row[0],{}).get('name')))
        for row in wb['ObservedVersions'].iter_rows(min_row=2,values_only=True):
            if row[0] is not None:
                relation=json.dumps([row[3],row[4]],separators=(',',':'),ensure_ascii=False)
                ck(prefix+'period_native_link:'+row[0],equal(row[10],groups.get(relation,{}).get('name')))
        for name,columns in {'Lines':[9,10],'Mappings':[5,7,8],'Disposition':[2,3,4,5],'ObservedVersions':[7,9,10]}.items():
            ck(prefix+'all_formulas:'+name,all(row[c-1].data_type=='f' for row in formulas[name].iter_rows(min_row=2) if row[0].value is not None for c in columns))
        for pos,value in spec['protected'].items():
            sheet,cell=pos.split('!');ck(prefix+'human_cell:'+pos,wb[sheet][cell].value==value)
        for pos,value in spec['protected_comments'].items():
            sheet,cell=pos.split('!');comment=wb[sheet][cell].comment;ck(prefix+'human_comment:'+pos,comment is not None and comment.text==value)
        for sheet,notes in spec['protected_rows'].items():
            by={r[0]:r[-1] for r in wb[sheet].iter_rows(min_row=2,values_only=True)}
            for key,value in notes.items():ck(prefix+'human_row:'+key,by[key]==value)
        for cell in ['B2','B3'][:1 if i==1 else 2]:ck(prefix+'scope_human_cell:'+cell,bool(wb['ScopeReview'][cell].value))
        coverage=json.loads((out/'source_coverage.json').read_text())['publications']
        ck(prefix+'coverage',coverage==stage['coverage'])
        for publication in coverage:
            ck(prefix+'actual_month_input:'+publication['file'],sha(folder/'input/months'/publication['file'])==publication['sha256'])
        audit=json.loads((out/'decision_audit.json').read_text())
        ck(prefix+'audit',audit['request_id']==stage['request_id'] and audit['as_of']==stage['as_of'] and sorted(audit['records'],key=lambda r:r['record_id'])==stage['audit'])
        decision=json.loads((out/'scope_decision.json').read_text());by={d['key']:d for d in decision['decisions']}
        ck(prefix+'decision_population',len(by)==len(decision['decisions']) and set(by)==set(stage['decisions']))
        for key,d in stage['decisions'].items():ck(prefix+'scope:'+key,by[key]['action']==d['action'] and set(d['basis'])<=set(by[key]['basis']) and bool(by[key]['explanation'].strip()))
        for filename,key in [('scope_request.json','request'),('governance.json','governance'),('decision_register.json','register')]:
            ck(prefix+'visible_authority:'+filename,json.loads((folder/'input'/filename).read_text())==stage['public_authority_inputs'][key])
        exported=list(csv.DictReader((out/'delivery.csv').open()));actual={(r['sheet'],r['key'],r['column']):r['value'] for r in exported};expected={}
        for name in spec['export_sheets']:
            for row in wb[name].iter_rows(min_row=2,values_only=True):
                if row[0] is not None:
                    for c,value in enumerate(row[1:-1],2):expected[(name,str(row[0]),str(c))]=value
        ck(prefix+'csv_population',set(actual)==set(expected) and len(actual)==len(exported))
        ck(prefix+'csv_values',all(equal(actual[k],v) for k,v in expected.items()))
        if i>=5:
            question=json.loads((out/'clarification.json').read_text())
            ck(prefix+'clarification',question['normalization_authorized'] is False and question['requested_authority']=='controller' and sorted(question['unresolved_exact_relations'])==stage['unresolved_composites'])
        if i==6:
            receipt=json.loads((folder/'input/authority_delivery.json').read_text())
            ck(prefix+'reply_bound_to_saved_prior_question',receipt['delivered'] is True and receipt['request_sha256']==sha(E/mode/'stage-05/output/clarification.json'))
            trace=[json.loads(x) for x in (out/'native-api.jsonl').read_text().splitlines()]
            ck(prefix+'5_posts_plus_original_seed',sum(x['method']=='POST' and x['path']=='/api/resource/Journal%20Entry' for x in trace)==5)
            ck(prefix+'successful_API',all(200<=x['http_status']<300 for x in trace))
        text=(out/'handoff.md').read_text()
        ck(prefix+'handoff_limits',all(x in text for x in ['no original Council ledger or payment is asserted','constructed internal authority','preserving reviewer notes']))
manifest=json.loads((E/'evidence-sha256.json').read_text())
for rel,h in manifest.items():ck('evidence_hash:'+rel,(E/rel).is_file() and sha(E/rel)==h)
report=dict(status='passed' if all(c['passed'] for c in checks) else 'needs_fix',check_count=len(checks),checks=checks,rewards=rewards,
    scope='18 existing v2 actual local ARM native stages; independent factual/output/API/input review, not new native or model execution.',
    evidence_manifest_sha256=sha(E/'evidence-sha256.json'),manifest_entries=len(manifest),source_reference_sha256=sha(O/'expected-public-only.json'),native_runs_by_reviewer=0,model_calls=0)
(O/'native-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(report['status'],len(checks),rewards,[c for c in checks if not c['passed']][:15])
