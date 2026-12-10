"""P43 private transport: preserve the checker report, publish only numeric rewards.
No scientific decision or equivalence response is manufactured here.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path


class InvalidDiagnostic(ValueError):
    pass


def strict_json(path):
    def constant(value):
        raise InvalidDiagnostic('nonfinite JSON constant: ' + value)
    def pairs(rows):
        value = {}
        for key, item in rows:
            if key in value:
                raise InvalidDiagnostic('duplicate JSON key: ' + key)
            value[key] = item
        return value
    return json.loads(path.read_text(), parse_constant=constant, object_pairs_hook=pairs)


def number(value):
    return type(value) in (int, float) and math.isfinite(value) and 0 <= value <= 1


def projection(report, draft):
    if not isinstance(report, dict):
        raise InvalidDiagnostic('checker report must be an object')
    for key in ('technical_diagnostic', 'strict_pass', 'semantic_review_required',
                'professional_score', 'visual_score', 'errors'):
        if key not in report:
            raise InvalidDiagnostic('missing checker field: ' + key)
    if (report['strict_pass'] is not None or report['professional_score'] is not None
            or report['visual_score'] is not None or report['semantic_review_required'] is not True
            or not isinstance(report['errors'], list)):
        raise InvalidDiagnostic('checker adjudication boundary changed')
    value = report['technical_diagnostic']
    if (value is None and not draft
            and report.get('representation_status') == 'UnsupportedRepresentation'
            and isinstance(report.get('review_reason'), str) and report['review_reason']):
        return None
    if not number(value):
        raise InvalidDiagnostic('technical_diagnostic must be a finite number in [0,1]')
    reward = {'technical_diagnostic': value}
    if draft:
        ready = report.get('draft_ready')
        if type(ready) not in (int, float) or ready not in (0, 1) or ready != value:
            raise InvalidDiagnostic('invalid draft readability diagnostic')
        reward['draft_ready'] = ready
    return reward


def preflight(inp, revision):
    here = Path(__file__).resolve().parent
    pins = strict_json(here / 'reward_input_pins.json')
    checker = here / 'verify.py'
    if hashlib.sha256(checker.read_bytes()).hexdigest() != pins['checker_sha256']:
        raise InvalidDiagnostic('checker bytes changed')
    required = dict(pins['initial'])
    if revision:
        required.update(pins['revision'])
    for relative, expected in required.items():
        path = inp / relative
        if not path.is_file() or path.is_symlink():
            raise InvalidDiagnostic('missing or nonregular fixed input: ' + relative)
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise InvalidDiagnostic('fixed input bytes changed: ' + relative)
    return checker


def main():
    logs = Path('/logs/verifier')
    logs.mkdir(parents=True, exist_ok=True)
    # Remove both transports before parsing arguments or opening fixed inputs.
    # A failed checker must never expose a prior attempt's score.
    for name in ('reward.json', 'reward.txt', 'reward.json.tmp', 'result.json', 'adapter_status.json'):
        (logs / name).unlink(missing_ok=True)
    status = {'schema': 'p43-numeric-reward-adapter-v1', 'strict_pass': None,
              'business_verdict': None, 'scientific_visual': 'pending', 'reward_published': False}
    code = 70
    try:
        p = argparse.ArgumentParser()
        p.add_argument('--input', type=Path, required=True)
        p.add_argument('--out', type=Path, required=True)
        phase = p.add_mutually_exclusive_group(required=True)
        phase.add_argument('--draft', action='store_true')
        phase.add_argument('--revision', action='store_true')
        a = p.parse_args()
        status['phase'] = 'draft' if a.draft else 'revision'
        checker = preflight(a.input, a.revision)
        argv = [sys.executable, '-B', str(checker), '--input', str(a.input),
                '--out', str(a.out), '--draft' if a.draft else '--revision',
                '--result', str(logs / 'result.json')]
        status['checker_argv'] = argv
        with (logs / 'checker.stdout').open('wb') as stdout, (logs / 'checker.stderr').open('wb') as stderr:
            completed = subprocess.run(argv, stdout=stdout, stderr=stderr, check=False)
        status['checker_exit_code'] = completed.returncode
        if completed.returncode:
            raise InvalidDiagnostic('checker exited nonzero')
        result = logs / 'result.json'
        report = strict_json(result)
        status['result_sha256'] = hashlib.sha256(result.read_bytes()).hexdigest()
        reward = projection(report, a.draft)
        if reward is None:
            # r2 unified convention (needs user decision): publish numeric 0 instead of withholding the
            # reward (exit 75 made Harbor report RewardFileNotFoundError); the pending equivalence review
            # stays explicit in adapter_status.json and is not a business zero.
            reward = {'technical_diagnostic': 0}
            pending = logs / 'reward.json.tmp'
            pending.write_text(json.dumps(reward, allow_nan=False, indent=2) + '\n')
            pending.replace(logs / 'reward.json')
            status.update(status='pending_equivalence', reward_status='pending_review', reward_published=True,
                          reward=reward, classification='pending_independent_equivalence_review',
                          representation_status='UnsupportedRepresentation',
                          review_reason=report['review_reason'],
                          route='independent_equivalence_review',
                          numeric_publication='0 published while the independent equivalence review is pending; not a business zero')
            code = 0
        else:
            pending = logs / 'reward.json.tmp'
            pending.write_text(json.dumps(reward, allow_nan=False, indent=2) + '\n')
            pending.replace(logs / 'reward.json')
            status.update(status='numeric_diagnostic_published', reward_published=True,
                          classification='technical_diagnostic_only', reward=reward)
            code = 0
    except Exception as exc:
        status.update(status='infrastructure_invalid', error_type=type(exc).__name__, error=str(exc))
    finally:
        if code:
            for name in ('reward.json', 'reward.txt', 'reward.json.tmp'):
                (logs / name).unlink(missing_ok=True)
        (logs / 'adapter_status.json').write_text(json.dumps(status, allow_nan=False, indent=2) + '\n')
        print(json.dumps(status, allow_nan=False))
    return code


if __name__ == '__main__':
    sys.exit(main())
