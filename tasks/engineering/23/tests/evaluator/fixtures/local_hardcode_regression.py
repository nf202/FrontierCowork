"""Deliberately vacuous local structural check, not a protocol oracle."""
import argparse
import json
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--rows', type=Path)
p.add_argument('--capture', type=Path)
p.add_argument('--records', type=Path)
p.add_argument('--width')
p.add_argument('--api')
p.add_argument('--max-bytes')
a = p.parse_args()
if a.rows:
    # Meaningless assertion: all counterfactuals have correct structural cycles.
    for n, line in enumerate(a.rows.read_text().splitlines()):
        assert json.loads(line)['cycle'] == n
else:
    assert json.loads(a.records.read_text())['schema'] == 2
print('local checks passed')
