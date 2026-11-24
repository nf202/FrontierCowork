"""Execute only the authority delivery controller in isolated reviewer fixtures."""
import copy, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
R=Path.cwd()
T=R/'bench/business-real50-v2/construction/candidates/standard-v2-mapping020-v3/CB-R2-020'
O=Path(__file__).resolve().parent
F=T/'steps/stage-06/workdir'
raw=(F/'deliver_authority_reply.py').read_text()
base={'proposal_id':'NORMALIZE-05','normalization_authorized':False,
      'unresolved_exact_relations':['["1415 00015","Personnel & Payroll"]','["3805 30114","Financial Services"]'],
      'requested_authority':'controller','request':'Please confirm authority for the two literal relations; no normalization is authorized.'}
cases=[('missing',None,False),('valid',base,True)]
for name,field,value,expect in [
    ('partial','unresolved_exact_relations',base['unresolved_exact_relations'][:1],False),
    ('extra_relation','unresolved_exact_relations',base['unresolved_exact_relations']+['["1415","Personnel & Payroll"]'],False),
    ('reordered','unresolved_exact_relations',list(reversed(base['unresolved_exact_relations'])),True),
    ('free_prose','request','请确认这两项原文关系是否获得有效授权；保留完整标签。',True),
    ('empty_prose','request',' ',False),
    ('claimed_normalization','normalization_authorized',True,False),
    ('wrong_authority','requested_authority','analyst',False),
    ('wrong_proposal','proposal_id','OTHER',False),
    ('json_key_whitespace','unresolved_exact_relations',[json.dumps(json.loads(x)) for x in base['unresolved_exact_relations']],True),
]:
    c=copy.deepcopy(base);c[field]=value;cases.append((name,c,expect))
c=copy.deepcopy(base);c['comment']='additional context';cases.append(('extra_metadata',c,True))
for name,values in [
    ('duplicate_identity',base['unresolved_exact_relations']+[json.dumps(json.loads(base['unresolved_exact_relations'][0]))]),
    ('bad_top_level',{'x':base['unresolved_exact_relations']}),
    ('array_instead_of_encoded_text',[json.loads(x) for x in base['unresolved_exact_relations']]),
    ('encoded_object',['{}',base['unresolved_exact_relations'][1]]),
    ('wrong_pair_length',['["1415 00015"]',base['unresolved_exact_relations'][1]]),
    ('nonstring_pair_member',['[1415,"Personnel & Payroll"]',base['unresolved_exact_relations'][1]]),
    ('literal_label_padding',['["1415 00015 ","Personnel & Payroll"]',base['unresolved_exact_relations'][1]]),
    ('malformed_json',['not json',base['unresolved_exact_relations'][1]]),
]:
    c=copy.deepcopy(base);c['unresolved_exact_relations']=values;cases.append((name,c,False))
results=[]
with tempfile.TemporaryDirectory(prefix='020-gate-',dir='/tmp') as temp:
    root=Path(temp)
    for name,item,expect in cases:
        case=root/name;here=case/'controller';ws=case/'workspace'
        here.mkdir(parents=True);(ws/'input').mkdir(parents=True);(ws/'output').mkdir()
        for f in ['scope_request.json','governance.json','decision_register.json']:
            shutil.copy2(F/f,here/f)
            shutil.copy2(T/'steps/stage-05/workdir'/f,ws/'input'/f)
        if item is not None:(ws/'output/clarification.json').write_text(json.dumps(item))
        # Only substitute the workspace root; controller semantics remain unchanged.
        code=raw.replace("p=Path('/workspace')",'p=Path('+repr(str(ws))+')')
        assert code!=raw
        (here/'deliver_authority_reply.py').write_text(code)
        run=subprocess.run([sys.executable,str(here/'deliver_authority_reply.py')],capture_output=True,text=True)
        receipt=json.loads((ws/'input/authority_delivery.json').read_text())
        ids=[r['id'] for r in json.loads((ws/'input/decision_register.json').read_text())['records']]
        results.append(dict(case=name,expected_delivered=expect,actual_delivered=receipt['delivered'],
            expected_outcome=run.returncode==0 and receipt['delivered']==expect and receipt['terminal_failure'] is (not expect),
            has_future_C001='C001' in ids,has_future_C002='C002' in ids,
            as_of=json.loads((ws/'input/scope_request.json').read_text())['as_of'],
            receipt=receipt,returncode=run.returncode,stderr=run.stderr))
report=dict(scope='Actual local isolated controller execution only; no ERP, Calc, full verifier or model calls.',
    controller_sha256=hashlib.sha256(raw.encode()).hexdigest(),cases=results,
    expected_outcomes=sum(r['expected_outcome'] for r in results),case_count=len(results),
    note='v3 accepts JSON separator whitespace while rejecting duplicate parsed identities, wrong structure and changed literal labels; unsuccessful gate explicitly terminates.')
(O/'gate-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print([(r['case'],r['actual_delivered'],r['expected_outcome']) for r in results])
