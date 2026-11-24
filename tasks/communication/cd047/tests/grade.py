"""Harbor verifier (scoring protocol ledger-item-v1): deterministic, no model calls.

Exports the workbench state, scores every round's records item by item against answer_ledger.json
(ledger_score.py) and writes reward.txt = item score / 100 plus a full grading report. The legacy
reference-check score is kept as a diagnostic only.
"""
import json
import os
from pathlib import Path
import urllib.request
from runtime import score as legacy_score
from ledger_score import score

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get('COWORK_VERIFIER_LOG', '/logs/verifier'))


def read(p):
    return json.loads(p.read_text())


def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str)+'\n')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ('reward.txt', 'reward.json'):
        (OUT / name).unlink(missing_ok=True)
    req = urllib.request.Request(os.environ.get('COWORK_URL', 'http://workbench:8765')+'/admin/export', b'{}',
        {'Authorization':'Bearer '+(HERE/'export_token.txt').read_text().strip(), 'Content-Type':'application/json'})
    with urllib.request.urlopen(req, timeout=120) as response:
        state = json.load(response)
    task = read(HERE/'task.json')
    assert state['task_id'] == task['id'], 'Wrong trial'
    write('state-evidence.json', state)
    diagnostics = legacy_score(task, read(HERE/'oracle.json'), state['snapshots'])
    diagnostics['scope'] = 'Legacy reference checks, DIAGNOSTIC ONLY; the reward is the ledger item score'
    write('legacy-diagnostics.json', diagnostics)
    result = score(read(HERE/'answer_ledger.json'), state['snapshots'], task.get('identity_aliases', {}))
    result.update(task_id=task['id'], completed_rounds=len(state['snapshots']), closed=state['closed'])
    write('grading-report.json', result)
    (OUT/'reward.txt').write_text(f"{result['reward']}\n")


if __name__ == '__main__':
    main()
