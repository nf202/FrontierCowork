"""Bound v2-to-v3 scorer/controller delta, without rerunning applications."""
import csv,hashlib,json
from pathlib import Path
R=Path.cwd();O=Path(__file__).resolve().parent;B=R/'bench/business-real50-v2/construction/candidates'
A=B/'standard-v2-mapping020-v2/CB-R2-020';T=B/'standard-v2-mapping020-v3/CB-R2-020'
checks=[];changes=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ck(n,v):checks.append(dict(name=n,passed=bool(v)))
for p in A.rglob('*'):
    if not p.is_file() or '__pycache__' in p.parts:continue
    rel=p.relative_to(A);same=(T/rel).exists() and sha(p)==sha(T/rel)
    if not same:changes.append(str(rel))
    if str(rel).startswith(('public/input/','environment/','solution/')) and p.suffix!='.md':ck('source_environment_author_unchanged:'+str(rel),same)
    if 'solution' in rel.parts:ck('stage_author_unchanged:'+str(rel),same)
    if 'workdir' in rel.parts and p.name not in ['deliver_authority_reply.py','stage_instruction.md']:
        ck('stage_inputs_setup_unchanged:'+str(rel),same)
for i in range(1,7):
    a=json.loads((A/f'steps/stage-{i:02}/tests/spec.json').read_text())
    b=json.loads((T/f'steps/stage-{i:02}/tests/spec.json').read_text())
    ck(f'{i}:original_business_tables',a['tables']==b['tables'] and a['native_groups']==b['native_groups'] and a['mapping_extension']==b['mapping_extension'])
    ck(f'{i}:original_probes_retained',b['probes'][:-1]==a['probes'])
    p=b['probes'][-1];keys=[m['key'] for m in p['mutations']]
    ck(f'{i}:all_rows_distinct_signed_edit',set(keys)==set(b['tables']['Lines']) and len(keys)==len(set(keys)) and len({m['value'] for m in p['mutations']})==len(keys) and all(m['value']<0 and m['sheet']=='Lines' and m['column']==8 for m in p['mutations']))
    evaluator=(T/f'steps/stage-{i:02}/tests/evaluate.py').read_text()
    ck(f'{i}:all_declared_numeric_formula_columns',all(s in evaluator for s in ["'Lines':[9,10]","'Mappings':[5,7,8]","'Disposition':[2,3,4,5]","'ObservedVersions':[7,9,10]",".data_type=='f'"]))
    ck(f'{i}:scope_script_terminal_shortcircuit',"if result.get('terminal_gate_failure'):raise SystemExit(0)" in (T/f'steps/stage-{i:02}/tests/evaluate_scope_extension.py').read_text())
old=O.parent/'independent-review-v1'
ck('same_independent_reference_bytes',sha(O/'portable_reference.py')==sha(old/'portable_reference.py'))
ck('same_independent_public_result',sha(O/'expected-public-only.json')==sha(old/'expected-public-only.json'))
source=O.parent/'source-design-independent'
reviewed=json.loads((source/'source-analysis.json').read_text())
public=json.loads((O/'expected-public-only.json').read_text())
for item in reviewed['files']:
    filename='spend-'+item['month']+'.csv'
    paths=list(T.glob('steps/*/workdir/months/'+filename))
    ck('reviewed_month_delivered:'+filename,bool(paths) and all(sha(p)==item['projection_sha256'] for p in paths))
    provenance=next(s for s in json.loads((T/'source_record.json').read_text())['sources'] if s['url']==item['url'])
    ck('reviewed_original_binding:'+filename,provenance['original_sha256']==item['raw_sha256'] and provenance['projection_sha256']==item['projection_sha256'])
ck('original73_preserved',sha(T/'public/input/spend.csv')==reviewed['source_binding']['legacy_spend.csv'])
rows=list(csv.DictReader((source/'proposed-selection.csv').open()))
key=lambda r:r['source_id']+':'+r['source_record']
ck('all223_match_source_review',sorted(rows,key=key)==sorted(public['stages'][-1]['rows'],key=key))
report=dict(status='passed' if all(c['passed'] for c in checks) else 'needs_fix',check_count=len(checks),checks=checks,
    changed_files=changes,scope='v2 original business/public data/environment/author execution retained; controller accepts equivalent key encoding and specifies terminal failure; scorer adds formula and all-row signed probes. Native positive evidence inherited, not a new v3 ERP run.',
    model_calls=0,new_native_runs=0)
(O/'delta-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(report['status'],len(checks),'changed',len(changes),[c for c in checks if not c['passed']][:10])
