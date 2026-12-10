"""Metadata gate tests only; no candidate, Docker, or signing key access."""
import copy
import importlib.util
import json
from pathlib import Path

path = Path(__file__).with_name('assemble_authenticated_evidence.py')
spec = importlib.util.spec_from_file_location('assembly_tested', path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
manager = json.loads((module.FLOW/'manager_final/result.json').read_text())
attempt = Path(manager['attempts'][0])
values = [manager]+[json.loads((attempt/name).read_text()) for name in (
    'grading/evaluation.json', 'grading/native/native_result.json',
    'grading/native/worker_run.json', 'run.json')]
module.require_final(*values)
fields = ((0, 'goal', False), (0, 'technical_valid', False), (0, 'no_owned_workers_remain', False),
          (1, 'issues', ['bad']), (2, 'scope', 'baseline_checkpoint'),
          (3, 'mounted_bytes_verified', False), (4, 'exit_code', 1))
rejected = 0
for index, key, value in fields:
    bad = copy.deepcopy(values)
    bad[index][key] = value
    try:
        module.require_final(*bad)
    except ValueError:
        rejected += 1
assert rejected == len(fields)
print(json.dumps({'actual_final_gate': True, 'synthetic_negative_gate_checks': rejected,
                  'native_launched': False, 'candidate_read_or_mutated': False}))
