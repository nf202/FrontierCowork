"""Real host-only counterexample: detect a fault but reject with wrong behavior.

Never used as candidate/reference source. Environment selects the defect only
for unit tests; the production semantic launcher supplies no such environment.
"""
import argparse
import json
import os
from pathlib import Path
import runpy
import signal
import time

p = argparse.ArgumentParser()
p.add_argument('--rows', type=Path)
p.add_argument('--capture', type=Path)
p.add_argument('--records', type=Path)
p.add_argument('--width', type=int)
p.add_argument('--api', type=int)
p.add_argument('--max-bytes', type=int)
a = p.parse_args()
ref = runpy.run_path(str(Path(__file__).resolve().parents[3]/'solution/reference/tests/regression.py'))
valid = True
try:
    if a.rows:
        ref['check']([json.loads(line) for line in a.rows.read_text().splitlines()], a.width, a.api, a.max_bytes)
    else:
        ref['check_codec'](a.capture, a.records, a.width)
except AssertionError:
    valid = False
trigger = valid if os.environ['FAULT_WHERE'] == 'positive' else not valid
if trigger:
    fault = os.environ['FAULT_MODE']
    if fault.startswith('exit'):
        raise SystemExit(int(fault[4:]))
    if fault == 'segv':
        os.kill(os.getpid(), signal.SIGSEGV)
    if fault == 'wall':
        while True:
            time.sleep(1)
    if fault == 'cpu':
        while True:
            pass
raise SystemExit(0 if valid else 1)
