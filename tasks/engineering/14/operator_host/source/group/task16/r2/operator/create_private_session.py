#!/usr/bin/env python3
"""Manager-only fresh private author session; no native work or model dispatch."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT/'runtime/freezes/16R2-f5ca9a43723203d40bc31c7a32c3fe85fad0f649d097ca5c325f9bd4b2fbb1f8-runtime-b15fe350a44f471d'
FREEZE_SHA = '53fc567a074b31d5979444ba8ed7277fd6968a6252e3693ebb455ae4e964d86e'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_new(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--activation', type=Path, required=True)
    parser.add_argument('--activation-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if sha(args.activation) != args.activation_sha256:
        raise ValueError('activation transcript changed')
    grant = json.loads(args.activation.read_text())
    if (grant.get('sender') != '/root/runtime_slot_coordinator' or grant.get('status') != 'ACTIVATE'
            or grant.get('phase') != 'task16-private-author-setup' or not grant.get('message')):
        raise ValueError('actual scoped setup activation required')
    if sha(FREEZE/'freeze.json') != FREEZE_SHA:
        raise ValueError('frozen source changed')
    output = args.output.resolve()
    if ROOT/'evidence' not in output.parents or output.exists():
        raise ValueError('fresh task-owned evidence output required')
    spec = importlib.util.spec_from_file_location('private_author_manager_broker', ROOT/'runtime/broker.py')
    broker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(broker)
    frozen = json.loads((FREEZE/'freeze.json').read_text())
    if frozen['broker_code'] != broker.code_binding() or frozen['evaluator'] != broker.evaluator_binding():
        raise ValueError('frozen code changed')
    output.mkdir()
    started = time.monotonic()
    record = {'phase': 'private-author-setup', 'model_dispatched': False,
              'activation': {'path': str(args.activation), 'sha256': args.activation_sha256},
              'freeze': {'path': str(FREEZE/'freeze.json'), 'sha256': FREEZE_SHA},
              'started_at': datetime.now(timezone.utc).isoformat()}
    session = None
    try:
        session = broker.create(str(FREEZE))
        root, current = broker.engine.load_session(session['session'])
        if current != session:
            raise ValueError('session creation record mismatch')
        boundary = broker.engine.inspect_session(session)
        if list(Path(session['submission_root']).iterdir()) or list(Path(session['event_root']).iterdir()):
            raise ValueError('private-author session not pristine')
        if list((root/'operator').glob('exec-*')) or (root/'operator/authority').exists():
            raise ValueError('unexpected execution/authority history')
        purpose = root/'operator/private_author_authorization.json'
        write_new(purpose, {'session': session['session'], 'role': 'private_feasibility', 'no_model_dispatch': True})
        record.update(session=session, boundary=boundary, pristine_candidate_event=True,
                      purpose={'path': str(purpose), 'sha256': sha(purpose)},
                      elapsed_seconds=time.monotonic()-started, prepared=False)
        write_new(output/'created.json', record)
        print(json.dumps({'session': session['session'], 'record': str(output/'created.json'),
                          'sha256': sha(output/'created.json')}))
    except Exception as exc:
        record['error'] = type(exc).__name__+': '+str(exc)
        if session is not None:
            record['exact_owned_cleanup'] = broker.cleanup.close_exact(broker.engine, session)
        write_new(output/'failed.json', record)
        raise

if __name__ == '__main__':
    main()
