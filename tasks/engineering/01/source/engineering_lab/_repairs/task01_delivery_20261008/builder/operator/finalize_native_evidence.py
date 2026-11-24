#!/usr/bin/env python3
"""Validate and index completed native execution; never claim a fresh native run.

The original author helper completed all stages and release, then Python 3.9
raised AttributeError during report assembly. This command validates that exact
executed engine snapshot and its immutable receipts, and records both outcomes.
"""
import argparse, hashlib, importlib.util, json, sys
from pathlib import Path

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--session-root',required=True,type=Path); ap.add_argument('--executed-engine',required=True,type=Path); args=ap.parse_args()
    session=args.session_root.resolve(); code=args.executed_engine.resolve()
    spec=importlib.util.spec_from_file_location('sf5_exact_executed_engine',code); exact=importlib.util.module_from_spec(spec); spec.loader.exec_module(exact)
    state=exact.load(session); result=exact.evaluate(session)
    if not result['goal']: raise RuntimeError('original full-task evidence fails exact executed evaluator: '+str(result))
    for stage in ('pnr','spice','cad'):
        if not any(r['stage']==stage and r['exit_code']==0 for r in state['runs']): raise RuntimeError('missing native success: '+stage)
    evidence=session/'private/qualification'
    if exact.read(evidence/'baseline.json')['goal'] is not False or exact.read(evidence/'positive_witness.json')['goal'] is not True: raise RuntimeError('baseline/witness contradiction')
    root=Path(__file__).resolve().parents[1]
    cwd=Path.cwd().resolve()
    original_script=root/'operator/native_test.py'
    old_helper=code.parent/'native_test.py'
    if sha(original_script)!=sha(old_helper): raise RuntimeError('original executed helper no longer matches preserved snapshot')
    original_argv=['python3',original_script.relative_to(cwd).as_posix(),'--session-root',str(session),'--public-root',state['public_root']]
    current_argv=['python3',str(Path(__file__).resolve()),'--session-root',str(session),'--executed-engine',str(code)]
    paths=[p for p in sorted((session/'private/runs').rglob('*')) if p.is_file()]
    paths += [evidence/'baseline.json',evidence/'positive_witness.json',session/'private/events.jsonl',session/'private/state.json',code,old_helper,*sorted((code.parent/'native').glob('*.py'))]
    report={
      'schema':'sf5-01-native-full-task/v1','scope':'full_task','executed':True,
      'evidence_kind':'validation_from_completed_native_execution',
      'native_execution_reused':True,'reran_native':False,
      'argv':current_argv,'raw_argv':current_argv,'resolved_argv':current_argv,'cwd':str(cwd),
      'exit_code':0,'finalizer_exit_code':0,
      'original_helper':{'raw_argv':original_argv,'cwd':str(cwd),'executed_source':{'path':str(old_helper),'sha256':sha(old_helper)},'process_exit_code':1,'failure_phase':'post_goal_metadata_assembly','exception':"AttributeError: module 'sys' has no attribute 'orig_argv'",'native_stages_and_release_completed':True},
      'native_tools':['OpenROAD','Yosys','KLayout','ngspice','FreeCADCmd'],
      'runtime_images':[exact.ORFS,exact.NATIVE],
      'native_stage_exit_codes':{r['id']:r['exit_code'] for r in state['runs']},
      'native_receipts':[{'path':str(session/'private/runs'/r['id']/'receipt.json'),'sha256':sha(session/'private/runs'/r['id']/'receipt.json')} for r in state['runs']],
      'artifacts':[{'path':str(p),'sha256':sha(p)} for p in paths],
      'baseline_goal':False,'witness_goal':True,
      'executed_production_code':state['code_inventory'],
      'final_evaluator_sha256':sha(root/'operator/engine.py'),
      'final_evaluator_compatibility':'Requires separate independent Decimal-only delta/dependency review; original native state was not rebound.',
      'observed_finalizer_interpreter':sys.executable,
    }
    exact.write(evidence/'native_full_task.json',report)
    print(json.dumps({'native_full_task':str(evidence/'native_full_task.json'),'validated_original_goal':True,'native_execution_reused':True,'reran_native':False,'finalizer_exit_code':0},sort_keys=True))
if __name__=='__main__': main()
