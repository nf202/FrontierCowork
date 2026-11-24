"""Read-only terminal settlement and sanitized control metadata; no candidate reads."""
import fcntl
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SESSION = '85be9bfc01ac4223a80e63e19df2aa96'
ROOT = HERE / 'runtime_r3/sessions' / SESSION
OUT = HERE / 'dispatch/astra09_run01'
TERMINAL = HERE.parent.parent / 'review/astra09_terminal_dispatch_snapshot.json'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def ref(path):
    return {'path': str(path), 'sha256': sha(path)}

def command(argv):
    result = subprocess.run(argv, capture_output=True, text=True, timeout=15)
    if result.returncode:
        raise RuntimeError(repr(argv) + ': ' + result.stderr[-1000:])
    return result.stdout

def write_new(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')

def main():
    assert sha(TERMINAL) == 'c20164422638a2aae500a0877421b5e0dbcfb5fb678b1dcd50b96f6409f14521'
    terminal = json.loads(TERMINAL.read_text())
    assert terminal['session'] == SESSION and terminal['status'].startswith('TERMINAL_')
    name = 'delivery-' + SESSION
    with (ROOT / 'operator/broker.lock').open('rb') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        inspected = json.loads(command(['docker', 'inspect', name]))[0]
        assert inspected['Id'] == terminal['container_id']
        assert inspected['Config']['Labels']['delivery-broker'] == SESSION
        top = command(['docker', 'top', name, '-eo', 'pid,ppid,user,stat,comm'])
        processes = [line.split() for line in top.splitlines()[1:] if line.strip()]
        assert len(processes) == 1 and processes[0][-1] == 'sleep', processes
        host = command(['ps', '-axo', 'pid=,ppid=,command='])
        clients = [line for line in host.splitlines() if SESSION in line and
                   ('broker.py' in line or 'docker exec' in line)]
        assert not clients, clients
        native_names = command(['docker', 'ps', '--filter', 'label=task09-native-worker', '--format', '{{.Names}}']).splitlines()
        owned_native = []
        for worker in native_names:
            data = json.loads(command(['docker', 'inspect', worker]))[0]
            if any(str(ROOT) in mount.get('Source', '') for mount in data['Mounts']):
                owned_native.append(worker)
        assert not owned_native, owned_native
        authority = ROOT / 'operator/authority'
        ledger = authority / 'resource_ledger.jsonl'
        rows = [json.loads(line) for line in ledger.read_text().splitlines()]
        allowed = ('seq', 'action', 'charged', 'recorded_ns', 'stage', 'blank_id', 'attempt_id', 'status', 'event')
        chronology = [{key: row['payload'][key] for key in allowed if key in row['payload']} for row in rows]
        pending = set()
        usage = {}
        for row in chronology:
            for key, amount in row.get('charged', {}).items():
                usage[key] = usage.get(key, 0) + amount
            if row['action'] in ('path_started', 'export_started'):
                pending.add(row['attempt_id'])
            if row['action'] in ('path_finished', 'export_finished'):
                pending.remove(row['attempt_id'])
        assert not pending
        event_refs = [ref(authority / member) for member in ('checkpoint.json', 'bulletin.json')]
        event_refs.append(ref(ROOT / 'event/bulletin_receipt.json'))
        checkpoint = json.loads((authority / 'checkpoint.json').read_text())
        event_meta = {key: value for key, value in checkpoint.get('payload', {}).items()
                      if key in ('session_id', 'version', 'recorded_ns', 'issued_at', 'created_at', 'timestamp', 'event_id')}
        now = datetime.now(timezone.utc).isoformat()
        projection = {'schema': 'task09-terminal-control-metadata/v1', 'session': SESSION,
            'recorded_at': now, 'terminal_dispatch': ref(TERMINAL), 'ledger': ref(ledger),
            'resource_head': ref(authority / 'resource_head.json'), 'chronology': chronology,
            'charged_counts': usage, 'pending_attempts': [], 'event_receipts': event_refs,
            'checkpoint_metadata': event_meta, 'candidate_content_read': False,
            'signature_verification': 'Deferred to exact independent frozen final evaluator; no key read here.'}
        projection_path = OUT / 'terminal_control_metadata.json'
        write_new(projection_path, projection)
        settled = {'schema': 'task09-terminal-settlement/v1', 'session': SESSION,
            'status': 'TERMINAL_NO_INFLIGHT', 'no_inflight': True, 'recorded_at': now,
            'terminal_dispatch': ref(TERMINAL), 'control_metadata': ref(projection_path),
            'container_id': inspected['Id'], 'container_name': name,
            'participant_state': inspected['State'], 'participant_processes': top,
            'host_matching_clients': clients, 'session_native_workers': owned_native,
            'broker_lock_nonblocking_exclusive_acquired': True, 'ledger_pending_attempts': [],
            'candidate_content_read': False, 'candidate_or_authority_mutated': False,
            'candidate_event_authority_public_inventories': 'Independent grader captures under frozen lock/pause before and after grade.',
            'trace_settlement_evidence': {'sender': '/root/workforce_coordinator60/wave2_trace_auditor',
                'message': 'All 20 fixed endpoint calls plus 30 polls are complete and serial; final tool trace audit is separate.'}}
        settled_path = OUT / 'terminal_settled.json'
        write_new(settled_path, settled)
    print(json.dumps({'settled': ref(settled_path), 'metadata': ref(projection_path)}, indent=2))

if __name__ == '__main__':
    main()
