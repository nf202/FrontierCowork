"""Independent reference comparison and package checks; no model/native runs."""
import hashlib, json, shutil, subprocess, sys, tempfile
from decimal import Decimal
from pathlib import Path
from portable_reference import derive, calculate

R=Path.cwd();O=Path(__file__).resolve().parent
T=R/'bench/business-real50-v2/construction/candidates/standard-v2-mapping020-v3/CB-R2-020'
checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ck(name,value,detail=None):checks.append(dict(name=name,passed=bool(value),detail=detail))
def equal(a,b):
    if isinstance(a,(float,int)) and isinstance(b,(float,int)):
        return abs(Decimal(str(a))-Decimal(str(b)))<Decimal('0.000001')
    return a==b or a in ['',None] and b in ['',None]
reference=derive(T)
(O/'expected-public-only.json').write_text(json.dumps(reference,ensure_ascii=False,indent=2)+'\n')
for stage in reference['stages']:
    n=stage['stage'];spec=json.loads((T/f'steps/stage-{n:02d}/tests/spec.json').read_text())
    scope=json.loads((T/f'steps/stage-{n:02d}/tests/scope_spec.json').read_text())
    ck(f'{n}:table_set',set(stage['tables'])==set(spec['tables']))
    for sheet,rows in stage['tables'].items():
        ck(f'{n}:keys:{sheet}',set(rows)==set(spec['tables'][sheet]))
        skipped=set(spec.get('native_link_columns',{}).get(sheet,[]))
        for key,row in rows.items():
            expected=spec['tables'][sheet].get(key,[])
            ck(f'{n}:{sheet}:{key}',len(expected)==len(row) and all(equal(v,expected[c-1]) for c,v in enumerate(row,1) if c not in skipped and c<len(row)))
    groups=lambda d:{k:sorted([(x['key'],x['cost_centre'],Decimal(str(x['amount']))) for x in v]) for k,v in d.items()}
    ck(f'{n}:native_allocation_population',groups(stage['native_groups'])==groups(spec['native_groups']))
    extension=spec['mapping_extension']
    ck(f'{n}:coverage',stage['coverage']==extension['coverage'])
    ck(f'{n}:audit',stage['audit']==sorted(extension['audit'],key=lambda x:x['record_id']))
    ck(f'{n}:identity',stage['request_id']==extension['request_id']==scope['request_id'] and stage['as_of']==extension['as_of']==scope['as_of'])
    ck(f'{n}:unresolved_composites',stage['unresolved_composites']==sorted(extension['unresolved_composites']))
    ck(f'{n}:scope_keys',set(stage['decisions'])==set(scope['decisions']))
    for key,decision in stage['decisions'].items():
        expected=scope['decisions'][key]
        ck(f'{n}:decision:{key}',decision['action']==expected['action'] and set(expected['required_basis'])<=set(decision['basis']))
    for i,probe in enumerate(spec['probes']):
        edits={m['key']:m['value'] for m in probe['mutations']}
        ck(f'{n}:probe_input_scope:{i}',all(m['sheet']=='Lines' and m['column']==8 for m in probe['mutations']))
        ctx=stage['public_authority_inputs']
        edited=calculate(stage['rows'],ctx['request'],ctx['governance'],ctx['register'],edits)
        mismatches=[c for c in probe['checks'] if not equal(edited['tables'][c['sheet']][c['key']][c['column']-1],c['value'])]
        ck(f'{n}:probe_independent_values:{i}',not mismatches,mismatches[:3])
    ck(f'{n}:distinct_month_probe_coverage',
       {next(r['source_month'] for r in stage['rows'] if r['source_id']+':'+r['source_record']==p['mutations'][0]['key']) for p in spec['probes'][1:]} == {r['source_month'] for r in stage['rows']})
    # No future approvals or proposals in current stage's own public documents before arrival.
    text='\n'.join(p.read_text() for p in (T/f'steps/stage-{n:02d}/workdir').glob('*.json'))
    ck(f'{n}:future_authority_absent',n==6 or all(s not in text for s in ['"C001"','"C002"','"D-LABEL-TEMP"']))
    ck(f'{n}:future_proposal_absent',n>=5 or 'NORMALIZE-05' not in text)
for name in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','task.json','task.toml']:
    ck('SOP:'+name,(T/name).is_file())
ck('SOP:private_reference',(T/'private/reference').is_dir())
with tempfile.TemporaryDirectory(prefix='020-public-',dir='/tmp') as tmp:
    tmp=Path(tmp).resolve();task=tmp/'task';cwd=tmp/'elsewhere';cwd.mkdir()
    for rel in reference['input_sha256']:
        dest=task/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(T/rel,dest)
    shutil.copy2(O/'portable_reference.py',tmp/'reference.py')
    proc=subprocess.run([sys.executable,'-I',str(tmp/'reference.py'),'--task',str(task),'--output',str(tmp/'output.json')],cwd=cwd,capture_output=True,text=True)
    ck('shallow_public_only_exit',proc.returncode==0,proc.stderr)
    ck('shallow_reference_equal',(tmp/'output.json').exists() and json.loads((tmp/'output.json').read_text())==reference)
    ck('no_private_inputs',all(not {'private','tests','solution'}&set(p.relative_to(task).parts) for p in task.rglob('*')))
undelivered=derive(T,False)['stages'][-1]
report=dict(status='passed' if all(c['passed'] for c in checks) else 'needs_fix',check_count=len(checks),checks=checks,
    candidate=str(T.relative_to(R)),candidate_binding={str(p.relative_to(T)):sha(p) for p in T.rglob('*') if p.is_file() and '__pycache__' not in p.parts},
    public_reference_sha256=sha(O/'expected-public-only.json'),portable_reference_sha256=sha(O/'portable_reference.py'),
    public_inputs=len(reference['input_sha256']),
    valid_reply_branch=[dict(stage=s['stage'],rows=len(s['rows']),relations=len(s['tables']['Mappings']),authorized_groups=len(s['native_groups']),period_relations=len(s['tables']['ObservedVersions']),as_of=s['as_of']) for s in reference['stages']],
    undelivered_branch=dict(as_of=undelivered['as_of'],authorized_groups=len(undelivered['native_groups']),unresolved_composites=undelivered['unresolved_composites'],scope='reference-only business result; no complete verifier execution'),
    model_calls=0,new_native_runs=0)
(O/'static-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(report['status'],len(checks),[c for c in checks if not c['passed']][:15])
