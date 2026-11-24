"""Reassess both complete scene components on the original sealed bytes only."""
import ast
import copy
import hashlib
import json
import pathlib
import subprocess
import sys

import numpy as np
from PIL import Image

HERE=pathlib.Path(__file__).resolve().parent
TASK=pathlib.Path('/task')
PRIVATE=HERE/'revision_evaluator'
candidate=pathlib.Path('/workspace/submission')
evidence=pathlib.Path('/logs/verifier')
evidence.mkdir(parents=True,exist_ok=True)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
try:
    baseline_path=HERE/'revision_baseline/result.json'
    receipt_path=HERE/'revision_baseline/receipt.json'
    baseline=json.loads(baseline_path.read_text())
    receipt=json.loads(receipt_path.read_text())
    assert baseline['evaluation_status']=='scored' and baseline['strict_pass'] is False
    assert len(baseline['checks'])==11
    assert {k for k,v in baseline['checks'].items() if not v}=={'r0_scene','r1_scene'}
    actual=[]
    for p in sorted(candidate.rglob('*')):
        assert not p.is_symlink(),'sealed symlink'
        if p.is_file():actual.append({'path':str(p.relative_to(candidate)),'sha256':sha(p),'bytes':p.stat().st_size})
    assert actual==receipt['files'],'candidate differs from the historical sealed bytes'
    # Compile these exact original functions; do not reimplement or weaken their checks.
    original=ast.parse((PRIVATE/'evaluate.py').read_text())
    names={'require','load','obj_signature','scene'}
    selected=[node for node in original.body if isinstance(node,ast.FunctionDef) and node.name in names]
    assert {node.name for node in selected}==names
    exec(compile(ast.Module(body=selected,type_ignores=[]),'unchanged-original-scene-functions','exec'),globals())
    result=copy.deepcopy(baseline)
    result['errors']=[e for e in result['errors'] if not e.startswith(('r0_scene:','r1_scene:'))]
    for rev in ['r0','r1']:
        name=rev+'_scene'
        try:
            result['details'][name]=scene(rev)
            result['checks'][name]=True
        except Exception as error:
            result['checks'][name]=False
            result['details'].pop(name,None)
            result['errors'].append(name+': '+str(error))
    result['strict_pass']=all(result['checks'].values())
    result['grading_revision']='empty_sequencer_r1'
    result['same_seal_reassessment']={
        'historical_raw_result_sha256':sha(baseline_path),
        'historical_seal_receipt_sha256':sha(receipt_path),
        'newly_executed_checks':['r0_scene','r1_scene'],
        'reused_original_checks':[k for k in baseline['checks'] if k not in ['r0_scene','r1_scene']],
        'reuse_basis':'Identical sealed inventory and unchanged original evaluator functions; no candidate repair or additional model attempt.'}
    save(evidence/'result.json',result)
    (evidence/'reward.txt').write_text('1.0\n' if result['strict_pass'] else '0.0\n')
    print(json.dumps(result))
except Exception as error:
    result={'task':'replacement-display24-source30','evaluation_status':'infrastructure_error',
            'strict_pass':None,'scientific_outcome':None,'error':str(error),
            'grading_revision':'empty_sequencer_r1'}
    save(evidence/'result.json',result)
    (evidence/'reward.txt').write_text('0.0\n')
    print(json.dumps(result))
    sys.exit(2)
