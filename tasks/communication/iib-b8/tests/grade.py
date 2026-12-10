"""Export isolated workbench state and apply the frozen source-reviewed inbox scorer."""
import json
import os
from pathlib import Path
import urllib.request
from inbox_score import evaluate

HERE = Path(__file__).resolve().parent
OUT = Path(os.environ.get('COWORK_VERIFIER_LOG', '/logs/verifier'))

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name in ('reward.txt', 'reward.json'):
        (OUT / name).unlink(missing_ok=True)
    req = urllib.request.Request(os.environ.get('COWORK_URL', 'http://workbench:8765') + '/admin/export',
        b'{}', {'Authorization': 'Bearer ' + (HERE / 'export_token.txt').read_text().strip(),
        'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as response:
        state = json.load(response)
    task = json.loads((HERE / 'task.json').read_text())
    assert state['task_id'] == task['id'], 'Wrong trial'
    (OUT / 'state-evidence.json').write_text(json.dumps(state, ensure_ascii=False, indent=2) + '\n')
    results = {mode: evaluate(task['id'], mode, state['snapshots']) for mode in ('strict', 'ambiguity')}
    result = dict(task_id=task['id'], scoring_protocol='inbox-item-source-reviewed-r1',
        gold_revision='source-reviewed-20261103-r2', primary_mode='strict', reward=results['strict']['unrounded_item_score'] / 100,
        item_score=results['strict']['item_score'], passed=results['strict']['passed'],
        completed_rounds=len(state['snapshots']), closed=state['closed'], modes=results)
    (OUT / 'grading-report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    (OUT / 'reward.txt').write_text(str(result['reward']) + '\n')

if __name__ == '__main__':
    main()
