"""Record the coordinator's fresh resource accounting without changing containers."""
import datetime
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[1]
raw = subprocess.run(['docker', 'stats', '--no-stream', '--format', '{{json .}}'], capture_output=True, text=True, check=True, timeout=15)
rows = [json.loads(line) for line in raw.stdout.splitlines()]
def gib(value):
    number, unit = re.fullmatch(r'([0-9.]+)([A-Za-z]+)', value.strip()).groups()
    return float(number)*{'B': 1, 'kB': 1000, 'MB': 1000**2, 'GB': 1000**3, 'KiB': 1024, 'MiB': 1024**2, 'GiB': 1024**3}[unit]/1024**3
actual = sum(gib(row['MemUsage'].split('/')[0]) for row in rows)
p05 = sum(gib(row['MemUsage'].split('/')[0]) for row in rows if row['Name'].startswith('ale-p05-r6-05-candidate-03-'))
p37 = sum(gib(row['MemUsage'].split('/')[0]) for row in rows if row['ID'].startswith('65c904'))
heavy = [row['Name'] for row in rows if float(row['CPUPerc'].rstrip('%')) > 5]
projected = actual+max(0, 2-p05)+max(0, 1-p37)+1
record = {'schema': 'task16-checkpoint-start-resource-gate/v1', 'time_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'rows': rows, 'actual_all_gib': actual, 'task05_growth_to_2gib': max(0, 2-p05), 'task37_growth_to_1gib': max(0, 1-p37), 'task16_new_cap_gib': 1, 'projected_gib': projected, 'compute_active_gt5pct': heavy, 'additional_known_starts': [], 'pass': projected <= 6.5 and len(heavy)+1 < 8, 'note': '05 growth conservatively retained pending operator closure; 37 actual visible counted once plus growth; 11 and 36 closed.'}
target = root/'evidence/private_author_checkpoint_start_gate_r1.json'
with target.open('x') as stream:
    json.dump(record, stream, sort_keys=True, indent=2)
    stream.write('\n')
print(json.dumps({key: value for key, value in record.items() if key != 'rows'}))
raise SystemExit(0 if record['pass'] else 1)
