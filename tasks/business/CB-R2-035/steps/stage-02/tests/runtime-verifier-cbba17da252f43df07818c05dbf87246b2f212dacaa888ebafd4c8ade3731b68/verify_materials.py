"""Machine structure/evidence gate; narrative correctness requires independent review."""
import json
from pathlib import Path
L=Path('/logs/verifier');r=json.loads((L/'evaluation.json').read_text());spec=json.loads(Path('/tests/material_expected.json').read_text())
INPUT=Path('/workspace/input')
def ck(k,v):r['checks'].append({'id':'material_'+k,'passed':bool(v)})
def rel(v):
    # Public contract: paths are relative to /workspace/input; input/ and /workspace/input/ prefixes are equivalent.
    if not isinstance(v,str):return v
    for prefix in ('/workspace/input/','input/','./'):
        if v.startswith(prefix):return v[len(prefix):]
    return v
def existing_input(v):
    if not isinstance(v,str) or not v or v.startswith('/') or '..' in Path(v).parts:return False
    p=INPUT/v
    try:return p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(INPUT.resolve())
    except OSError:return False
try:
    x=json.loads(Path('/workspace/output/material_resolution.json').read_text())
    for key in ['as_of','work_product','purpose','governing_policy','policy_file','source_scope','unresolved_action']:ck(key,(rel(x.get(key)) if key=='policy_file' else x.get(key))==spec[key])
    refs=x.get('evidence_files',[])
    ck('evidence_type',isinstance(refs,list) and all(isinstance(v,str) for v in refs))
    if isinstance(refs,list):
        norm=[rel(v) for v in refs]
        ck('evidence_basis',set(spec['required_evidence']).issubset(set(norm)))
        ck("valid_citations",all(existing_input(v) for v in norm))
    ck('explanation',isinstance(x.get('explanation'),str) and bool(x['explanation'].strip()))
except Exception as e:ck('execution',False);r['checks'][-1]['detail']=str(e)
r['strict_pass']=all(x['passed'] for x in r['checks']);(L/'evaluation.json').write_text(json.dumps(r,indent=2));(L/'reward.txt').write_text(str(int(r['strict_pass'])))
print(json.dumps({'strict_pass':r['strict_pass'],'failed':[x['id'] for x in r['checks'] if not x['passed']]}))
