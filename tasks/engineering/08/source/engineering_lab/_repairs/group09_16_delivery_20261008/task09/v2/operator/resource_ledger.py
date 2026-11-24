"""Private transactional resource authority; never mount in a participant.

All native work is performed by the caller strictly between begin_* and finish_*.
The caller fixes the session, snapshots candidate inputs, and supplies only its
own minimal-worker output directory. No participant-supplied outcome is accepted.
"""
import contextlib
import fcntl
import hashlib
import hmac
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import secrets
import sys
import time
import uuid
sys.dont_write_bytecode = True

VERSION = 'delivery-20261008-r2'
IMAGE = 'sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8'
INPUTS = ('workpiece.FCStd', 'workpiece.step', 'workpiece.obj', 'rough.ngc', 'finish.ngc', 'timeline.csv', 'masks.csv', 'collision_ledger.csv')
PHYSICAL = ('workpiece.FCStd', 'rough.ngc', 'finish.ngc', 'collision_ledger.csv')
STOCK_OUTPUTS = ('cad_shape.brep', 'rough_stock.brep', 'rough_stock.stl', 'finish_stock.brep', 'finish_stock.stl')
LIMITS = {'stock_blanks_used': 2, 'path_runs_used': 3, 'export_attempts_used': 2}
CHARGES = {'allocate_blank': {'stock_blanks_used': 1}, 'path_started': {'path_runs_used': 1}, 'export_started': {'export_attempts_used': 1}}
PUBLIC_FILES = {'cad_shape.brep', 'rough_stock.brep', 'rough_stock.stl', 'finish_stock.brep', 'finish_stock.stl', 'native_config.json', 'freecad.log', 'geometry_stock.json', 'ffprobe.json', 'inspection.mp4'}
CHECKS = ('present', 'video_frames_match', 'video_timestamps_match', 'mask_pixels_match', 'stock_meshes_match', 'raw_frames_match')


def canonical(value): return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
def digest(value): return hashlib.sha256(canonical(value)).hexdigest()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(root):
    root = Path(root)
    if not root.is_dir() or root.is_symlink(): raise ValueError('ordinary artifact directory required')
    files = sorted(root.rglob('*'))
    if any(p.is_symlink() or (not p.is_file() and not p.is_dir()) for p in files): raise ValueError('unsafe artifact member')
    files = [p for p in files if p.is_file()]
    if len(files) > 500 or sum(p.stat().st_size for p in files) > 50 * 1024 * 1024: raise ValueError('artifact bounds exceeded')
    return {p.relative_to(root).as_posix(): sha(p) for p in files}


def input_hashes(revision):
    revision = Path(revision)
    if revision.is_symlink() or not revision.is_dir(): raise ValueError('ordinary revision directory required')
    result = {}
    for name in INPUTS:
        p = revision / name
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(revision.resolve()): raise ValueError('missing/unsafe revision input: ' + name)
        if p.stat().st_size > 30 * 1024 * 1024: raise ValueError('revision input exceeds bounds')
        result[name] = sha(p)
    return result


def binding_for(public, session_id, image_id, runtime_code_digest):
    public = Path(public).resolve()
    files = [{'path': p, 'sha256': h} for p, h in inventory(public).items()]
    if not session_id or image_id != IMAGE or not re.fullmatch('[0-9a-f]{64}', runtime_code_digest): raise ValueError('trusted runtime binding missing/invalid')
    here = Path(__file__).resolve().parent
    return {'task': 'SF5-09', 'version': VERSION, 'public_root': str(public),
            'public_tree_sha256': digest({'files': files}), 'session_id': session_id,
            'runtime': image_id, 'runtime_code_digest': runtime_code_digest,
            'evaluator_sha256': sha(here / 'evaluate.py'), 'geometry_goal_sha256': sha(here / 'geometry_goal.py'),
            'resource_ledger_sha256': sha(Path(__file__).resolve())}


