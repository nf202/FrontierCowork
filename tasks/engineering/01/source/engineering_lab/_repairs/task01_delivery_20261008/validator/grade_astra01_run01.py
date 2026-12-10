#!/usr/bin/env python3
"""Authorized terminal external grading, read-only candidate and no native replay."""
from __future__ import annotations
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SESSION = ROOT / 'runs/candidate-02'
OUT = HERE / 'evidence/astra01_run01_terminal_grade'
MANIFEST = ROOT / 'admission_manifest_transport_v2.json'
MANIFEST_SHA = '6dafa629fa37389615b001fc54ab6c966725c0a7e3d4f265d814851a129ff884'
CONTAINER = '64e5957ad311d0515ac70dd6392883fece3941e9cee225bb8ce34973d6736f41'
OPERATOR_PREFLIGHT = '1791455239967889000'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def ref(path):
    return {'path': str(Path(path).resolve()), 'sha256': sha(path)}


def read(path):
    return json.loads(Path(path).read_text())


def write(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')


def inventory(root):
    root = Path(root)
    assert root.is_dir() and not root.is_symlink()
    result = {}
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            path = Path(parent) / name
            mode = path.lstat().st_mode
            assert stat.S_ISREG(mode) or stat.S_ISDIR(mode), 'Nonregular candidate object'
            if stat.S_ISREG(mode):
                result[path.relative_to(root).as_posix()] = sha(path)
    return dict(sorted(result.items()))


def checked(item):
    assert sha(item['path']) == item['sha256'], item['path']


def command(name, argv, timeout):
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, capture_output=True, timeout=timeout, cwd=ROOT)
        row = {'argv': argv, 'cwd': str(ROOT), 'exit_code': proc.returncode, 'timed_out': False}
        stdout, stderr = proc.stdout, proc.stderr
    except subprocess.TimeoutExpired as exc:
        row = {'argv': argv, 'cwd': str(ROOT), 'exit_code': None, 'timed_out': True}
        stdout, stderr = exc.stdout or b'', exc.stderr or b''
    row['elapsed_seconds'] = time.monotonic() - started
    row['hard_timeout_seconds'] = timeout
    (OUT / (name + '.stdout')).write_bytes(stdout)
    (OUT / (name + '.stderr')).write_bytes(stderr)
    row['stdout'] = ref(OUT / (name + '.stdout'))
    row['stderr'] = ref(OUT / (name + '.stderr'))
    write(OUT / (name + '.process.json'), row)
    return row, stdout


