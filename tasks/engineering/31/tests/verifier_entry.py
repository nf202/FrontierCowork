#!/usr/bin/env python3
"""Private Harbor adapter. State must be installed by the operator after issuance.

No participant result is trusted. The exact copied independent evaluator runs
again. Missing operator state always emits a failed finite binary result.
"""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parent

def main():
    task=json.loads((ROOT/'adapter-config.json').read_text())['task']
    base=ROOT/'bundle';authority=ROOT/'authority';submission=Path('/workspace/submission')
    output=Path(tempfile.mkdtemp(prefix='independent-evaluation-'))
    state=authority/('state' if task=='33' else 'clarification.json' if task=='38' else 'issued_state.json')
    checks=[['operator_authority_installed',state.exists()],['submission_present',submission.is_dir()]]
    reason=None
    try:
        if not all(v for _,v in checks):raise ValueError('Operator event authority or submission is absent')
        if task=='38':
            path=base/'private/evaluate.py'
            correction=ROOT/'semantic_v3/evaluate_semantic_v3.py'
            spec=importlib.util.spec_from_file_location('trusted_bridge_semantic_v3',correction)
            wrapper=importlib.util.module_from_spec(spec);spec.loader.exec_module(wrapper)
            wrapper.ORIGINAL=path
            namespace,proof=wrapper.load_corrected()
            # The verifier is a separate container. Adapt only the trusted
            # native process transport; do not change engineering rules.
            def native_transport(work,args):
                work_link=Path('/work')
                if work_link.exists() or work_link.is_symlink():raise ValueError('Unexpected verifier /work already exists')
                work_link.symlink_to(Path(work).resolve(),target_is_directory=True)
                try:
                    argv=[str(path.parent)+x[len('/verifier'):] if x.startswith('/verifier/') else x for x in args]
                    return subprocess.run(['/usr/bin/python3',*argv],check=True,text=True,capture_output=True,timeout=90)
                finally:
                    work_link.unlink()
            namespace['runtime']=native_transport
            with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                result=namespace['evaluate'](submission,state)
            result['evaluator_correction_version']='semantic-invalidation-v3'
            result['correction_proof']=proof
            passed=result.get('goal_satisfied') is True
        else:
            if task=='33':
                argv=['/usr/bin/python3',str(base/'private/evaluate.py'),'--input',str(base/'public/starter'),'--release',str(submission/'release'),'--output',str(output/'evaluation'),'--harness-state',str(state)]
                resultpath=output/'evaluation/result.json';success_key='success'
            else:
                argv=['/usr/bin/python3',str(base/'evaluator/evaluate.py'),'--submission',str(submission),'--state',str(state),'--output',str(output/'result.json'),'--work',str(output/'native')]
                resultpath=output/'result.json';success_key='goal_satisfied'
            proc=subprocess.run(argv,text=True,capture_output=True,timeout=480)
            result=json.loads(resultpath.read_text()) if resultpath.is_file() else {}
            passed=proc.returncode==0 and result.get(success_key) is True
            reason=result.get('reason') or result.get('errors') or proc.stderr[-4000:]
        checks.append(['independent_full_task_evaluator',passed])
    except Exception as exc:
        checks.append(['independent_full_task_evaluator',False]);reason=type(exc).__name__+': '+str(exc)
    print(json.dumps({'strict_pass':all(v for _,v in checks),'checks':checks,'reason':reason,'model_scored':False},allow_nan=False))

if __name__=='__main__':main()
