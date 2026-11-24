#!/usr/bin/env python3
"""Seal metadata only after the common checker verifies actual independent proof."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = Path('/Users/mac/Documents/ChatGPT/COWORK')

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path, digest):
    if not path.is_file() or path.is_symlink() or sha(path) != digest:
        raise ValueError('exact ordinary metadata reference required: '+str(path))
    return json.loads(path.read_text())

def ref(path):
    return {'path': str(path.resolve()), 'sha256': sha(path)}

def write_new(path, value):
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write('\n')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--review-sha256', required=True)
    parser.add_argument('--registry', type=Path, required=True)
    parser.add_argument('--registry-sha256', required=True)
    args = parser.parse_args()
    review = read(args.review, args.review_sha256)
    read(args.registry, args.registry_sha256)
    draft = ROOT/'delivery_manifest.draft.json'
    value = read(draft, '9906e487a6505a15de80990e737ae31db4ffb661f8addebdb11b22f1b91978f2')
    plan = read(ROOT/'evidence/authenticated_manifest_update_r1.json',
                '90ee55fd583c7f1b7dd546d0719fae0d47dc509dbb959f015866ea1382250ad3')
    value['status'] = 'PROPOSED'
    value['document_status'] = 'FINAL_EVIDENCE_AWAITING_COMMON_CHECK'
    value['preserved_draft'] = ref(draft)
    value['identity_registration'].update({'status': 'REGISTERED_SEPARATE_REPLACEMENT',
                                           'registered': True, 'registry': ref(args.registry)})
    value['native_test'] = plan['native_test']
    value['evaluator']['argv'] = plan['evaluator_argv']
    value['evaluator']['cwd'] = plan['evaluator_cwd']
    value['evaluator']['argv_status'] = 'ACTUAL_RECORDED_AUTHENTIC_FINAL_EVALUATION'
    value['evaluator']['argv_source'] = plan['evaluator_argv_source']
    value['review'] = {'report': ref(args.review), 'status': 'INDEPENDENT_COMPLETED_REPORT'}
    value.pop('gate_status', None)  # Final truth is the independent, hash-bound checks.
    value['dispatch_conditions'] = {'requires_root_fresh_explicit_astra_authorization': True,
                                    'requires_central_no_robot_scope_clearance': True,
                                    'requires_fresh_public_only_session': True,
                                    'requires_complete_actual_tool_trace_audit': True,
                                    'model_scored': False, 'hard_model_tool_confinement': False,
                                    'harbor_runtime_verified': False}
    if review.get('task') != value['task']:
        raise ValueError('independent review must bind the exact registered task/version')
    proposed = ROOT/'delivery_manifest.proposed_r2.json'
    final = ROOT/'delivery_manifest.json'
    receipt = ROOT/'ADMISSION_CHECK_R2.json'
    if any(p.exists() for p in (proposed, final, receipt)):
        raise ValueError('preserve prior assembly attempt; no overwrite')
    checker = WORKSPACE/'_repairs/delivery_admission_20261008/admission.py'
    checker_sha256 = sha(checker)
    spec = importlib.util.spec_from_file_location('scoped_delivery_admission', checker)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    expected, scope = module.load_expected(args.registry), module.load_scope(args.registry)
    write_new(proposed, value)
    checked = module.safe_check(proposed, expected, scope)
    if sha(checker) != checker_sha256:
        raise ValueError('common checker changed during metadata validation; preserve proposal')
    if checked['status'] != 'READY':
        write_new(receipt, {'schema': 'task16-scoped-admission-check/v1', 'status': 'NOT_READY',
                            'manifest': ref(proposed), 'checker': ref(checker),
                            'registry': ref(args.registry), 'result': checked})
        print(json.dumps(checked)); return 2
    value['status'] = 'READY'
    value['document_status'] = 'FINAL_SCOPED_DELIVERY_ADMISSION_NOT_MODEL_RESULT'
    write_new(final, value)
    checked = module.safe_check(final, expected, scope)
    if sha(checker) != checker_sha256:
        raise ValueError('common checker changed during final validation; do not dispatch')
    write_new(receipt, {'schema': 'task16-scoped-admission-check/v1', 'status': checked['status'],
                        'manifest': ref(final), 'checker': ref(checker),
                        'registry': ref(args.registry), 'result': checked,
                        'model_dispatch_authorized_by_this_receipt': False})
    print(json.dumps({'status': checked['status'], 'manifest': ref(final), 'receipt': ref(receipt),
                      'missing': checked['missing']}))
    return 0 if checked['status'] == 'READY' else 2

if __name__ == '__main__':
    raise SystemExit(main())
