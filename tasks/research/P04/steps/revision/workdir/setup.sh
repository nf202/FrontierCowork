#!/bin/bash
# r2 standard-Harbor stage adapter (2026-11-19), replaces the business_stage-only exit-78 stub.
# Runs as the step agent user (research, uid 1000) under stock Harbor; see protocol/r2_standard_harbor_adapter.json.
# Not a business_stage host hook: no nonce/budget proof/attestation; receipt says so explicitly.
set -euo pipefail
exec "${R2_PYTHON:-/usr/bin/python3}" -I - <<'R2_ADAPTER_PY'
import json as _json
CONFIG = _json.loads(r"""{
 "task": "P04",
 "event_id": "P04-BR1-C9-C13",
 "payload": [
  {
   "target": "/work/input/update/official/000674-2024.json",
   "sha256": "e67befd67bf67f7fc70154054f7d43c18ac38dd237287e05fd44072aec21e5e5",
   "bytes": 6487
  },
  {
   "target": "/work/input/update/official/000703-2024.json",
   "sha256": "a2d9ad6cd3b973f9fb673664c72ed1a797b6cd0e4428654449a00e157a1a5b50",
   "bytes": 2159
  },
  {
   "target": "/work/input/update/official/000828-2024.json",
   "sha256": "032645d0893806a09e9f4c351859d23423029ba402668d5c59a30bc7f68c4393",
   "bytes": 2607
  },
  {
   "target": "/work/input/update/official/001027-2024.json",
   "sha256": "9f092e0c46edaf387b6235ae772e1466d70f376da0cce1a70295d7c28c8b9e02",
   "bytes": 1943
  },
  {
   "target": "/work/input/update/official/001145-2024.json",
   "sha256": "83918a59f3f803a16eb596fdaf817ed4114135f9baed9dde7c96d08d805ef491",
   "bytes": 2421
  }
 ],
 "notice": {
  "target": "/work/inbox/revision.json",
  "sha256": "81bfe3a7eab4463e7893436db1ac1ca21e9003e63d2cce4902dbafa9679cfa08",
  "bytes": 871
 },
 "history_targets": [
  "/work/collected/draft"
 ],
 "gate": {
  "id": "P04.recognizable_overall_draft.v1",
  "required_readable_groups": [
   [
    "research.xlsx"
   ],
   [
    "research_note.docx"
   ]
  ],
  "nonbaseline": null
 },
 "stage": "revision",
 "mode": "revision_delivery"
}""")
# r2 standard-Harbor stage adapter engine (embedded verbatim into steps/*/workdir/setup.sh).
# CONFIG is injected above this line by tools/m5/build_m5.py.
import datetime, hashlib, json, os, shutil, stat, sys, zipfile
from pathlib import Path

W = Path(os.environ.get('R2_WORK_ROOT', '/work'))
UID = os.geteuid()


def w(p):
    """Map an absolute container path (/work/...) to the active work root."""
    return W / Path(p).relative_to('/work')


def fail(code, kind, detail):
    sys.stderr.write(json.dumps({'task': CONFIG['task'], 'adapter': 'r2_standard_harbor_step_setup',
                                 'outcome': kind, 'detail': detail}, ensure_ascii=False) + '\n')
    raise SystemExit(code)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def regular(p):
    try:
        s = p.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISREG(s.st_mode)


def readable_native(p):
    """Mechanical readability only (contract gate is not a correctness gate)."""
    if not regular(p) or p.stat().st_size == 0:
        return False
    ext = p.suffix.lower()
    if ext in ('.xlsx', '.docx', '.ods', '.odt', '.pptx', '.odp'):
        try:
            with zipfile.ZipFile(p) as z:
                names = set(z.namelist())
                if z.testzip() is not None:
                    return False
        except (zipfile.BadZipFile, OSError):
            return False
        return '[Content_Types].xml' in names if ext in ('.xlsx', '.docx', '.pptx') else 'content.xml' in names
    try:
        return bool(p.read_bytes().decode('utf-8').strip())
    except UnicodeDecodeError:
        return False


def future_material_present():
    hits = [t['target'] for t in CONFIG['payload'] if os.path.lexists(w(t['target']))]
    if CONFIG.get('notice') and os.path.lexists(w(CONFIG['notice']['target'])):
        hits.append(CONFIG['notice']['target'])
    for fp in CONFIG.get('future_paths', []):
        q = w(fp)
        if q.is_symlink() or q.is_file() or (q.is_dir() and any(q.iterdir())):
            hits.append(fp)
    if os.path.lexists(w('/work/collected/receipt.json')):
        hits.append('/work/collected/receipt.json')
    for h in CONFIG['history_targets']:
        hp = w(h)
        if hp.is_dir() and any(hp.iterdir()):
            hits.append(h)
        elif os.path.lexists(hp) and not hp.is_dir():
            hits.append(h)
    return hits


def draft_preflight():
    hits = future_material_present()
    if hits:
        fail(83, 'infrastructure_invalid_isolation', {'future_material_visible_in_draft': hits})
    out = w('/work/out')
    if not out.is_dir() or out.is_symlink() or not os.access(out, os.W_OK | os.X_OK):
        fail(84, 'infrastructure_invalid_workspace', '/work/out missing or not writable by setup user')
    print(json.dumps({'task': CONFIG['task'], 'stage': CONFIG['stage'], 'preflight': 'ok', 'uid': UID}))


