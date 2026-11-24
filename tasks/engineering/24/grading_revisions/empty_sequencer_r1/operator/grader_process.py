"""Trusted, bounded private-grader supervisor; never used as the solve timer."""
import datetime
import json
import pathlib
import re
import subprocess
import time
import uuid


def run_grader(image, candidate, evidence, session, owner, timeout=600,
               command=('sh', '/tests/test.sh'), test_overlay=None):
    """Run a pinned grader and stop/reap its exact CID on every acquired-CID path."""
    if not re.fullmatch(r'sha256:[a-f0-9]{64}', image):
        raise ValueError('grader requires immutable image ID')
    evidence = pathlib.Path(evidence)
    evidence.mkdir(parents=True, exist_ok=True)
    labels = {'replacement24.session': session, 'replacement24.owner': owner,
              'replacement24.role': 'private-grader'}
    name = 'replacement24-grade-' + session + '-' + uuid.uuid4().hex[:12]
    argv = ['docker', 'create', '--name', name]
    for key, value in labels.items():
        argv += ['--label', key + '=' + value]
    argv += ['--network', 'none', '--cpus', '2', '--memory', '3g',
             '--memory-swap', '3g', '--pids-limit', '256', '--cap-drop', 'ALL',
             '--cap-add', 'DAC_OVERRIDE', '--cap-add', 'DAC_READ_SEARCH',
             '--security-opt', 'no-new-privileges', '--mount',
             'type=bind,src=' + str(candidate) + ',dst=/workspace/submission,readonly',
             '--mount', 'type=bind,src=' + str(evidence) + ',dst=/logs/verifier']
    if test_overlay is None:
        raise ValueError('this versioned supervisor requires the hash-bound tests overlay')
    argv += ['--mount', 'type=bind,src=' + str(test_overlay) + ',dst=/tests,readonly', image, *command]
    receipt = {'schema': 'replacement24-grader-lifecycle/v1', 'session': session,
               'owner': owner, 'name': name, 'image': image, 'create_argv': argv,
               'timeout_seconds': timeout, 'started_utc':
               datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'cid': None, 'status': 'starting', 'reaped': False, 'events': []}
    receipt_path = evidence / 'grader_lifecycle.json'

    def save():
        receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')

    def call(args, seconds=30, check=True):
        return subprocess.run(args, check=check, capture_output=True, text=True,
                              timeout=seconds)

    def inspect_owned(cid):
        info = json.loads(call(['docker', 'inspect', cid]).stdout)[0]
        actual_labels = info['Config'].get('Labels') or {}
        if (info['Id'] != cid or info['Image'] != image or
                any(actual_labels.get(k) != v for k, v in labels.items())):
            raise RuntimeError('refusing operation on mismatched grader identity')
        return info

    save()
    deadline = time.monotonic() + timeout
    try:
        cid = call(argv).stdout.strip()
        if not re.fullmatch(r'[a-f0-9]{64}', cid):
            raise RuntimeError('Docker did not return a complete grader CID')
        receipt['cid'] = cid
        receipt['status'] = 'created'
        save()  # Persist full CID before any native process starts.
        info = inspect_owned(cid)
        receipt['host_config'] = {k: info['HostConfig'][k] for k in
                                 ('Memory', 'MemorySwap', 'NanoCpus', 'PidsLimit', 'NetworkMode')}
        if receipt['host_config']['Memory'] != 3221225472 or receipt['host_config']['MemorySwap'] != 3221225472:
            raise RuntimeError('grader memory/swap isolation mismatch')
        call(['docker', 'start', cid])
        receipt['status'] = 'running'
        save()
        waited = call(['docker', 'wait', cid], seconds=max(0.01, deadline-time.monotonic()))
        receipt['exit_code'] = int(waited.stdout.strip())
        receipt['status'] = 'completed'
    except subprocess.TimeoutExpired as error:
        receipt['status'] = 'timed_out'
        receipt['error'] = str(error)
    except Exception as error:
        receipt['status'] = 'infrastructure_error'
        receipt['error'] = str(error)
    finally:
        cid = receipt['cid']
        # A Docker-client create timeout can occur after the daemon created it.
        # Recover by our unique name, then require all exact ownership labels.
        if not cid:
            try:
                recovered = call(['docker', 'inspect', name], check=False)
                if recovered.returncode == 0:
                    potential = json.loads(recovered.stdout)[0]['Id']
                    inspect_owned(potential)
                    cid = potential
                    receipt['cid'] = cid
                    receipt['events'].append({'action': 'recover_created_cid', 'cid': cid})
                    save()
                elif 'No such object' not in recovered.stderr:
                    raise RuntimeError('could not establish whether grader creation occurred')
            except Exception as error:
                receipt['cleanup_error'] = str(error)
                receipt['status'] = 'infrastructure_error'
        if cid:
            try:
                info = inspect_owned(cid)
                if info['State']['Running']:
                    receipt['events'].append({'action': 'stop', 'cid': cid})
                    save()
                    # A failed stop is followed by an identity recheck before kill.
                    try:
                        call(['docker', 'stop', '--time', '2', cid], seconds=10)
                    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
                        pass
                    info = inspect_owned(cid)
                    if info['State']['Running']:
                        receipt['events'].append({'action': 'kill', 'cid': cid})
                        save()
                        call(['docker', 'kill', cid], seconds=10)
                        info = inspect_owned(cid)
                if info['State']['Running']:
                    raise RuntimeError('grader remained running; refusing premature removal')
                receipt['stopped_state'] = info['State']
                receipt['events'].append({'action': 'verified_stopped', 'cid': cid})
                try:
                    logs = call(['docker', 'logs', cid], seconds=20)
                    (evidence / 'verifier.stdout.log').write_text(logs.stdout)
                    (evidence / 'verifier.stderr.log').write_text(logs.stderr)
                except Exception as error:
                    # Diagnostics must never prevent exact-CID reaping.
                    receipt['logs_error'] = str(error)
                    receipt['status'] = 'infrastructure_error'
                save()
                call(['docker', 'rm', cid], seconds=20)
                receipt['events'].append({'action': 'remove', 'cid': cid})
                absent = call(['docker', 'ps', '-a', '--no-trunc', '--format', '{{.ID}}',
                               '--filter', 'id=' + cid], seconds=20)
                if absent.stdout.strip():
                    raise RuntimeError('grader still listed after removal')
                receipt['reaped'] = True
            except Exception as error:
                receipt['cleanup_error'] = str(error)
                receipt['status'] = 'infrastructure_error'
        receipt['ended_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        save()
    return receipt
