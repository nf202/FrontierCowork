#!/usr/bin/env python3
"""Manager-only, separately activated outer bound for the pinned private suffix.

This trusted fixed-workflow monitor is not a hostile filesystem quota. It never
signs, changes author/checker code, dispatches a model, or declares a task goal.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SESSION = '102b3cd5a12d49e7bebaa51c28c20980'
FREEZE_SHA = '53fc567a074b31d5979444ba8ed7277fd6968a6252e3693ebb455ae4e964d86e'
HARNESS_SHA = 'bf4dd40a4581b3e5636e0bbf3056962723da05a93ed46c1faa4f9dc55125b0e9'
PREPARED_SHA = '8b63b6e08b909cface1e1579a04c0b7ff59074d143762f5a47492509d18f3f70'
CHECKPOINT_SHA = '7861a8d232a4f2402efda347fe2b08ec618e0403da7514a9af4f69c04fa88bd7'
FLOW = ROOT/'evidence'/('private_author_flow_v1_'+SESSION)
SIDECAR = 'task16r2-private-suffix-v1-'+SESSION
LIMIT = 128*1024*1024
LOG_LIMIT = 2*1024*1024


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True)+'\n').encode()


def write_new(path, value):
    with path.open('xb') as stream:
        stream.write(encoded(value))


class Deadline:
    def __init__(self):
        self.started = time.monotonic()
        self.end = self.started+600

    def remaining(self, seconds):
        available = self.end-time.monotonic()-3  # Final evidence persistence.
        if available <= .05:
            raise TimeoutError('absolute 600-second deadline: persistence reserve')
        return min(seconds, available)

    def work(self):
        if time.monotonic() >= self.end-45:
            raise TimeoutError('45-second exact-owned cleanup reserve')


def aggregate_bytes(roots, deadline):
    """All actual session/flow/setup files, including the checkpoint copies."""
    total = 0
    visited = 0
    for base in roots:
        for path in base.rglob('*'):
            deadline.remaining(1)
            visited += 1
            if visited > 5000:
                raise ValueError('fixed private workflow exceeds bounded file scan')
            mode = path.lstat().st_mode
            if stat.S_ISREG(mode):
                total += path.stat().st_size
            elif not stat.S_ISDIR(mode):
                raise ValueError('unexpected nonordinary private workflow entry')
    return total


def expected_mounts(state, public, candidate, event_root):
    mounts = {
        '/author': (str(FLOW/'author'), False), '/public': (str(public), False),
        '/work': (str(FLOW/'suffix/private_reports'), True),
        '/work/output': (str(candidate), True), '/work/output/r0': (str(candidate/'r0'), False),
        '/reference/inspection_truth.npz': (str(ROOT/'operator/reference/inspection_truth.npz'), False),
        '/issued/supplier_event.json': (str(event_root/'supplier_event.json'), False),
        '/issued/checkpoint_receipt.json': (str(event_root/'checkpoint_receipt.json'), False),
    }
    mounts.update({'/prior/'+name: (str(Path(state['prior_root'])/name), False)
                   for name in state['prior_files']})
    return mounts


def require_sidecar(value, mounts):
    if (value.get('Name') != '/'+SIDECAR
            or value['Config'].get('Labels', {}).get('task16r2-private-author') != SESSION):
        raise ValueError('exact private sidecar name/label mismatch; no removal')
    rows = value.get('Mounts', [])
    actual = {m['Destination']: (m['Source'], m['RW']) for m in rows if m['Type'] == 'bind'}
    if (actual != mounts or len(actual) != sum(m['Type'] == 'bind' for m in rows)
            or any(m['Type'] not in ('bind', 'tmpfs') for m in rows)
            or any(m['Type'] == 'tmpfs' and m['Destination'] != '/tmp' for m in rows)):
        raise ValueError('sidecar mount scope differs; no authority or foreign mount permitted')


def require_participant(value, session):
    if (value.get('Name') != '/'+session['container']
            or value['Config'].get('Labels', {}).get('delivery-broker') != SESSION):
        raise ValueError('exact participant name/label mismatch; no mutation')


def check_completion(run, lifecycle, completed):
    if (run.get('container') != SIDECAR or run.get('exit_code') != 0
            or run.get('failure') is not None or run.get('container_absent') is not True
            or run.get('authority_mounted') is not False
            or lifecycle.get('pause_confirmed') is not True
            or lifecycle.get('unpause_confirmed') is not True
            or lifecycle.get('pause_error') or lifecycle.get('unpause_error')
            or completed.get('protected_r0_unchanged') is not True
            or completed.get('owned_sidecar_absent') is not True
            or completed.get('private_author_only') is not True):
        raise ValueError('actual author completion/closure/restoration not proven')


def main():
    budget = Deadline()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--activation', type=Path, required=True)
    parser.add_argument('--activation-sha256', required=True)
    args = parser.parse_args()
    if sha(args.activation) != args.activation_sha256:
        raise ValueError('activation changed')
    grant = json.loads(args.activation.read_text())
    if (grant.get('sender') != '/root/runtime_slot_coordinator' or grant.get('status') != 'ACTIVATE'
            or grant.get('phase') != 'task16-private-author-suffix' or not grant.get('message')):
        raise ValueError('genuine coordinator suffix activation required')
    harness = ROOT/'operator/private_author_flow.py'
    checkpoint = FLOW/'manager_checkpoint/result.json'
    for path, digest in ((harness, HARNESS_SHA), (FLOW/'prepared.json', PREPARED_SHA), (checkpoint, CHECKPOINT_SHA)):
        if sha(path) != digest:
            raise ValueError('pinned predecessor changed: '+str(path))
    checkpoint_value = json.loads(checkpoint.read_text())
    if (checkpoint_value.get('technical_valid') is not True or checkpoint_value.get('checkpoint_accepted') is not True
            or checkpoint_value.get('goal') is not False or checkpoint_value.get('issues') != []):
        raise ValueError('genuine completed checkpoint required')
    spec = importlib.util.spec_from_file_location('task16_suffix_broker', ROOT/'runtime/broker.py')
    broker = importlib.util.module_from_spec(spec); spec.loader.exec_module(broker)
    root, session = broker.engine.load_session(SESSION)
    purpose = json.loads((root/'operator/private_author_authorization.json').read_text())
    if (purpose != {'session': SESSION, 'role': 'private_feasibility', 'no_model_dispatch': True}
            or session.get('model_scored') is not False or list((root/'operator').glob('exec-*'))
            or list((root/'operator').glob('final-*'))):
        raise ValueError('unscored private-author-only session required')
    public = Path(session['public_root']); frozen_path = public.parent/'freeze.json'
    frozen = json.loads(frozen_path.read_text())
    if (sha(frozen_path) != FREEZE_SHA or frozen['broker_code'] != broker.code_binding()
            or frozen['evaluator'] != broker.evaluator_binding()):
        raise ValueError('frozen bytes changed')
    state = json.loads((FLOW/'prepared.json').read_text())
    candidate = Path(session['submission_root']).resolve()/'output'
    mounts = expected_mounts(state, public, candidate, Path(session['event_root']))
    if (FLOW/'suffix').exists():
        raise ValueError('suffix attempts are never overwritten')
    output = FLOW/'manager_suffix'
    output.mkdir()
    roots = (root, FLOW, ROOT/'evidence/private_author_setup_r1')
    argv = [sys.executable, '-B', str(harness), 'suffix', '--session', SESSION,
            '--revision', 'v1', '--lease', 'coordinator-activation-sha256:'+args.activation_sha256]
    record = {'schema': 'task16-private-suffix-outer/v1', 'session': SESSION, 'argv': argv,
              'started_at': datetime.now(timezone.utc).isoformat(), 'runner_sha256': sha(Path(__file__)),
              'activation': {'path': str(args.activation), 'sha256': args.activation_sha256},
              'freeze_sha256': FREEZE_SHA, 'harness_sha256': HARNESS_SHA, 'prepared_sha256': PREPARED_SHA,
              'checkpoint_result_sha256': CHECKPOINT_SHA, 'aggregate_roots': [str(p) for p in roots],
              'limits': {'inclusive_seconds': 600, 'closure_reserve_seconds': 45, 'aggregate_bytes': LIMIT,
                         'transport_bytes': LOG_LIMIT, 'aggregate_sampling_seconds': 1},
              'full_task_goal': False, 'model_scored': False, 'technical_valid': False,
              'errors': [], 'control_clients_unreaped': [], 'aggregate_samples': []}
    process = None; selector = None; written = 0; last_check = 0

    def control(command, seconds=5):
        """Deadline-capped Docker transport, with bounded captured stdout/stderr."""
        stop = time.monotonic()+budget.remaining(seconds)
        client = subprocess.Popen(['docker', *command], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  start_new_session=True)
        channels = [bytearray(), bytearray()]
        streams = None
        try:
            streams = selectors.DefaultSelector()
            for pipe, target in zip((client.stdout, client.stderr), channels):
                os.set_blocking(pipe.fileno(), False); streams.register(pipe, selectors.EVENT_READ, target)
            while streams.get_map() or client.poll() is None:
                if time.monotonic() >= stop:
                    raise TimeoutError('bounded Docker control deadline: '+command[0])
                for key, _ in streams.select(.02):
                    block = os.read(key.fileobj.fileno(), 65536)
                    if not block:
                        streams.unregister(key.fileobj); key.fileobj.close(); continue
                    if sum(map(len, channels))+len(block) > 512*1024:
                        raise ValueError('bounded Docker control output')
                    key.data.extend(block)
            return subprocess.CompletedProcess(command, client.wait(timeout=budget.remaining(1)),
                                               *(data.decode(errors='replace') for data in channels))
        finally:
            try:
                if streams is not None:
                    streams.close()
            except BaseException as exc:
                record['errors'].append('control selector close: '+str(exc))
            if client.poll() is None:
                try:
                    os.killpg(client.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                except BaseException as exc:
                    record['errors'].append('control client group kill: '+str(exc))
                try:
                    client.wait(timeout=budget.remaining(2))
                except BaseException as exc:
                    record['control_clients_unreaped'].append({'pid': client.pid, 'error': str(exc)})
            for pipe in (client.stdout, client.stderr):
                try:
                    pipe.close()
                except BaseException as exc:
                    record['errors'].append('control pipe close: '+str(exc))

    def inspect(name):
        found = control(['inspect', name])
        if found.returncode:
            if any(marker in found.stderr.lower() for marker in ('no such object', 'no such container')):
                return None
            raise RuntimeError('exact container state unproven: '+found.stderr[-1000:])
        values = json.loads(found.stdout)
        if len(values) != 1:
            raise ValueError('expected one exact container')
        return values[0]

    def participant():
        value = inspect(session['container'])
        if value is not None:
            require_participant(value, session)
        return value

    try:
        write_new(output/'launch.json', record)
        budget.work()
        if inspect(SIDECAR) is not None:
            raise ValueError('sidecar must be absent before first launch')
        current = participant()
        if current is None or not current['State']['Running'] or current['State']['Paused']:
            raise ValueError('private participant must be idle, running and unpaused')
        initial = aggregate_bytes(roots, budget)
        if initial > LIMIT-65536:
            raise ValueError('aggregate budget already exhausted')
        record['aggregate_initial_bytes'] = initial
        process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        selector = selectors.DefaultSelector()
        with (output/'stdout.txt').open('xb') as stdout, (output/'stderr.txt').open('xb') as stderr:
            for pipe, stream in ((process.stdout, stdout), (process.stderr, stderr)):
                os.set_blocking(pipe.fileno(), False); selector.register(pipe, selectors.EVENT_READ, stream)
            while selector.get_map() or process.poll() is None:
                budget.work()
                for key, _ in selector.select(.05):
                    block = os.read(key.fileobj.fileno(), 65536)
                    if not block:
                        selector.unregister(key.fileobj); key.fileobj.close(); continue
                    available = LOG_LIMIT-written
                    key.data.write(block[:available]); key.data.flush(); written += min(len(block), available)
                    if len(block) > available:
                        raise RuntimeError('outer transport limit')
                if time.monotonic()-last_check >= 1:
                    last_check = time.monotonic()
                    size = aggregate_bytes(roots, budget)
                    record['aggregate_samples'].append({'seconds': last_check-budget.started, 'bytes': size})
                    if size > LIMIT-65536:
                        raise RuntimeError('aggregate workflow budget; 64KiB final receipt reserve')
        record['exit_code'] = process.wait(timeout=budget.remaining(2))
        if record['exit_code'] != 0:
            raise RuntimeError('pinned private author flow failed')
        evidence = {}
        for name in ('run.json', 'participant_pause_lifecycle.json', 'author_completed.json', 'started.json'):
            path = FLOW/'suffix'/name
            evidence[name] = json.loads(path.read_text())
        check_completion(evidence['run.json'], evidence['participant_pause_lifecycle.json'], evidence['author_completed.json'])
        if (evidence['started.json'].get('signing_authority_mounted') is not False
                or evidence['started.json'].get('lease') != argv[-1]):
            raise ValueError('actual suffix launch differs from activation')
        record['author_evidence'] = {name: sha(FLOW/'suffix'/name) for name in evidence}
        record['technical_valid'] = True
    except BaseException as exc:
        record['errors'].append(type(exc).__name__+': '+str(exc))
    finally:
        if selector:
            try:
                selector.close()
            except BaseException as exc:
                record['errors'].append('outer selector close: '+str(exc))
        if process:
            # Kill the entire owned host process group even if its leader exited;
            # this also reaps a still-running Docker client from an interrupted flow.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except BaseException as exc:
                record['errors'].append('client group kill: '+str(exc))
            try:
                process.wait(timeout=budget.remaining(2))
            except BaseException as exc:
                record['errors'].append('client reap: '+str(exc))
            for pipe in (process.stdout, process.stderr):
                try:
                    pipe.close()
                except BaseException as exc:
                    record['errors'].append('outer pipe close: '+str(exc))
        record['client_closed'] = process is None or process.poll() is not None
        record['sidecar_absent'] = False
        try:
            value = inspect(SIDECAR)
            if value is not None:
                require_sidecar(value, mounts)
                record['sidecar_remove_exit'] = control(['rm', '--force', SIDECAR]).returncode
            record['sidecar_absent'] = inspect(SIDECAR) is None
        except BaseException as exc:
            record['errors'].append('sidecar closure: '+str(exc))
        record['participant_restored'] = False
        try:
            value = participant()
            if value is not None and value['State']['Paused']:
                record['outer_unpause_attempted'] = True
                unpause = control(['unpause', session['container']])
                record['outer_unpause_exit'] = unpause.returncode
                record['outer_unpause_stderr'] = unpause.stderr[-1000:]
                value = participant()  # Client success alone never proves restoration.
            record['participant_restored'] = (value is not None and value['State']['Running']
                                               and not value['State']['Paused'])
            if not record['participant_restored']:
                record['errors'].append('participant restoration unproven')
        except BaseException as exc:
            record['errors'].append('participant restoration: '+str(exc))
        record['technical_valid'] &= (not record['errors'] and record['client_closed']
                                      and record['sidecar_absent'] and record['participant_restored']
                                      and not record['control_clients_unreaped'])

        def terminal_close():
            record['participant_terminal_closed'] = False
            try:
                value = participant()
                if value is not None:
                    record['participant_remove_exit'] = control(['rm', '--force', session['container']]).returncode
                record['participant_terminal_closed'] = participant() is None
            except BaseException as exc:
                record['errors'].append('exact participant terminal closure: '+str(exc))

        record['transport_bytes'] = written
        try:
            total = aggregate_bytes(roots, budget)
        except BaseException as exc:
            record['errors'].append('final aggregate measurement: '+str(exc)); total = None
        record['elapsed_seconds_including_cleanup'] = time.monotonic()-budget.started
        record['within_bounds'] = (total is not None and total+65536 <= LIMIT
                                  and record['elapsed_seconds_including_cleanup'] <= 600)
        record['technical_valid'] &= record['within_bounds'] and not record['errors']
        record['aggregate_before_result_bytes'] = total
        record['aggregate_including_result_bytes'] = total
        # All qualification failures precede fail-closed participant cleanup.
        # Reserve an extra 8KiB for cleanup diagnostics within the 64KiB receipt.
        if len(encoded(record)) > 65536-8192:
            record['technical_valid'] = False
            record['errors'].append('final receipt reserve exceeded')
        if not record['technical_valid']:
            terminal_close()
        record['elapsed_seconds_including_cleanup'] = time.monotonic()-budget.started
        if record['elapsed_seconds_including_cleanup'] > 600:
            record['technical_valid'] = False
            record['within_bounds'] = False
            record['errors'].append('inclusive deadline exceeded')
        # If the late clock/readback path fails, attempt only exact closure with
        # remaining time; never skip closure or pretend an exhausted call ran.
        if not record['technical_valid'] and not record.get('participant_terminal_closed'):
            terminal_close()
        if len(encoded(record)) > 65536:
            record['technical_valid'] = False
            record['errors'].append('final receipt reserve exceeded')
            if not record.get('participant_terminal_closed'):
                terminal_close()
        record['elapsed_seconds_including_cleanup'] = time.monotonic()-budget.started
        # Last mutation: account for the persisted receipt, including its own
        # decimal byte-count field, after all cleanup diagnostics and timings.
        if total is not None:
            for _ in range(5):
                record['aggregate_including_result_bytes'] = total+len(encoded(record))
        write_new(output/'result.json', record)
    print(json.dumps({'result': str(output/'result.json'), 'sha256': sha(output/'result.json'),
                      'technical_valid': record['technical_valid'], 'full_task_goal': False}))
    return 0 if record['technical_valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