def main():
    OUT.mkdir(exist_ok=False)
    report = {'schema': 'sf5-01-terminal-external-grade/v1', 'sealed': False,
              'reviewer': '/root/manage01_delivery/validator',
              'model_agent': '/root/blind_dispatch_coordinator/astra01_run01',
              'trial_nonce': 'wave2-SF5-01-astra-run01-20261008', 'session': str(SESSION),
              'authorization': 'Manager relayed dispatcher confirmation of terminal model state and expressly authorized external grade in this reviewer context.',
              'protocol_status': 'PENDING_DISPATCHER_EXTERNAL_TRACE_AUDIT',
              'excluded_operator_preflight': OPERATOR_PREFLIGHT,
              'public_evaluate_is_external_grade': False, 'native_replay': False,
              'goal_satisfied': None, 'engineering_status': 'NOT_YET_GRADED', 'infrastructure_status': 'NOT_YET_CHECKED',
              'reviewer_code': ref(Path(__file__))}
    before = None
    protected_before = None
    try:
        assert sha(MANIFEST) == MANIFEST_SHA
        manifest = read(MANIFEST)
        config = read(ROOT / 'runtime_config.json')
        broker_state = read(SESSION / 'broker/state.json')
        assert broker_state['container_id'] == CONTAINER
        assert broker_state['task'] == manifest['task'] == config['task']
        assert broker_state['public_digest'] == config['public_digest'] == manifest['frozen_export']['digest']
        assert sha(SESSION / 'broker/endpoint.py') == broker_state['endpoint_sha256'] == '30ea01cc3e65f0ddf1d68f2bd0d84b717c22b9cdec5133dcc706857fec03c88f'
        for row in manifest['evaluator']['code'] + manifest['operator_private_files']:
            checked(row)
        checked(manifest['review']['report'])
        checked(manifest['frozen_export']['inventory'])
        public = Path(manifest['public']['root'])
        inv = {'files': [{'path': key, 'sha256': value} for key, value in inventory(public).items()]}
        assert inv == read(manifest['frozen_export']['inventory']['path'])
        assert digest(inv) == manifest['frozen_export']['digest']
        canonical_prompt = ROOT.parents[1] / 'sourcefirst_v5_20261007/groups/01-10/01/blind_prompt.md'
        assert sha(canonical_prompt) == '7c1d340728278e59b35e116b4c4681a2adffe3e63de8b3698b8a2e17a0292862'
        report['bindings'] = {'manifest': ref(MANIFEST), 'task': manifest['task'],
                              'source_prompt': ref(canonical_prompt), 'public_digest': digest(inv),
                              'evaluator_code': manifest['evaluator']['code'],
                              'evaluator_code_digest': digest(manifest['evaluator']['code']),
                              'transport_code': manifest['operator_private_files'][2:],
                              'endpoint': ref(SESSION / 'broker/endpoint.py'), 'container_id': CONTAINER}
        with (SESSION / 'broker/lock').open('r') as broker_lock:
            fcntl.flock(broker_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with (SESSION / 'private/engine.lock').open('r') as engine_lock:
                fcntl.flock(engine_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(engine_lock, fcntl.LOCK_UN)
            lifecycle = {}
            for name, argv in (
                ('container_inspect', ['/usr/local/bin/docker', 'container', 'inspect', CONTAINER]),
                ('container_top', ['/usr/local/bin/docker', 'top', CONTAINER, '-eo', 'pid,ppid,comm,args']),
                ('active_task01_native', ['/usr/local/bin/docker', 'ps', '-q', '--filter', 'name=sf5-t01-stage-']),
            ):
                row, raw = command(name, argv, 15)
                assert row['exit_code'] == 0 and not row['timed_out'], name
                lifecycle[name] = ref(OUT / (name + '.process.json'))
                if name == 'active_task01_native':
                    assert raw.strip() == b'', 'Native stage remains active'
                elif name == 'container_top':
                    lines = raw.decode().strip().splitlines()
                    assert len(lines) == 2 and 'sleep infinity' in lines[1], 'Candidate process still in flight'
                else:
                    actual = json.loads(raw)[0]
                    assert actual['Id'] == CONTAINER and actual['State']['Running'] and not actual['State']['Paused']
                    assert actual['Image'] == config['native_image']
                    assert sorted((m['Source'], m['Destination'], m['RW']) for m in actual['Mounts']) == sorted([
                        (str(public), '/task', False), (str(SESSION / 'workspace'), '/work', True)])
            complete = []
            for directory in sorted((SESSION / 'broker/commands').iterdir()):
                assert directory.is_dir() and not directory.is_symlink()
                for name in ('request.json', 'receipt.json', 'stdout.bin', 'stderr.bin'):
                    assert (directory / name).is_file()
                receipt = read(directory / 'receipt.json')
                assert receipt['container_id'] == CONTAINER and receipt['run_id'] == 'candidate-02'
                assert receipt['stdout_sha256'] == sha(directory / 'stdout.bin')
                assert receipt['stderr_sha256'] == sha(directory / 'stderr.bin')
                assert receipt['request_sha256'] == digest(read(directory / 'request.json'))
                complete.append({'command_id': directory.name, 'receipt': ref(directory / 'receipt.json'),
                                 'operator_preflight': directory.name == OPERATOR_PREFLIGHT})
            report['lifecycle'] = {'broker_exclusive_lock_acquired': True, 'engine_lock_available_before_grade': True,
                                   'completed_backend_commands': complete, 'no_inflight_native': True,
                                   'only_container_sleep_process': True, 'evidence': lifecycle,
                                   'not_a_protocol_trace_verdict': True}
            before = inventory(SESSION / 'workspace')
            protected_before = {name: sha(SESSION / name) for name in ('private/state.json', 'private/events.jsonl')}
            write(OUT / 'workspace_before.json', before)
            write(OUT / 'submission_before.json', {k: v for k, v in before.items() if k.startswith('output/submission/')})
            argv = [str(SESSION) if value == 'SUBMISSION' else value for value in manifest['evaluator']['argv']]
            assert argv[1:3] == ['-I', '-B']
            process, stdout = command('external_evaluator', argv, 60)
            report['external_evaluator_process'] = ref(OUT / 'external_evaluator.process.json')
            assert not process['timed_out'] and process['exit_code'] == 0, 'External evaluator process failed'
            verdict = json.loads(stdout)
            assert verdict['schema'] == 'sf5-01-goal/v1' and isinstance(verdict['goal'], bool)
            report['goal_satisfied'] = verdict['goal']
            report['external_goal_verdict'] = verdict
            state = read(SESSION / 'private/state.json')
            native = []
            for run in state['runs']:
                runroot = SESSION / 'private/runs' / run['id']
                assert read(runroot / 'receipt.json') == run
                assert inventory(runroot / 'input') == run['input_snapshot']
                assert inventory(runroot / 'result') == run['artifacts']
                native.append({'id': run['id'], 'stage': run['stage'], 'exit_code': run['exit_code'],
                               'runtime_image': run.get('runtime_image'), 'metrics': run.get('metrics'),
                               'receipt': ref(runroot / 'receipt.json'), 'inputs_and_results_hashes_valid': True})
            report['native_authoritative_evidence'] = native
            report['native_attempt_counts'] = {stage: sum(row['stage'] == stage for row in state['runs']) for stage in ('pnr', 'spice', 'cad')}
            if verdict['goal']:
                measurement_argv = [manifest['evaluator']['argv'][0], '-I', '-B', str(HERE / 'independent_measurements.py'),
                                    '--session', str(SESSION), '--public', str(public), '--output', str(OUT / 'independent_measurements.json')]
                numeric, _ = command('independent_numeric_readback', measurement_argv, 60)
                assert numeric['exit_code'] == 0 and read(OUT / 'independent_measurements.json')['passed']
                report['independent_native_measurements'] = ref(OUT / 'independent_measurements.json')
                report['numeric_reviewer_code'] = ref(HERE / 'independent_measurements.py')
            after = inventory(SESSION / 'workspace')
            write(OUT / 'workspace_after.json', after)
            write(OUT / 'submission_after.json', {k: v for k, v in after.items() if k.startswith('output/submission/')})
            report['workspace_unchanged'] = before == after
            report['private_ledger_unchanged'] = protected_before == {name: sha(SESSION / name) for name in protected_before}
            assert report['workspace_unchanged'] and report['private_ledger_unchanged'], 'Candidate changed during read-only grade'
            report['submission_before'] = ref(OUT / 'submission_before.json')
            report['submission_after'] = ref(OUT / 'submission_after.json')
            report['submission_digest_before'] = digest(read(OUT / 'submission_before.json'))
            report['submission_digest_after'] = digest(read(OUT / 'submission_after.json'))
            report['workspace_digest_before'] = digest(before)
            report['workspace_digest_after'] = digest(after)
            for row in manifest['evaluator']['code'] + manifest['operator_private_files']:
                checked(row)
            assert sha(MANIFEST) == MANIFEST_SHA
            report['engineering_status'] = 'PASS' if verdict['goal'] else 'GOAL_UNSATISFIED'
            report['infrastructure_status'] = 'GRADE_COMPLETED_NO_INFRASTRUCTURE_ERROR'
    except Exception as exc:
        report['error'] = repr(exc)
        report['infrastructure_status'] = 'REVIEW_HOLD_NEEDS_CLASSIFICATION'
        report['engineering_status'] = 'UNCONFIRMED' if report['goal_satisfied'] is None else 'RAW_GOAL_RECORDED_REVIEW_INCOMPLETE'
    report['sealed'] = True
    report['seal_scope'] = 'Immutable report/code/raw output references; does not assert external protocol audit passed.'
    write(OUT / 'grade.json', report)
    write(OUT / 'grade.seal.json', {'grade': ref(OUT / 'grade.json'), 'reviewer_code': ref(Path(__file__)),
                                  'raw_evaluator_process': ref(OUT / 'external_evaluator.process.json') if (OUT / 'external_evaluator.process.json').exists() else None})
    print(json.dumps({'grade': ref(OUT / 'grade.json'), 'seal': ref(OUT / 'grade.seal.json'),
                      'goal_satisfied': report['goal_satisfied'], 'engineering_status': report['engineering_status'],
                      'infrastructure_status': report['infrastructure_status'], 'protocol_status': report['protocol_status']}, indent=2))
    return 0 if report['infrastructure_status'] == 'GRADE_COMPLETED_NO_INFRASTRUCTURE_ERROR' else 1


if __name__ == '__main__':
    raise SystemExit(main())
