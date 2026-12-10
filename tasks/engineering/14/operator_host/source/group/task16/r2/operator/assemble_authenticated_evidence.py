#!/usr/bin/env python3
"""Normalize completed private receipts; no runtime, grading, or candidate edits.

Requires the actual manager-delivered final result and launch provenance. A
failed or incomplete final cannot produce a full-task positive evidence file.
The original delivery draft is preserved; admission remains manager/reviewer work.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SESSION = '102b3cd5a12d49e7bebaa51c28c20980'
FLOW = ROOT/'evidence'/('private_author_flow_v1_'+SESSION)
SESSION_ROOT = ROOT/'runtime/sessions'/SESSION
IMAGE = 'sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'
PINS = {
    FLOW/'prepared.json': '8b63b6e08b909cface1e1579a04c0b7ff59074d143762f5a47492509d18f3f70',
    FLOW/'manager_checkpoint/result.json': '7861a8d232a4f2402efda347fe2b08ec618e0403da7514a9af4f69c04fa88bd7',
    FLOW/'manager_suffix/result.json': 'b541f34abbfdce9d82be2d981a595f55096fcccc62e1d7114c5bf21a98d52cc5',
}


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1048576), b''):
            digest.update(block)
    return digest.hexdigest()


def reference(path, expected=None):
    if path.is_symlink():
        raise ValueError('no symlink evidence: '+str(path))
    path = path.resolve()
    if not path.is_file() or path.is_symlink() or path.name == 'seal.key':
        raise ValueError('ordinary non-key evidence only: '+str(path))
    digest = sha(path)
    if expected is not None and digest != expected:
        raise ValueError('evidence hash differs: '+str(path))
    return {'path': str(path), 'sha256': digest}


def read(path):
    if path.stat().st_size > 4*1024*1024:
        raise ValueError('metadata-only input limit')
    return json.loads(path.read_text())


def require_final(manager, evaluation, native, worker, run):
    if (manager.get('session') != SESSION or manager.get('phase') != 'final'
            or manager.get('technical_valid') is not True or manager.get('goal') is not True
            or manager.get('exit_code') != 0 or manager.get('issues') != [] or manager.get('errors') != []
            or manager.get('client_closed') is not True or manager.get('no_owned_workers_remain') is not True
            or manager.get('within_bounds') is not True or manager.get('before') != manager.get('after')):
        raise ValueError('actual complete, closed, unchanged-candidate goal=true required')
    if (evaluation.get('goal') is not True or evaluation.get('issues') != []
            or native.get('scope') != 'full_task' or native.get('goal') is not True
            or native.get('passed') is not True or native.get('issues') != []
            or run.get('exit_code') != 0 or run.get('authority_mounted_in_native_worker') is not False):
        raise ValueError('external host/native actual full goal evidence required')
    if (worker.get('exit_code') != 0 or worker.get('mounted_bytes_verified') is not True
            or worker.get('authority_mounted') is not False or worker.get('witness_mounted') is not False
            or worker.get('limits', {}).get('failure') is not None
            or worker.get('limits', {}).get('cleanup', {}).get('container_absent') is not True
            or worker.get('limits', {}).get('cleanup', {}).get('client_reaped') is not True):
        raise ValueError('actual minimal worker identity and closure required')


def write_new(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True); stream.write('\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--final-result', type=Path, required=True)
    parser.add_argument('--final-result-sha256', required=True)
    parser.add_argument('--launch-provenance', type=Path, required=True)
    parser.add_argument('--launch-provenance-sha256', required=True)
    args = parser.parse_args()
    if args.final_result.resolve() != FLOW/'manager_final/result.json':
        raise ValueError('exact completed private final result required')
    artifacts = [reference(path, digest) for path, digest in PINS.items()]
    artifacts += [reference(args.final_result, args.final_result_sha256),
                  reference(args.launch_provenance, args.launch_provenance_sha256)]
    manager = read(args.final_result)
    provenance = read(args.launch_provenance)
    if (provenance.get('session') != SESSION or provenance.get('phase') != 'final'
            or provenance.get('actual_execution') is not True
            or not Path(provenance.get('cwd', '')).is_absolute()
            or provenance.get('broker_argv') != manager.get('argv')
            or not provenance.get('launch_tool_command')):
        raise ValueError('actual manager launch cwd/argv provenance required; no inferred cwd')
    attempts = manager.get('attempts', [])
    if len(attempts) != 1:
        raise ValueError('one actual final attempt required')
    attempt = Path(attempts[0]).resolve()
    if attempt.parent != SESSION_ROOT/'operator' or not attempt.name.startswith('final-'):
        raise ValueError('foreign final attempt')
    evaluation_path = attempt/'grading/evaluation.json'
    native_path = attempt/'grading/native/native_result.json'
    worker_path = attempt/'grading/native/worker_run.json'
    run_path = attempt/'run.json'
    artifacts += [reference(evaluation_path, manager['evaluation']['sha256'])]
    if manager['evaluation']['path'] != str(evaluation_path):
        raise ValueError('manager evaluation path differs')
    if len(manager.get('native_workers', [])) != 1 or manager['native_workers'][0]['path'] != str(worker_path):
        raise ValueError('manager native worker differs')
    artifacts += [reference(worker_path, manager['native_workers'][0]['sha256']), reference(native_path), reference(run_path)]
    evaluation, native, worker, run = (read(p) for p in (evaluation_path, native_path, worker_path, run_path))
    require_final(manager, evaluation, native, worker, run)
    tools = native.get('native_tools')
    if not isinstance(tools, list) or not tools:
        raise ValueError('recorded native tools required')
    expected_broker = [manager['argv'][0], '-B', str(ROOT/'runtime/broker.py'), 'grade_final', '--session', SESSION]
    if manager['argv'] != expected_broker:
        raise ValueError('recorded native test command differs')
    evaluator_argv = run.get('argv')
    if (not isinstance(evaluator_argv, list) or evaluator_argv[1] != str(ROOT/'operator/evaluate.py')
            or evaluator_argv[evaluator_argv.index('--phase')+1] != 'final'
            or evaluator_argv[evaluator_argv.index('--submission')+1] != str(attempt/'submission')):
        raise ValueError('recorded final evaluator command differs')
    prepared = read(FLOW/'prepared.json')
    frozen = Path(prepared['binding']['public_root']).parent/'freeze.json'
    artifacts += [reference(frozen, prepared['binding']['freeze_sha256']), reference(frozen.parent/'inventory.json')]
    # Refer to released receipt/event only. Never read or copy the signing key.
    for name in ('supplier_event.json', 'checkpoint_receipt.json'):
        artifacts.append(reference(SESSION_ROOT/'event'/name))
    for phase in ('checkpoint', 'final'):
        outer = read(FLOW/('manager_'+phase)/'result.json')
        artifacts.append(reference(FLOW/('manager_'+phase)/'launch.json'))
        for actual in outer['attempts']:
            actual = Path(actual)
            for relative in ('run.json', 'worker_command.json', 'grading/evaluation.json',
                             'grading/native_worker_run.json', 'grading/native/worker_run.json',
                             'grading/native/native_result.json', 'grading/native-event/mounted_bytes.json'):
                artifacts.append(reference(actual/relative))
    suffix = read(FLOW/'manager_suffix/result.json')
    if not (suffix.get('technical_valid') is True and suffix.get('sidecar_absent') is True
            and suffix.get('participant_restored') is True and suffix.get('errors') == []):
        raise ValueError('actual suffix closure required')
    for name, digest in suffix['author_evidence'].items():
        artifacts.append(reference(FLOW/'suffix'/name, digest))
    artifacts += [reference(FLOW/'suffix/private_reports/issued_suffix_authoring.json')]
    for path, digest in prepared['prerequisite_reports'].items():
        artifacts.append(reference(Path(path), digest))
    # Exact code-before bytes are retained by the freeze/prepared records. Read
    # current source bytes only, never reopen or mutate the scored candidate.
    source_refs = []
    for row in read(frozen)['evaluator']:
        source_refs.append(reference(Path(row['path']), row['sha256']))
    if run['evaluator'] != read(frozen)['evaluator']:
        raise ValueError('actual evaluator inventory differs from frozen bytes')
    artifacts.extend(source_refs)
    runtime_refs = [reference(Path(row['path']), row['sha256']) for row in read(frozen)['broker_code']]
    artifacts.extend(runtime_refs)
    author_refs = [reference(ROOT/'operator'/name, digest) for name, digest in prepared['author_files'].items()]
    artifacts.extend(author_refs)
    repair_root = ROOT.parents[2]
    for relative, digest in (
            ('task21_render_schedule_optimizer_20261008/TASK16_FULL_MEDIA_V8_REVIEW.md',
             '40e79a705950e0cac14f8398be6359fafde9c4b4ea9f832d7899e9b05a2df8bd'),
            ('task21_render_schedule_optimizer_20261008/TASK16_PRIVATE_FLOW_V2_REVIEW.md',
             '934c0a3f4edfadf4be8b5f7187e49e64a36fc15cf4cfed55a27cec430c0290b6')):
        artifacts.append(reference(repair_root/relative, digest))
    native_out = ROOT/'evidence/authenticated_native_full_task.json'
    plan_out = ROOT/'evidence/authenticated_manifest_update_r1.json'
    if native_out.exists() or plan_out.exists():
        raise ValueError('never overwrite earlier evidence assembly')
    evidence = {'schema': 'sf5-16r2-authenticated-native-full-task/v1', 'scope': 'full_task',
                'executed': True, 'exit_code': run['exit_code'], 'argv': manager['argv'],
                'cwd': provenance['cwd'], 'runtime': IMAGE, 'native_tools': tools,
                'native_tools_provenance': 'Exact names from actual native_result; versions are not invented.',
                'artifacts': list({row['path']: row for row in artifacts}.values()),
                'phase_chain': {'prepared': reference(FLOW/'prepared.json'),
                                'checkpoint': reference(FLOW/'manager_checkpoint/result.json'),
                                'issued_event_suffix': reference(FLOW/'manager_suffix/result.json'),
                                'final': reference(args.final_result)},
                'actual_evaluator_argv': evaluator_argv, 'candidate_inventory': run['candidate_inventory'],
                'checkpoint_accepted': True, 'positive_goal': True, 'positive_issues': [],
                'candidate_unchanged_during_final': manager['before'] == manager['after'],
                'authority_mounted_in_native_worker': False, 'model_scored': False,
                'evaluator_before_after_identical': True, 'current_evaluator_refs': source_refs,
                'runtime_before_after_identical': True, 'current_runtime_refs': runtime_refs,
                'prepared_author_sources_unchanged': True, 'current_author_refs': author_refs,
                'assembly_only': True, 'assembler': reference(Path(__file__)),
                'provenance_note': 'Additive normalization of actual completed receipts, not a new native execution. Final broker replay checks the complete candidate; predecessor phases remain separately executed and bound.',
                'independent_full_task_review_and_admission_pending': True}
    write_new(native_out, evidence)
    plan = {'schema': 'sf5-16r2-manifest-update-plan/v1', 'metadata_only': True,
            'original_draft': reference(ROOT/'delivery_manifest.draft.json'),
            'native_test': {'argv': manager['argv'], 'cwd': provenance['cwd'], 'runtime': IMAGE,
                            'entrypoint': reference(ROOT/'runtime/broker.py'), 'evidence': reference(native_out),
                            'full_task_executed': True, 'argv_status': 'ACTUAL_RECORDED_FINAL_FULL_REPLAY'},
            'evaluator_argv': evaluator_argv, 'evaluator_cwd': provenance['cwd'],
            'evaluator_argv_source': reference(run_path),
            'native_full_task_and_positive_witness_evidence': [reference(native_out), reference(evaluation_path)],
            'do_not_set_ready': True,
            'remaining_manager_reviewer_actions': ['Independent full-task semantic negatives and final review',
                'Exact separate SF5-16R2 identity registration and manifest selection',
                'Common admission validation of all gates; no transfer to original SF5-16',
                'Only root may authorize the fresh model dispatch after admission']}
    write_new(plan_out, plan)
    print(json.dumps({'evidence': reference(native_out), 'manifest_plan': reference(plan_out), 'native_launched': False}))


if __name__ == '__main__':
    main()
