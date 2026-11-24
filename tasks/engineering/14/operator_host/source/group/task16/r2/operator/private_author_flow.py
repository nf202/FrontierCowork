#!/usr/bin/env python3
"""Private r0 assembly and issued-event suffix; manager owns runtime and grading.

Never use on a model candidate. Prepare requires a fresh empty private-author
session. Checkpoint/final commands are emitted, not executed by this harness.
Only `suffix --lease ...` launches one specifically leased native sidecar.
"""
import argparse
import ast
from contextlib import contextmanager
import fcntl
import hashlib
import hmac
import importlib.util
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess
import sys
import time

import evaluate
import artifact_bounds

ROOT = Path(__file__).resolve().parents[1]
IMAGE = evaluate.IMAGE
CODE = ('author_finish.py', 'make_witness.py', 'make_inspection.py',
        'author_construction.py', 'native/target_geometry.py', 'native/machining.py')
CANDIDATE_LIMIT = artifact_bounds.NON_MASK_LIMIT + sum(artifact_bounds.mask_archive_limit(n) for n in artifact_bounds.MASK_FRAMES.values())
TOTAL_LIMIT = CANDIDATE_LIMIT + 32 * 1024 * 1024


def load_runtime():
    spec = importlib.util.spec_from_file_location('task16_private_author_runtime', ROOT/'runtime/broker.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def write_new(path, data):
    with path.open('x') as handle:
        handle.write(json.dumps(data, indent=2, sort_keys=True)+'\n')


def plain_file(path):
    if not path.is_file() or path.is_symlink():
        raise ValueError('required ordinary file: '+str(path))
    return evaluate.sha(path)


def context(session_id, revision):
    if not re.fullmatch(r'[0-9a-f]{32}', session_id) or not re.fullmatch(r'v[1-9][0-9]*', revision):
        raise ValueError('exact private session id and version required')
    runtime = load_runtime()
    session_root, session = runtime.engine.load_session(session_id)
    purpose = session_root/'operator/private_author_authorization.json'
    if json.loads(purpose.read_text()) != {'session': session_id, 'role': 'private_feasibility', 'no_model_dispatch': True}:
        raise ValueError('manager private-author purpose marker required')
    if session.get('model_scored') is not False or list((session_root/'operator').glob('exec-*')):
        raise ValueError('never use a dispatched/model-active session for private authoring')
    if session['task'] != '16R2' or session.get('image_id', IMAGE) != IMAGE:
        raise ValueError('wrong task/image for private author session')
    public = Path(session['public_root']).resolve()
    freeze_path = public.parent/'freeze.json'
    frozen = json.loads(freeze_path.read_text())
    runtime.core.require_code_binding(frozen)
    if frozen['evaluator'] != runtime.evaluator_binding():
        raise ValueError('frozen evaluator differs from actual private checker')
    sources = evaluate.inventory(public)
    if evaluate.public_digest(sources) != session['public_digest']:
        raise ValueError('frozen public bytes changed')
    candidate = Path(session['submission_root']).resolve()/'output'
    if candidate.is_symlink() or (candidate.exists() and not candidate.is_dir()):
        raise ValueError('ordinary persistent output directory required')
    # Any final-scoring attempt permanently closes author mutation authority.
    if list((session_root/'operator').glob('final-*')):
        raise ValueError('never alter a candidate after a final scoring attempt')
    flow = ROOT/'evidence'/('private_author_flow_'+revision+'_'+session_id)
    binding = {'session': session_id, 'public_root': str(public),
               'public_digest': session['public_digest'], 'freeze_sha256': plain_file(freeze_path),
               'runtime_code': runtime.code_binding(), 'evaluator': runtime.evaluator_binding(),
               'harness_sha256': plain_file(Path(__file__).resolve()),
               'private_author_purpose_sha256': plain_file(purpose)}
    return runtime, session_root, session, public, candidate, flow, binding


def input_sources():
    cam = ROOT/'evidence/author_v4'
    media = ROOT/'evidence/author_v8'
    cam_report = json.loads((cam/'author_witness_evidence.json').read_text())
    media_run = json.loads((media/'media_c_run.json').read_text())
    publication = json.loads((media/'media_publication.json').read_text())
    if any(cam_report.get('stock_'+str(i), {}).get('passed') is not True for i in range(6)):
        raise ValueError('six-stock native CAM prerequisite not satisfied')
    if (media_run.get('exit_code') != 0 or media_run.get('failure') is not None
            or media_run.get('container_closed') is not True
            or publication.get('reference_integrity', {}).get('generator_provenance_verified') is not True):
        raise ValueError('completed, published and validated media prerequisite not satisfied')
    result = {}
    for name in evaluate.required_files(False):
        source = (media if name in ('r0/inspection.mkv', 'r0/masks.npz') else cam)/'submission'/name
        result[name] = {'source': str(source), 'sha256': plain_file(source)}
    if len(result) != 17:
        raise ValueError('baseline contract changed; review a new flow version')
    return result, {str(path): plain_file(path) for path in (
        cam/'author_witness_evidence.json', cam/'cam_run.json',
        media/'media_c_run.json', media/'media_publication.json')}


def prepare(session_id, revision):
    runtime, session_root, session, public, candidate, flow, binding = context(session_id, revision)
    runtime.engine.inspect_session(session)
    if (candidate.exists() and evaluate.inventory(candidate, candidate=True)) or list(Path(session['event_root']).iterdir()):
        raise ValueError('private author preparation requires empty candidate and event')
    if list((session_root/'operator').glob('checkpoint-*')) or (session_root/'operator/authority').exists():
        raise ValueError('fresh uncheckpointed private-author session required')
    source_map, prerequisite_reports = input_sources()
    integrity = evaluate.validate_reference(public, evaluate.inventory(public))
    if sum(Path(row['source']).stat().st_size for row in source_map.values()) > CANDIDATE_LIMIT:
        raise ValueError('baseline would exceed the candidate cap')
    flow.mkdir(mode=0o700)  # Existing success or failure is never overwritten.
    write_new(flow/'prepare_started.json', {'binding': binding, 'private_author_only': True})
    try:
        author = flow/'author'
        for name in CODE:
            source, target = ROOT/'operator'/name, author/name
            raw = source.read_bytes()
            ast.parse(raw, filename=str(source))
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(0o444)
        candidate.mkdir(mode=0o777, exist_ok=True)
        candidate.chmod(0o777)
        for name, row in source_map.items():
            source, target = Path(row['source']), candidate/name
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise ValueError('candidate changed during baseline assembly')
            shutil.copy2(source, target)
            if plain_file(source) != row['sha256'] or plain_file(target) != row['sha256']:
                raise ValueError('baseline source/copy changed')
        baseline = evaluate.inventory(candidate, candidate=True)
        if baseline != {name: row['sha256'] for name, row in source_map.items()}:
            raise ValueError('private baseline contains unplanned products')
        prior = ROOT/'evidence/native_author_probe_v1'
        prior_files = {f'stock_{slot}/{name}': plain_file(prior/f'stock_{slot}'/name)
                       for slot in (3, 4, 5) for name in ('part.FCStd', 'part.step')}
        author_files = {name: plain_file(author/name) for name in CODE}
        for directory in sorted((p for p in author.rglob('*') if p.is_dir()), reverse=True):
            directory.chmod(0o555)
        author.chmod(0o555)
        state = {'schema': 'sf5-16r2-private-authenticated-flow/v1', 'private_author_only': True,
                 'model_scored': False, 'binding': binding, 'baseline': baseline,
                 'baseline_sources': source_map, 'prerequisite_reports': prerequisite_reports,
                 'reference_integrity': integrity, 'author_files': author_files,
                 'prior_root': str(prior), 'prior_files': prior_files,
                 'native_reference_sha256': plain_file(ROOT/'operator/reference/inspection_truth.npz'),
                 'checkpoint_command': [sys.executable, str(ROOT/'runtime/broker.py'), 'checkpoint', '--session', session_id],
                 'suffix_command': [sys.executable, str(Path(__file__).resolve()), 'suffix', '--session', session_id,
                                    '--revision', revision, '--lease', '<actual-coordinator-lease>'],
                 'final_command': [sys.executable, str(ROOT/'runtime/broker.py'), 'grade_final', '--session', session_id],
                 'external_grades_are_manager_operations': True, 'full_task_goal': False}
        write_new(flow/'prepared.json', state)
        print(json.dumps({'flow': str(flow), 'baseline_files': len(baseline),
                          'checkpoint_command': state['checkpoint_command'], 'native_launched': False}))
    except Exception as exc:
        write_new(flow/'prepare_failed.json', {'error': type(exc).__name__+': '+str(exc),
                                              'preserved_partial_candidate': True, 'native_launched': False})
        raise


def accepted_checkpoint(session_root, session, state, candidate):
    authority = session_root/'operator/authority'
    receipt = authority/'checkpoint.json'
    released_receipt = Path(session['event_root'])/'checkpoint_receipt.json'
    event = Path(session['event_root'])/'supplier_event.json'
    sealed = json.loads(receipt.read_text())
    expected = hmac.new((authority/'seal.key').read_bytes(), evaluate.canonical(sealed['payload']), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, sealed['signature']) or receipt.read_bytes() != released_receipt.read_bytes():
        raise ValueError('only the genuine host-issued receipt is permitted')
    baseline = evaluate.inventory(candidate, candidate=True)
    if baseline != state['baseline'] or sealed['payload']['r0_hashes'] != baseline:
        raise ValueError('protected baseline differs from the genuine checkpoint')
    if (sealed['payload']['session_id'] != state['binding']['session']
            or sealed['payload']['public_digest'] != state['binding']['public_digest']
            or sealed['payload']['image_id'] != IMAGE
            or sealed['payload']['runtime_code_digest'] != hashlib.sha256(evaluate.canonical(state['binding']['runtime_code'])).hexdigest()
            or sealed['payload']['checker_code'] != evaluate.checker_binding()
            or event.read_bytes() != (authority/'supplier_event.json').read_bytes()
            or json.loads(event.read_text()) != evaluate.EVENT):
        raise ValueError('checkpoint authority/source/evaluator/event identity changed')
    accepted = []
    for attempt in sorted((session_root/'operator').glob('checkpoint-*')):
        result = attempt/'grading/evaluation.json'
        if result.is_file():
            value = json.loads(result.read_text())
            if (value.get('checkpoint_accepted') is True and value.get('goal') is False
                    and value.get('issues') == [] and value.get('binding') == sealed['payload']):
                accepted.append(str(result))
    if not accepted:
        raise ValueError('actual successful external checkpoint evidence required')
    return event, released_receipt, {'accepted_evaluations': accepted, 'receipt_sha256': plain_file(receipt),
                                     'event_sha256': plain_file(event)}


def bounded_sidecar(argv, name, output, candidate):
    """Trusted fixed author program: 520s inner + <=15s cleanup, 2MiB logs."""
    started = time.monotonic()
    record = {'container': name, 'argv': argv, 'start_epoch': time.time(),
              'inner_limit_seconds': 520, 'inclusive_limit_seconds': 540,
              'candidate_limit_bytes': CANDIDATE_LIMIT, 'total_output_limit_bytes': TOTAL_LIMIT,
              'log_limit_bytes': 2*1024*1024, 'authority_mounted': False, 'full_task_goal': False}
    failure, written, next_check = None, 0, 0
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        with (output/'stdout.txt').open('xb') as stdout, (output/'stderr.txt').open('xb') as stderr:
            streams = selectors.DefaultSelector()
            for pipe, destination in ((process.stdout, stdout), (process.stderr, stderr)):
                os.set_blocking(pipe.fileno(), False)
                streams.register(pipe, selectors.EVENT_READ, destination)
            while streams.get_map() or process.poll() is None:
                elapsed = time.monotonic()-started
                if elapsed > 520:
                    failure = 'inner deadline'; break
                if elapsed >= next_check:
                    candidate_bytes = sum(p.stat().st_size for p in candidate.rglob('*') if p.is_file())
                    output_bytes = sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
                    if candidate_bytes > CANDIDATE_LIMIT or candidate_bytes+output_bytes > TOTAL_LIMIT:
                        failure = 'trusted author output bound'; break
                    next_check = elapsed+1
                if not streams.get_map() and process.poll() is None:
                    time.sleep(.05)
                for key, _ in streams.select(.05):
                    chunk = os.read(key.fileobj.fileno(), 65536)
                    if not chunk:
                        streams.unregister(key.fileobj); key.fileobj.close(); continue
                    remaining = 2*1024*1024-written
                    key.data.write(chunk[:remaining]); key.data.flush()
                    written += min(remaining, len(chunk))
                    if len(chunk) > remaining:
                        failure = 'log bound'; break
                if failure: break
            streams.close()
    except Exception as exc:
        failure = type(exc).__name__+': '+str(exc)
    finally:
        try:
            inspect = subprocess.run(['docker', 'inspect', name], capture_output=True, text=True, timeout=3)
            if inspect.returncode == 0:
                actual = json.loads(inspect.stdout)[0]
                if actual['Config'].get('Labels', {}).get('task16r2-private-author') != name.rsplit('-', 1)[1]:
                    raise ValueError('owned author label mismatch; no removal')
                removed = subprocess.run(['docker', 'rm', '--force', name], capture_output=True, text=True, timeout=5)
                record['remove'] = {'exit_code': removed.returncode, 'stderr': removed.stderr}
            elif any(word in inspect.stderr.lower() for word in ('no such object', 'no such container')):
                record['remove'] = {'already_absent': True}
            else:
                raise ValueError('owned author state unproven; no broad cleanup')
        except Exception as exc:
            record['remove'] = {'error': type(exc).__name__+': '+str(exc)}
        if process.poll() is None:
            process.kill()
            try: process.wait(timeout=2)
            except subprocess.TimeoutExpired: record['client_reap_timeout'] = True
        try:
            check = subprocess.run(['docker', 'inspect', name], capture_output=True, text=True, timeout=3)
            record['container_absent'] = check.returncode != 0 and any(
                word in check.stderr.lower() for word in ('no such object', 'no such container'))
            record['absence_stderr'] = check.stderr
        except subprocess.TimeoutExpired:
            record['container_absent'] = False
        record.update(exit_code=process.poll(), failure=failure, elapsed_seconds=time.monotonic()-started,
                      recorded_log_bytes=written,
                      candidate_bytes=sum(p.stat().st_size for p in candidate.rglob('*') if p.is_file()),
                      private_report_bytes=sum(p.stat().st_size for p in output.rglob('*') if p.is_file()))
        write_new(output/'run.json', record)
    if failure or process.returncode or not record.get('container_absent'):
        raise RuntimeError('private suffix did not complete with exact owned closure')
    return record


@contextmanager
def paused_participant(engine, session, output):
    """Even an applied pause whose client fails must enter restoration."""
    lifecycle={'container':session['container'],'pause_attempted':False,'pause_confirmed':False,
               'unpause_attempted':False,'unpause_confirmed':False}
    restore_error=None
    try:
        lifecycle['pause_attempted']=True
        try:
            engine.checked(['pause',session['container']],timeout=10)
            lifecycle['pause_confirmed']=True
        except Exception as exc:
            lifecycle['pause_error']=type(exc).__name__+': '+str(exc)
            raise
        yield
    finally:
        lifecycle['unpause_attempted']=True
        try:
            engine.checked(['unpause',session['container']],timeout=10)
            lifecycle['unpause_confirmed']=True
        except Exception as exc:
            lifecycle['unpause_error']=type(exc).__name__+': '+str(exc)
            restore_error=exc
        write_new(output/'participant_pause_lifecycle.json',lifecycle)
        if restore_error is not None:
            raise RuntimeError('participant restoration unproven; manager must resolve exact owned session') from restore_error


def suffix(session_id, revision, lease):
    if not lease.strip() or len(lease) > 256 or lease.startswith('<'):
        raise ValueError('record an actual manager/coordinator lease identifier')
    runtime, session_root, session, public, candidate, flow, binding = context(session_id, revision)
    state = json.loads((flow/'prepared.json').read_text())
    if state['binding'] != binding or not state.get('private_author_only'):
        raise ValueError('prepared private author binding changed')
    runtime.engine.inspect_session(session)
    event, receipt, checkpoint = accepted_checkpoint(session_root, session, state, candidate)
    author = flow/'author'
    for name, value in state['author_files'].items():
        if plain_file(author/name) != value or plain_file(ROOT/'operator'/name) != value:
            raise ValueError('private author dependency changed: '+name)
    prior = Path(state['prior_root'])
    for name, value in state['prior_files'].items():
        if plain_file(prior/name) != value:
            raise ValueError('prior CAD changed: '+name)
    reference = ROOT/'operator/reference/inspection_truth.npz'
    if plain_file(reference) != state['native_reference_sha256']:
        raise ValueError('private inspection reference changed')
    output = flow/'suffix'
    output.mkdir(mode=0o777)  # Refuse retries over either success or failure.
    output.chmod(0o777)
    (output/'private_reports').mkdir(mode=0o777)
    (output/'private_reports').chmod(0o777)
    name = 'task16r2-private-suffix-'+revision+'-'+session_id
    existing = subprocess.run(['docker', 'inspect', name], capture_output=True, text=True, timeout=3)
    if existing.returncode == 0 or not any(word in existing.stderr.lower() for word in ('no such object', 'no such container')):
        raise ValueError('exact sidecar name must be proven absent before launch')
    command = ['/author/author_finish.py', '--public', '/public', '--submission', '/work/output',
               '--reference', '/reference', '--event', '/issued/supplier_event.json',
               '--receipt', '/issued/checkpoint_receipt.json', '--prior-cad', '/prior']
    mounted = {'/author/'+p: value for p, value in state['author_files'].items()}
    mounted.update({'/prior/'+p: value for p, value in state['prior_files'].items()})
    mounted.update({'/reference/inspection_truth.npz': state['native_reference_sha256'],
                    '/issued/supplier_event.json': plain_file(event), '/issued/checkpoint_receipt.json': plain_file(receipt)})
    mounted.update({'/public/'+p: value for p, value in evaluate.inventory(public).items()})
    mounted.update({'/work/output/'+p: value for p, value in state['baseline'].items()})
    bootstrap = ("import ast,hashlib,json,pathlib,sys; expected=json.loads(sys.argv[1]); command=json.loads(sys.argv[2]); "
                 "bad=[p for p,v in expected.items() if hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()!=v]; "
                 "assert not bad,repr(bad); print('PRIVATE_AUTHOR_MOUNTED_BYTES_VERIFIED',flush=True); "
                 "[ast.parse(pathlib.Path(p).read_bytes(),filename=p) for p in expected if p.startswith('/author/') and p.endswith('.py')]; "
                 "sys.path.insert(0,'/author'); sys.argv=command; "
                 "exec(compile(pathlib.Path(command[0]).read_bytes(),command[0],'exec'),{'__name__':'__main__','__file__':command[0]})")
    argv = ['docker', 'run', '--rm', '--pull=never', '--name', name, '--label=task16r2-private-author='+session_id,
            '--platform=linux/arm64', '--network=none', '--read-only', '--user=65534:65534', '--cap-drop=ALL',
            '--security-opt=no-new-privileges', '--cpus=1', '--memory=1g', '--pids-limit=256',
            '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=268435456,mode=1777',
            '--env=HOME=/tmp/private-author', '--env=QT_QPA_PLATFORM=offscreen', '--env=PYTHONDONTWRITEBYTECODE=1',
            '--env=OMP_NUM_THREADS=1', '--env=OPENBLAS_NUM_THREADS=1']
    for source, target, readonly in ((author, '/author', True), (public, '/public', True),
            (output/'private_reports', '/work', False), (candidate, '/work/output', False),
            (candidate/'r0', '/work/output/r0', True),
            (reference, '/reference/inspection_truth.npz', True), (event, '/issued/supplier_event.json', True),
            (receipt, '/issued/checkpoint_receipt.json', True)):
        argv += ['--mount', 'type=bind,src='+str(source)+',dst='+target+(',readonly' if readonly else '')]
    for relative in state['prior_files']:
        argv += ['--mount', 'type=bind,src='+str(prior/relative)+',dst=/prior/'+relative+',readonly']
    argv += ['--entrypoint=/usr/bin/python3', IMAGE, '-c', bootstrap, json.dumps(mounted, sort_keys=True), json.dumps(command)]
    write_new(output/'started.json', {'lease': lease, 'argv': argv, 'checkpoint': checkpoint,
                                    'mounted_input_sha256': mounted, 'signing_authority_mounted': False})
    runtime.core._clear_background(session)
    with paused_participant(runtime.engine,session,output):
        record = bounded_sidecar(argv, name, output, candidate)
        final_inventory = evaluate.inventory(candidate, candidate=True)
        if {k: v for k, v in final_inventory.items() if k.startswith('r0/')} != state['baseline']:
            raise ValueError('native author suffix changed protected r0')
        if not set(evaluate.required_files(True)).issubset(final_inventory):
            raise ValueError('private suffix omitted required final artifacts')
        evaluate.validate_manifest(public, candidate, evaluate.inventory(public), final_inventory)
        write_new(output/'author_completed.json', {'private_author_only': True, 'checkpoint': checkpoint,
                  'protected_r0_unchanged': True, 'candidate_inventory': final_inventory,
                  'candidate_bytes': sum(p.stat().st_size for p in candidate.rglob('*') if p.is_file()),
                  'owned_sidecar_absent': record['container_absent'], 'full_task_goal': False,
                  'external_final_command': state['final_command']})
    print(json.dumps({'flow': str(flow), 'private_suffix_completed': True,
                      'full_task_goal': False, 'final_command': state['final_command']}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('prepare', 'suffix'))
    parser.add_argument('--session', required=True)
    parser.add_argument('--revision', required=True)
    parser.add_argument('--lease', default='')
    args = parser.parse_args()
    runtime = load_runtime()
    session_root, _ = runtime.engine.load_session(args.session)
    with (session_root/'operator/broker.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.stage == 'prepare': prepare(args.session, args.revision)
        else: suffix(args.session, args.revision, args.lease)


if __name__ == '__main__':
    main()
