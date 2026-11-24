#!/usr/bin/env python3
"""Submission-bound semantic assessment. This program never supplies quality scores."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil
import stat
import sys


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode()).hexdigest()


def tree(root):
    """Hash originals without following links or accepting special files."""
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Missing or linked submission directory: ' + str(root))
    entries = []
    for p in sorted(root.rglob('*')):
        mode = p.lstat().st_mode
        rel = p.relative_to(root).as_posix()
        if stat.S_ISLNK(mode) or not (stat.S_ISREG(mode) or stat.S_ISDIR(mode)):
            raise ValueError('Linked or special artifact: ' + rel)
        entry = {'path': rel, 'type': 'directory' if p.is_dir() else 'file'}
        if p.is_file():
            entry.update(size=p.stat().st_size, sha256=digest(p))
        entries.append(entry)
    return entries


def load(path):
    def unique(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError('Duplicate JSON key: ' + k)
            result[k] = v
        return result
    return json.loads(Path(path).read_text(), object_pairs_hook=unique)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contract_check(c):
    require(c['scale'] == [0, 1, 2, 3] and c['maximum'] == 15, 'Frozen scale mismatch')
    require(c['exactly_one_factual'] is True, 'Missing factual contract')
    dims = c['dimensions']
    require(len(dims) == 5 and sum(d['factual'] is True for d in dims) == 1,
            'Five dimensions and exactly one factual required')
    require(all(type(d['factual']) is bool and isinstance(d['name'], str)
                and d['name'].strip() for d in dims), 'Invalid dimensions')


def binding_for(tests, outputs, trial_id):
    c = load(tests / 'assessment-contract.json')
    contract_check(c)
    require(isinstance(trial_id, str) and bool(trial_id.strip()), 'Trial ID required')
    frozen = load(tests / 'frozen-materials.json')
    require(frozen['task_id'] == c['task_id'], 'Frozen task mismatch')
    for name in ('assessment-contract.json', 'commission.md', 'rubric.md', 'art-quality-guidance.md'):
        require(digest(tests / name) == frozen['files'][name], 'Frozen material changed: ' + name)
    return {'schema_version': 2, 'task_id': c['task_id'], 'trial_id': trial_id,
            'materials_sha256': digest(tests / 'frozen-materials.json'),
            'submission_sha256': canonical(tree(outputs))}


def validate(tests, outputs, a, binding):
    expected = binding_for(tests, outputs, binding['trial_id'])
    require(binding == expected, 'Trusted binding does not match frozen materials or submission')
    require(a['binding'] == expected, 'Assessment belongs to a different task/trial/submission')
    require(a['original_submission_reviewed'] is True, 'Originals were not reviewed')
    require(a['assessment_mode'] in ('independent_gpt61_sol_high', 'human_manual'),
            'Unsupported assessor mode')
    require(isinstance(a['assessor'], str) and bool(a['assessor'].strip()), 'Assessor required')
    att = a['context_attestation']
    require(att['only_allowed_materials'] is True and att['independent_of_solver'] is True,
            'Independent allowed-materials assessment required')
    if a['assessment_mode'] == 'independent_gpt61_sol_high':
        require(att['model'] == 'gpt-6.1-sol' and att['reasoning_effort'] == 'high',
                'Formal judge must be GPT-6.1-Sol high')
    c = load(tests / 'assessment-contract.json')
    dims = a['dimensions']
    require(isinstance(dims, list) and len(dims) == 5, 'Five scores required')
    for expected_dim, d in zip(c['dimensions'], dims):
        require(d['name'] == expected_dim['name'], 'Dimension order/name mismatch')
        require(type(d['score']) is int and 0 <= d['score'] <= 3, 'Integer score 0–3 required')
        for field in ('evidence', 'rationale'):
            require(isinstance(d[field], str) and bool(d[field].strip()), field + ' must be text')
    require(a['native_acceptance'] in ('pass', 'fail', 'not_assessed'), 'Native acceptance invalid')
    require(isinstance(a['native_evidence'], str) and bool(a['native_evidence'].strip()),
            'Describe native evidence or why it is unavailable')
    require(isinstance(a['limitations'], list) and all(isinstance(x, str) for x in a['limitations']),
            'Limitations must be a list of strings')
    return sum(d['score'] for d in dims)


def verify(tests, outputs, logs):
    logs.mkdir(parents=True, exist_ok=True)
    # Never leave a previous trial's numeric result behind, including malformed inputs.
    for name in ('reward.txt', 'reward.json'):
        (logs / name).unlink(missing_ok=True)
    result = {'quality_assessed': False, 'evaluation_mode': 'manual_semantic_required'}
    code = 2
    try:
        c = load(tests / 'assessment-contract.json')
        contract_check(c)
        result['task_id'] = c['task_id']
        record = tests / 'manual-assessment.json'
        if not record.is_file():
            result.update(status='pending_independent_assessment', numeric_reward_written=False)
        else:
            a = load(record)
            total = validate(tests, outputs, a, load(tests / 'submission-binding.json'))
            result.update(status='assessed', quality_assessed=True, assessment=a,
                          total=total, maximum=15, numeric_reward_written=True)
            (logs / 'reward.txt').write_text(str(total / 15) + '\n')
            code = 0
    except (ValueError, KeyError, TypeError, OSError, OverflowError) as exc:
        result.update(status='invalid_assessment', numeric_reward_written=False,
                      error=type(exc).__name__ + ': ' + str(exc))
    (logs / 'assessment-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result, ensure_ascii=False))
    return code


def packet(tests, inputs, outputs, destination, trial_id):
    require(not destination.exists(), 'Packet destination already exists')
    binding = binding_for(tests, outputs, trial_id)
    frozen = load(tests / 'frozen-materials.json')
    require(canonical(tree(inputs)) == frozen['inputs_sha256'], 'Use qualified pristine inputs')
    destination.mkdir(parents=True)
    # Explicit allowlist: never copy provenance, source results, controller notes or AGENTS.md.
    for name in ('commission.md', 'rubric.md', 'art-quality-guidance.md', 'assessment-contract.json'):
        shutil.copyfile(tests / name, destination / name)
    for src, name in ((inputs, 'inputs'), (outputs, 'submission')):
        shutil.copytree(src, destination / name)
    require(tree(destination / 'submission') == tree(outputs), 'Submission changed during export')
    require(canonical(tree(destination / 'inputs')) == frozen['inputs_sha256'], 'Inputs changed during export')
    (destination / 'submission-binding.json').write_text(json.dumps(binding, indent=2) + '\n')
    template = {'binding': binding, 'assessment_mode': 'independent_gpt61_sol_high',
                'assessor': '', 'original_submission_reviewed': False,
                'context_attestation': {'only_allowed_materials': False, 'independent_of_solver': False,
                                        'model': 'gpt-6.1-sol', 'reasoning_effort': 'high'},
                'dimensions': [dict(name=d['name'], score=None, evidence='', rationale='')
                               for d in load(tests / 'assessment-contract.json')['dimensions']],
                'native_acceptance': 'not_assessed', 'native_evidence': '', 'limitations': []}
    (destination / 'assessment-template.json').write_text(json.dumps(template, ensure_ascii=False, indent=2) + '\n')
    (destination / 'REVIEW.md').write_text(
        'Review only this frozen rubric, art guidance, commission, qualified inputs and untouched submission.\n'
        'Use a fresh independent GPT-6.1-Sol high context, or clearly label a human assessment.\n'
        'Do not inherit instructions/history from the solver or controller. Observe the actual products;\n'
        'use evidence copies for native edit/save/reopen. Record viewing/playback limitations.\n'
        'Use all five original bands, exactly one factual. Native acceptance is separate from quality.\n'
        'Complete assessment-template.json; absent evidence is never an automatic zero or pass.\n')
    return binding


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tests', type=Path, default=Path('/tests'))
    p.add_argument('--outputs', type=Path, default=Path('/workspace/outputs'))
    sub = p.add_subparsers(dest='command', required=True)
    v = sub.add_parser('verify'); v.add_argument('--logs', type=Path, default=Path('/logs/verifier'))
    e = sub.add_parser('packet')
    e.add_argument('--inputs', type=Path, required=True)
    e.add_argument('--destination', type=Path, required=True)
    e.add_argument('--trial-id', required=True)
    i = sub.add_parser('import-assessment')
    i.add_argument('--packet', type=Path, required=True)
    i.add_argument('--record', type=Path, required=True)
    i.add_argument('--destination', type=Path, required=True, help='New trusted tests directory for this trial only')
    args = p.parse_args()
    if args.command == 'verify':
        return verify(args.tests, args.outputs, args.logs)
    if args.command == 'packet':
        print(json.dumps(packet(args.tests, args.inputs, args.outputs, args.destination, args.trial_id)))
    else:
        require(not args.destination.exists(), 'Destination already exists; never overwrite other trials')
        binding = load(args.packet / 'submission-binding.json')
        a = load(args.record)
        validate(args.tests, args.outputs, a, binding)
        shutil.copytree(args.tests, args.destination, ignore=shutil.ignore_patterns('manual-assessment.json', 'submission-binding.json'))
        shutil.copyfile(args.record, args.destination / 'manual-assessment.json')
        shutil.copyfile(args.packet / 'submission-binding.json', args.destination / 'submission-binding.json')
    return 0


if __name__ == '__main__':
    sys.exit(main())