class Ledger:
    def __init__(self, authority, binding, create=False):
        self.root = Path(authority).resolve()
        self.binding = dict(binding)
        self.public = Path(binding['public_root'])
        self.log = self.root / 'resource_ledger.jsonl'
        self.head = self.root / 'resource_head.json'
        self.keyfile = self.root / 'resource.key'
        if create:
            self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
            self.root.chmod(0o700)
        if not self.root.is_dir(): raise ValueError('resource authority absent')
        with self._lock():
            if not self.log.exists():
                if not create or self.head.exists() or self.keyfile.exists(): raise ValueError('resource authority absent/incomplete')
                fd = os.open(self.keyfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, 'wb') as stream:
                    stream.write(secrets.token_bytes(32)); stream.flush(); os.fsync(stream.fileno())
                self.key = self.keyfile.read_bytes()
                self._append([], 'init', limits=LIMITS)
            else:
                self.key = self.keyfile.read_bytes()
                self._read()

    @contextlib.contextmanager
    def _lock(self):
        with (self.root / 'resource.lock').open('a') as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            yield

    def _sign(self, payload):
        return {'payload': payload, 'signature': hmac.new(self.key, canonical(payload), hashlib.sha256).hexdigest()}

    def _read(self):
        if self.log.is_symlink() or self.head.is_symlink() or self.keyfile.is_symlink(): raise ValueError('unsafe resource authority')
        if self.log.stat().st_size > 2 * 1024 * 1024: raise ValueError('resource ledger exceeds bounds')
        raw = self.log.read_bytes()
        if not raw.endswith(b'\n'): raise ValueError('incomplete resource transaction')
        rows = [json.loads(line) for line in raw.splitlines()]
        if not 1 <= len(rows) <= 64: raise ValueError('resource ledger record count invalid')
        previous = None
        for seq, row in enumerate(rows):
            payload = row['payload']
            if not hmac.compare_digest(row['signature'], self._sign(payload)['signature']): raise ValueError('resource ledger signature invalid')
            if payload['seq'] != seq or payload['previous'] != previous or payload['binding'] != self.binding: raise ValueError('resource chain/binding invalid')
            previous = digest(row)
        head = json.loads(self.head.read_text())
        expected = self._sign({'seq': len(rows)-1, 'digest': previous})
        if head != expected: raise ValueError('resource ledger truncated/replayed or head mismatch')
        self._state(rows)
        return rows

    def _append(self, rows, action, **data):
        payload = {'seq': len(rows), 'previous': digest(rows[-1]) if rows else None,
                   'binding': self.binding, 'action': action, 'charged': CHARGES.get(action, {}),
                   'recorded_ns': time.time_ns(), **data}
        row = self._sign(payload)
        self._state(rows + [row])
        with self.log.open('ab') as stream:
            stream.write(canonical(row) + b'\n'); stream.flush(); os.fsync(stream.fileno())
        temp = self.root / ('head-' + uuid.uuid4().hex + '.tmp')
        with temp.open('xb') as stream:
            stream.write(canonical(self._sign({'seq': payload['seq'], 'digest': digest(row)})) + b'\n')
            stream.flush(); os.fsync(stream.fileno())
        os.replace(temp, self.head)
        return row

    def _event(self, stage):
        if stage == 'r0': return None
        if stage != 'r1': raise ValueError('stage must be r0 or r1')
        checkpoint = self.root / 'checkpoint.json'
        event = self.root / 'bulletin.json'
        seal = json.loads(checkpoint.read_text())
        signature = hmac.new((self.root / 'seal.key').read_bytes(), canonical(seal['payload']), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(signature, seal['signature']): raise ValueError('event checkpoint signature invalid')
        if seal['payload'].get('version') != VERSION: raise ValueError('event version mismatch')
        for k in ('session_id', 'runtime', 'runtime_code_digest', 'public_tree_sha256', 'evaluator_sha256', 'geometry_goal_sha256', 'resource_ledger_sha256'):
            if seal['payload'].get(k) != self.binding[k]: raise ValueError('event binding mismatch: ' + k)
        return {'bulletin_sha256': sha(event), 'checkpoint_sha256': sha(checkpoint)}

    def _state(self, rows):
        state = {'usage': {k: 0 for k in LIMITS}, 'blanks': {}, 'attempts': {}, 'released': {}, 'pending': None}
        for index, row in enumerate(rows):
            p = row['payload']; action = p['action']
            if p.get('charged') != CHARGES.get(action, {}): raise ValueError('incorrect resource charge')
            for k, v in CHARGES.get(action, {}).items():
                state['usage'][k] += v
                if state['usage'][k] > LIMITS[k]: raise ValueError('resource exhausted: ' + k)
            if action == 'init':
                if index != 0 or p.get('limits') != LIMITS: raise ValueError('invalid resource initialization')
                continue
            if index == 0: raise ValueError('resource initialization missing')
            stage, blank_id = p['stage'], p['blank_id']
            if stage not in ('r0', 'r1') or p['event'] != self._event(stage): raise ValueError('resource stage/event mismatch')
            if stage == 'r1' and 'r0' not in state['released']: raise ValueError('r1 precedes released r0')
            if action == 'allocate_blank':
                if state['pending'] or stage in state['released'] or blank_id in state['blanks']: raise ValueError('invalid blank allocation')
                if stage == 'r0' and any(b['stage'] == 'r1' for b in state['blanks'].values()): raise ValueError('r0 allocation after r1')
                state['blanks'][blank_id] = {'stage': stage, 'status': 'fresh', 'allocation': p}
                continue
            blank = state['blanks'].get(blank_id)
            if not blank or blank['stage'] != stage: raise ValueError('unknown/relabelled blank')
            attempt = p['attempt_id']
            if action in ('path_started', 'export_started'):
                if state['pending'] or attempt in state['attempts'] or stage in state['released']: raise ValueError('duplicate/concurrent/released action')
                if set(p['input_hashes']) != set(INPUTS): raise ValueError('incomplete action input binding')
                if action == 'path_started':
                    if blank['status'] not in ('fresh', 'retryable_zero_cut'): raise ValueError('blank cannot run another path')
                    if blank['status'] == 'retryable_zero_cut' and all(p['input_hashes'][n] == blank['path']['input_hashes'][n] for n in ('rough.ngc','finish.ngc')):
                        raise ValueError('exact action replay: zero-cut retry requires changed NC')
                    if any(a['action'] == action and all(a['input_hashes'][n] == p['input_hashes'][n] for n in ('workpiece.FCStd','rough.ngc','finish.ngc')) for a in state['attempts'].values()): raise ValueError('exact action replay is rejected')
                else:
                    if blank['status'] != 'path_ok': raise ValueError('export requires successful path')
                    if any(p['input_hashes'][n] != blank['path']['input_hashes'][n] for n in PHYSICAL): raise ValueError('physical path inputs changed before export')
                    if any(p['native_hashes'].get(n) != blank['path_result']['publish_files'].get(n) for n in STOCK_OUTPUTS): raise ValueError('physical stock changed before export')
                state['attempts'][attempt] = p; state['pending'] = attempt
                blank['status'] = 'running' if action == 'path_started' else 'exporting'
            elif action in ('path_finished', 'export_finished'):
                start = state['attempts'].get(attempt)
                if not start or state['pending'] != attempt or start['blank_id'] != blank_id or start['action'] != action.replace('finished', 'started'): raise ValueError('unmatched/replayed action completion')
                status = p['status']
                allowed = ('path_ok', 'retryable_zero_cut', 'scrapped', 'quarantined', 'HOLD') if action == 'path_finished' else ('released', 'export_failed', 'HOLD')
                if status not in allowed: raise ValueError('invalid action outcome')
                if action == 'path_finished':
                    blank['path'], blank['path_result'] = start, p
                    if status == 'path_ok' and not all(n in p['publish_files'] for n in STOCK_OUTPUTS): raise ValueError('successful path lacks native stock')
                elif status == 'released':
                    if stage in state['released']: raise ValueError('stage already released')
                    state['released'][stage] = {'start': start, 'finish': p, 'receipt': row}
                blank['status'] = 'path_ok' if status == 'export_failed' else status
                state['pending'] = None
            else: raise ValueError('unknown resource action')
        return state

    def _prevalidate(self, revision):
        hashes = input_hashes(revision)
        for module_name, filename in (('budget_guard', 'cad_guard.py'), ('budget_nc', 'strict_nc.py')):
            spec = importlib.util.spec_from_file_location(module_name, self.public / 'starter/tools' / filename)
            module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
            if filename == 'cad_guard.py': module.validate(Path(revision) / 'workpiece.FCStd')
            else:
                module.parse(Path(revision) / 'rough.ngc'); module.parse(Path(revision) / 'finish.ngc')
        return hashes

    def allocate_blank(self, stage):
        with self._lock():
            rows = self._read()
            return self._append(rows, 'allocate_blank', stage=stage, blank_id='blank-' + uuid.uuid4().hex, event=self._event(stage))

    def begin_path(self, stage, blank_id, revision):
        with self._lock():
            rows = self._read(); hashes = self._prevalidate(revision)
            return self._append(rows, 'path_started', stage=stage, blank_id=blank_id, event=self._event(stage),
                                attempt_id='path-' + uuid.uuid4().hex, input_hashes=hashes)

    def begin_export(self, stage, blank_id, revision):
        with self._lock():
            rows = self._read(); hashes = input_hashes(revision)
            return self._append(rows, 'export_started', stage=stage, blank_id=blank_id, event=self._event(stage),
                                attempt_id='export-' + uuid.uuid4().hex, input_hashes=hashes, native_hashes=inventory(Path(revision) / 'native'))

    def _worker(self, output, start):
        output = Path(output); hashes = inventory(output)
        native = json.loads((output / 'result.json').read_text())
        geometry = json.loads((output / 'geometry_stock.json').read_text())
        goal = json.loads((output / 'goal_check.json').read_text()) if (output / 'goal_check.json').is_file() else None
        if native.get('stage') != start['stage'] or native.get('input_hashes') != start['input_hashes']: raise ValueError('native attempt input/stage binding mismatch')
        if native.get('native') is not True or geometry.get('native') is not True: raise ValueError('native execution provenance absent')
        published = {}
        for name, expected in native.get('outputs', {}).items():
            if name in PUBLIC_FILES or re.fullmatch(r'inspection_\d{4}\.png|masks/mask_\d{4}\.png', name):
                if hashes.get(name) != expected: raise ValueError('worker output hash mismatch: ' + name)
                published[name] = expected
        published['result.json'] = hashes['result.json']
        return native, geometry, goal, published, {n: hashes[n] for n in ('result.json', 'geometry_stock.json', 'goal_check.json') if n in hashes}

    def _finish(self, attempt_id, worker_out, infrastructure_error, kind):
        with self._lock():
            rows = self._read(); state = self._state(rows); start = state['attempts'].get(attempt_id)
            if not start or state['pending'] != attempt_id or start['action'] != kind + '_started': raise ValueError('unknown/completed attempt')
            status, published, evidence, issues = 'HOLD', {}, {}, []
            try:
                if infrastructure_error: raise ValueError('infrastructure after commitment: ' + str(infrastructure_error))
                native, geometry, goal, published, evidence = self._worker(worker_out, start)
                issues = list(native.get('issues', [])) + list((goal or {}).get('issues', []))
                passed = native.get('passed') is True and goal is not None and goal.get('passed') is True
                if kind == 'export':
                    passed = passed and all(native.get('submitted_artifact_check', {}).get(k) is True for k in CHECKS)
                    status = 'released' if passed else 'export_failed'
                else:
                    collisions = any(any(marker in issue.lower() for marker in ('intersects', 'clearance below', 'collision', 'gouge')) for issue in geometry.get('issues', []))
                    stages = geometry.get('stock', {}).get('stages', {})
                    complete = set(stages) == {'rough', 'finish'}
                    removed = [stages[n].get('material_removed_mm3') for n in ('rough', 'finish')] if complete else []
                    zero = complete and all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= 1e-9 for v in removed)
                    zero = zero and geometry['stock'].get('initial_volume_mm3') == 82*58*18 and all(
                        abs(stages[n].get(k, -1)-82*58*18) <= 1e-9 for n in ('rough','finish') for k in ('before_volume_mm3','result_volume_mm3'))
                    safety = (goal or {}).get('collision_gouge_safety', {})
                    gouge = safety.get('complete') is True and safety.get('gouge') is True
                    safe = (safety.get('complete') is True and safety.get('gouge') is False) or zero
                    status = 'scrapped' if collisions or gouge else 'HOLD' if not safe else 'path_ok' if passed else 'retryable_zero_cut' if zero else 'quarantined' if complete else 'HOLD'
            except Exception as exc:
                issues = [str(exc)]; status = 'HOLD'
            row = self._append(rows, kind + '_finished', stage=start['stage'], blank_id=start['blank_id'], event=start['event'],
                               attempt_id=attempt_id, status=status, publish_files=published if status == 'path_ok' else {},
                               worker_evidence=evidence, issues=issues)
            return {'receipt': row, 'accepted': status in ('path_ok', 'released'), 'blank_status': status,
                    'publish_files': published if status == 'path_ok' else {}, 'issues': issues}

    def finish_path(self, attempt_id, worker_out, infrastructure_error=None):
        return self._finish(attempt_id, worker_out, infrastructure_error, 'path')

    def finish_export(self, attempt_id, worker_out, infrastructure_error=None):
        return self._finish(attempt_id, worker_out, infrastructure_error, 'export')

    def verify_submission(self, submission, phase, checkpoint_prefix=None):
        if phase not in ('checkpoint', 'final'): raise ValueError('invalid resource verification phase')
        with self._lock():
            rows = self._read(); state = self._state(rows)
            if state['pending']: raise ValueError('charged action is unresolved; HOLD')
            if checkpoint_prefix is not None:
                seq = checkpoint_prefix.get('seq')
                if type(seq) is not int or not 0 <= seq < len(rows) or digest(rows[seq]) != checkpoint_prefix.get('digest'): raise ValueError('checkpoint resource prefix changed')
            for stage in ('r0',) if phase == 'checkpoint' else ('r0', 'r1'):
                release = state['released'].get(stage)
                if not release: raise ValueError('no charged successful export for ' + stage)
                revision = Path(submission) / stage
                if input_hashes(revision) != release['start']['input_hashes']: raise ValueError('released inputs replaced/relabelled: ' + stage)
                if inventory(revision / 'native') != release['start']['native_hashes']: raise ValueError('released native artifact replaced/relabelled: ' + stage)
            return {'usage': state['usage'], 'prefix': {'seq': len(rows)-1, 'digest': digest(rows[-1])},
                    'release_receipts': {stage: digest(value['receipt']) for stage, value in state['released'].items()}}
