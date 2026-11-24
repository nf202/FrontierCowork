#!/usr/bin/env python3
"""Bound one genuine private-author broker grade; never change its predicates."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SESSION = '102b3cd5a12d49e7bebaa51c28c20980'
FREEZE_SHA = '53fc567a074b31d5979444ba8ed7277fd6968a6252e3693ebb455ae4e964d86e'
FLOW = ROOT/'evidence'/('private_author_flow_v1_'+SESSION)
LIMIT = 128*1024*1024

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_new(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('checkpoint', 'final'), required=True)
    parser.add_argument('--activation', type=Path, required=True)
    parser.add_argument('--activation-sha256', required=True)
    args = parser.parse_args()
    if sha(args.activation) != args.activation_sha256:
        raise ValueError('activation changed')
    grant = json.loads(args.activation.read_text())
    if (grant.get('sender') != '/root/runtime_slot_coordinator' or grant.get('status') != 'ACTIVATE'
            or grant.get('phase') != 'task16-private-author-'+args.phase or not grant.get('message')):
        raise ValueError('actual phase activation required')
    spec = importlib.util.spec_from_file_location('task16_private_grade_broker', ROOT/'runtime/broker.py')
    broker = importlib.util.module_from_spec(spec); spec.loader.exec_module(broker)
    root, session = broker.engine.load_session(SESSION)
    purpose = json.loads((root/'operator/private_author_authorization.json').read_text())
    if purpose != {'session': SESSION, 'role': 'private_feasibility', 'no_model_dispatch': True}:
        raise ValueError('private author only')
    if list((root/'operator').glob('exec-*')):
        raise ValueError('model/exec history prohibited')
    public = Path(session['public_root']); frozen_path = public.parent/'freeze.json'
    frozen = json.loads(frozen_path.read_text())
    if (sha(frozen_path) != FREEZE_SHA or frozen['broker_code'] != broker.code_binding()
            or frozen['evaluator'] != broker.evaluator_binding()):
        raise ValueError('frozen bytes changed')
    broker.engine.inspect_session(session)
    output = FLOW/('manager_'+args.phase)
    output.mkdir()  # Never overwrite a prior attempt.
    before = broker.engine.inventory(Path(session['submission_root']))
    existing = set((root/'operator').glob(args.phase+'-*'))
    if existing:
        raise ValueError('fresh single phase required')
    command = 'checkpoint' if args.phase == 'checkpoint' else 'grade_final'
    argv = [sys.executable, '-B', str(ROOT/'runtime/broker.py'), command, '--session', SESSION]
    record = {'schema': 'task16-private-author-grade-phase/v1', 'session': SESSION, 'phase': args.phase,
              'freeze_sha256': FREEZE_SHA, 'broker_code': frozen['broker_code'], 'evaluator_code': frozen['evaluator'],
              'runner_sha256': sha(Path(__file__)), 'activation': {'path': str(args.activation), 'sha256': args.activation_sha256},
              'argv': argv, 'before': before, 'started_at': datetime.now(timezone.utc).isoformat(),
              'goal': None, 'checkpoint_accepted': None, 'technical_valid': False, 'model_scored': False,
              'errors': [], 'native_workers': []}
    process = None; selector = None; attempts = []; written = 0; last_check = 0
    started = time.monotonic(); deadline = started+660

    def remaining(seconds):
        available = deadline-time.monotonic()-3
        if available <= .05:
            raise TimeoutError('absolute phase deadline leaves only evidence-persistence reserve')
        return min(seconds, available)

    def aggregate_bytes():
        total = 0
        for base in (root, FLOW, ROOT/'evidence/private_author_setup_r1'):
            for path in base.rglob('*'):
                remaining(1)
                if path.is_file():
                    total += path.stat().st_size
        return total

    def control(argv, seconds=5):
        return subprocess.run(['docker', *argv], capture_output=True, text=True, timeout=remaining(seconds))

    def owned_workers():
        names = control(['ps', '-a', '--filter', 'label=task16r2-native-worker', '--format', '{{.Names}}'])
        if names.returncode:
            raise RuntimeError('native worker inventory failed')
        owned = []
        listed = names.stdout.splitlines()
        if len(listed) > 64:
            raise RuntimeError('native worker inventory exceeds bounded operator scan')
        for name in listed:
            inspect = control(['inspect', name])
            if inspect.returncode:
                if any(marker in inspect.stderr.lower() for marker in ('no such object', 'no such container')):
                    continue
                raise RuntimeError('native worker state unknown: '+inspect.stderr[-1000:])
            data = json.loads(inspect.stdout)[0]
            if data['Config'].get('Labels', {}).get('task16r2-native-worker') != name:
                continue
            if any(mount['Destination'] == '/out' and any(Path(mount['Source']).is_relative_to(a) for a in attempts)
                   for mount in data['Mounts']):
                owned.append(name)
        return owned

    try:
        write_new(output/'launch.json', record)
        process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        selector = selectors.DefaultSelector()
        with (output/'stdout.txt').open('xb') as stdout, (output/'stderr.txt').open('xb') as stderr:
            for pipe, stream in ((process.stdout, stdout), (process.stderr, stderr)):
                os.set_blocking(pipe.fileno(), False); selector.register(pipe, selectors.EVENT_READ, stream)
            while selector.get_map() or process.poll() is None:
                if time.monotonic() > deadline-30:
                    raise TimeoutError('phase closure reserve')
                attempts = sorted(set((root/'operator').glob(args.phase+'-*'))-existing)
                if len(attempts) > 1:
                    raise RuntimeError('concurrent grade attempt')
                for key, _ in selector.select(.05):
                    block = os.read(key.fileobj.fileno(), 65536)
                    if not block:
                        selector.unregister(key.fileobj); key.fileobj.close(); continue
                    available = 2*1024*1024-written
                    key.data.write(block[:available]); written += min(len(block), available)
                    if len(block) > available:
                        raise RuntimeError('transport bound')
                if time.monotonic()-last_check > 1:
                    last_check = time.monotonic()
                    if aggregate_bytes() > LIMIT:
                        raise RuntimeError('aggregate workflow output bound')
        record['exit_code'] = process.wait(timeout=remaining(5))
        if record['exit_code'] or len(attempts) != 1:
            raise RuntimeError('broker phase did not finish')
        evaluation_path = attempts[0]/'grading/evaluation.json'
        value = json.loads(evaluation_path.read_text())
        record['evaluation'] = {'path': str(evaluation_path), 'sha256': sha(evaluation_path)}
        record['goal'] = value['goal']; record['checkpoint_accepted'] = value['checkpoint_accepted']
        record['issues'] = value['issues']
        if any('isolated native worker failed' in str(issue) for issue in value['issues']):
            raise RuntimeError('native infrastructure failure')
        for path in sorted((attempts[0]/'grading').rglob('worker_run.json')):
            worker = json.loads(path.read_text())
            if not worker.get('mounted_bytes_verified') or worker['limits']['failure'] or not worker['limits']['cleanup']['container_absent']:
                raise RuntimeError('native closure/identity unproven')
            record['native_workers'].append({'path': str(path), 'sha256': sha(path)})
        if len(record['native_workers']) != 1:
            raise RuntimeError('expected exactly one native grade worker')
        record['after'] = broker.engine.inventory(Path(session['submission_root']))
        if record['after'] != before:
            raise RuntimeError('candidate changed during grade')
        state = json.loads(control(['inspect', session['container']]).stdout)[0]
        if state['State']['Paused'] or not state['State']['Running']:
            raise RuntimeError('participant not restored to idle running state')
        record['technical_valid'] = True
    except Exception as exc:
        record['errors'].append(type(exc).__name__+': '+str(exc))
    finally:
        if selector:
            try:
                selector.close()
            except Exception as exc:
                record['errors'].append('selector cleanup: '+str(exc))
        if process and process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except Exception as exc:
                record['errors'].append('client kill: '+str(exc))
            try:
                process.wait(timeout=remaining(5))
            except Exception as exc:
                record['errors'].append('client reap: '+str(exc))
        record['client_closed'] = process is None or process.poll() is not None
        attempts = sorted(set((root/'operator').glob(args.phase+'-*'))-existing)
        try:
            for name in owned_workers():
                control(['rm', '--force', name], 5)
            record['no_owned_workers_remain'] = not owned_workers()
        except Exception as exc:
            record['errors'].append('worker cleanup: '+str(exc))
            record['no_owned_workers_remain'] = False
        record['elapsed_seconds'] = time.monotonic()-started
        try:
            record['aggregate_workflow_bytes'] = aggregate_bytes()
        except Exception as exc:
            record['errors'].append('aggregate measurement: '+str(exc))
            record['aggregate_workflow_bytes'] = None
        record['transport_bytes'] = written
        record['attempts'] = [str(path) for path in attempts]
        record['within_bounds'] = (record['elapsed_seconds'] <= 660 and record['aggregate_workflow_bytes'] is not None
                                   and record['aggregate_workflow_bytes'] <= LIMIT)
        record['technical_valid'] &= (not record['errors'] and record['client_closed']
                                       and record['no_owned_workers_remain'] and record['within_bounds'])
        if not record['technical_valid']:
            original_docker = broker.engine.docker
            def deadline_docker(argv, timeout=30):
                return original_docker(argv, timeout=remaining(timeout))
            broker.engine.docker = deadline_docker
            try:
                record['participant_failure_cleanup'] = broker.cleanup.close_exact(broker.engine, session)
            finally:
                broker.engine.docker = original_docker
        record['elapsed_seconds_including_cleanup'] = time.monotonic()-started
        if record['elapsed_seconds_including_cleanup'] > 660:
            record['within_bounds'] = False
            record['technical_valid'] = False
        write_new(output/'result.json', record)
    print(json.dumps({'result': str(output/'result.json'), 'sha256': sha(output/'result.json'),
                      'technical_valid': record['technical_valid'], 'goal': record['goal'],
                      'checkpoint_accepted': record['checkpoint_accepted'], 'issues': record.get('issues', [])}))
    return 0 if record['technical_valid'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