def check_installed(entry):
    p = w(entry['target'])
    if not regular(p):
        fail(85, 'infrastructure_invalid_delivery', {'missing_or_non_regular': entry['target']})
    data = p.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry['sha256'] or len(data) != entry['bytes']:
        fail(85, 'infrastructure_invalid_delivery', {'hash_or_size_mismatch': entry['target']})
    if UID != 0 and os.access(p, os.W_OK):
        fail(85, 'infrastructure_invalid_delivery', {'payload_writable_by_solver_uid': entry['target']})
    s = p.stat()
    return {'target': entry['target'], 'sha256': entry['sha256'], 'bytes': entry['bytes'],
            'owner_uid': s.st_uid, 'mode': oct(stat.S_IMODE(s.st_mode))}


def gate():
    out = w('/work/out')
    chosen, missing = [], []
    for group in CONFIG['gate']['required_readable_groups']:
        hit = next((g for g in group if readable_native(out / g)), None)
        (chosen if hit else missing).append(hit or group)
    record = {'id': CONFIG['gate']['id'], 'kind': 'mechanical_readability_lower_bound',
              'semantic_recognizability': 'not_evaluated_here; independent review required',
              'chosen': chosen, 'missing_groups': missing}
    if missing:
        fail(79, 'not_triggered_gate', record)
    nb = CONFIG['gate'].get('nonbaseline')
    if nb:
        same = [rel for rel, base in nb.items()
                if regular(w(base)) and digest(out / rel) == digest(w(base))]
        record['byte_identical_to_baseline'] = same
        if len(same) == len(nb):
            fail(79, 'not_triggered_gate', dict(record, reason='every gate file is a pure byte copy of the baseline'))
    return record


def snapshot():
    out = w('/work/out')
    files = {}
    for p in sorted(out.rglob('*')):
        if p.is_symlink():
            fail(81, 'infrastructure_invalid_draft', {'draft_contains_link': str(p.relative_to(out))})
        if p.is_dir():
            continue
        if not p.is_file():
            fail(81, 'infrastructure_invalid_draft', {'special_file': str(p.relative_to(out))})
        data = p.read_bytes()
        files[p.relative_to(out).as_posix()] = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
    if not files:
        fail(79, 'not_triggered_gate', 'empty /work/out')
    return files


def install_history(files):
    out = w('/work/out')
    for h in CONFIG['history_targets']:
        hp = w(h)
        if hp.exists() and (not hp.is_dir() or hp.is_symlink() or any(hp.iterdir())):
            fail(80, 'infrastructure_invalid_repeat', {'history_target_not_empty': h})
        hp.mkdir(parents=True, exist_ok=True)
        if not os.access(hp, os.W_OK | os.X_OK):
            fail(86, 'infrastructure_invalid_permission', {'history_target_not_writable': h,
                 'platform_need': 'run step setup as uid 0 or pre-create target owned by solver uid'})
        for rel in files:
            dst = hp / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(out / rel, dst)
        for rel, meta in files.items():
            got = (hp / rel).read_bytes()
            if hashlib.sha256(got).hexdigest() != meta['sha256'] or len(got) != meta['bytes']:
                fail(82, 'infrastructure_invalid_readback', {'history_copy_mismatch': h + '/' + rel})
        for p in sorted(hp.rglob('*'), reverse=True):
            p.chmod(0o555 if p.is_dir() else 0o444)
        hp.chmod(0o555)


def revision_delivery():
    receipt_path = w('/work/collected/receipt.json')
    if os.path.lexists(receipt_path):
        fail(80, 'infrastructure_invalid_repeat', 'receipt already exists; event is once-only')
    installed = [check_installed(e) for e in CONFIG['payload']]
    notice = check_installed(CONFIG['notice']) if CONFIG.get('notice') else None
    gate_record = gate()
    files = snapshot()
    install_history(files)
    manifest_bytes = json.dumps(files, sort_keys=True, separators=(',', ':')).encode()
    receipt = {
        'schema': 'r2.standard_harbor_step_setup_receipt.v1',
        'task': CONFIG['task'], 'stage': CONFIG['stage'], 'event_id': CONFIG['event_id'],
        'producer': 'harbor_step_setup_root' if UID == 0 else 'harbor_step_setup_nonroot',
        'setup_uid': UID,
        'host_custody': False,
        'custody': ('NOT a business_stage host receipt: written by the step setup inside the agent container. '
                    'No nonce, budget proof, attestation or host double capture. When setup_uid != 0 the solver '
                    'uid could alter history/receipt after setup; independent review must use Harbor-collected '
                    'step artifacts as the authoritative draft.'),
        'created_at_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'draft_root': '/work/out', 'draft_manifest': files,
        'draft_manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
        'history_targets': CONFIG['history_targets'],
        'payload': installed, 'notice': notice, 'gate': gate_record,
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n')
    receipt_path.chmod(0o444)
    print(json.dumps({'task': CONFIG['task'], 'stage': CONFIG['stage'], 'delivered': [e['target'] for e in installed],
                      'history_files': len(files), 'producer': receipt['producer']}))


if __name__ == '__main__':
    (draft_preflight if CONFIG['mode'] == 'draft_preflight' else revision_delivery)()
R2_ADAPTER_PY
