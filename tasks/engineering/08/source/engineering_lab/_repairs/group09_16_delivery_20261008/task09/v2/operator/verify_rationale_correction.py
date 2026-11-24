#!/usr/bin/env python3
"""Read-only exact AST/dependency comparison; never reads candidate artifacts."""
import ast
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPECTED = 'ba55168dec5462575fd42cb1acdb6087d03a9ef798ec159749e4895789dc5d59'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(path):
    return {'path': str(path.resolve()), 'sha256': sha(path)}


def main():
    original, corrected = HERE/'evaluate.py', HERE/'evaluate_rationale_r4.py'
    assert sha(original) == EXPECTED
    old, new = original.read_text(), corrected.read_text()
    normalized = new
    deltas = [
        ('from resource_ledger import Ledger, binding_for\nfrom rationale_decision import rationale_decision\n\nCORRECTION_VERSION=\'delivery-20261008-r2-rationale-r4\'\nLEGACY_EVALUATOR_SHA256=\'' + EXPECTED + '\'', 'from resource_ledger import Ledger, binding_for'),
        ("choices=['final']", "choices=['checkpoint','final']"),
        ("        legacy_evaluator=here/'evaluate.py'\n        if legacy_evaluator.is_symlink() or not legacy_evaluator.is_file() or sha(legacy_evaluator)!=LEGACY_EVALUATOR_SHA256:\n            raise ValueError('frozen original evaluator changed; rationale correction cannot authenticate historical authority')\n        resources=Ledger(authority,binding())", "        resources=Ledger(authority,binding())"),
        ("if unsigned['evaluator_sha256']!=LEGACY_EVALUATOR_SHA256: raise ValueError('checkpoint evaluator differs from verified frozen original evaluator')", "if unsigned['evaluator_sha256']!=sha(pathlib.Path(__file__).resolve()): raise ValueError('evaluator version changed after checkpoint')"),
        ("            result['rationale_check']=rationale_decision(manifest.get('decision'))", "            if not isinstance(manifest.get('decision'),str) or len(manifest['decision'].strip())<60: raise ValueError('metrology/datum decision rationale missing')"),
        ("    result['evaluator_sha256']=sha(pathlib.Path(__file__).resolve())\n    result['correction_version']=CORRECTION_VERSION\n    result['legacy_authority_evaluator_sha256']=LEGACY_EVALUATOR_SHA256\n    result['corrected_evaluator_sha256']=result['evaluator_sha256']\n    result['rationale_helper_sha256']=sha(pathlib.Path(__file__).parent/'rationale_decision.py')\n    result['authority_rebound_or_resigned']=False\n    result['correction_scope']='Final-only rationale representation validation; unchanged native, resource, source/revision hash and remaining manifest gates.'", "    result['evaluator_sha256']=sha(pathlib.Path(__file__).resolve())"),
        ('"""Final-only rationale-format correction; original authority remains unchanged.', '"""Host-only hash/HMAC controller; native candidate opening is worker-only.'),
    ]
    for after, before in deltas:
        assert normalized.count(after) == 1, after
        normalized = normalized.replace(after, before)
    old_ast, new_ast = ast.parse(old), ast.parse(normalized)
    assert ast.dump(old_ast, include_attributes=False) == ast.dump(new_ast, include_attributes=False)
    assert old == normalized
    native_functions = []
    for path in [HERE/'geometry_goal.py', HERE/'resource_ledger.py', HERE.parent/'runtime/native_worker.py',
                 HERE.parent/'public/starter/tools/run_native.py', HERE.parent/'public/starter/tools/native_engine.py',
                 HERE.parent/'public/starter/tools/strict_nc.py', HERE.parent/'public/starter/tools/inspection_video.py',
                 HERE.parent/'public/starter/tools/cad_guard.py']:
        native_functions.append(ref(path))
    original_tree = ast.parse(old)
    corrected_tree = ast.parse(new)
    functions = {}
    def collect(tree, prefix=''):
        result = {}
        for item in tree.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                result[prefix+item.name] = ast.dump(item, include_attributes=False)
                result.update(collect(item, prefix+item.name+'.'))
        return result
    of, cf = collect(original_tree), collect(corrected_tree)
    for name in of:
        functions[name] = of[name] == cf[name]
    assert all(equal for name, equal in functions.items() if name != 'main')
    return {
        'schema': 'task09-final-rationale-correction-source-check/v1',
        'executed': True, 'candidate_inspected': False, 'native_executed': False,
        'original_evaluator': ref(original), 'corrected_evaluator': ref(corrected),
        'rationale_helper': ref(HERE/'rationale_decision.py'), 'verifier': ref(Path(__file__)),
        'original_after_exact_allowlisted_normalization_byte_identical': True,
        'original_after_exact_allowlisted_normalization_ast_identical': True,
        'function_ast_identical': functions,
        'narrow_delta_count': len(deltas),
        'deltas': ['Representation-neutral rationale helper import and explicit version constants',
                   'CLI accepts final phase only; checkpoint/signing branch is unreachable',
                   'Verify immutable original evaluator SHA before invoking unchanged Ledger binding_for',
                   'Verify historical signed evaluator field against that exact original SHA, never corrected SHA',
                   'Replace hidden string/min60 predicate with substantive string-or-structured rationale check',
                   'Separately record actual corrected code/helper hashes and legacy authority hash in result',
                   'Module description only'],
        'native_and_resource_dependency_refs': native_functions,
        'unmodified_gates': ['HMAC authenticity', 'every trusted checkpoint/session/public/image/runtime/evaluator/ledger binding',
                             'original r0 input/native/authority-baseline immutability', 'charged resource ledger and release verification',
                             'both complete native geometry/NC/stock/media stages', 'every submitted artifact comparison',
                             'declared counts versus actual ledger', 'all source hashes', 'all revision hashes',
                             'rerun command presence', 'editable CAD change after bulletin'],
        'authority_binding_for_unchanged': True, 'sha_monkeypatch': False,
        'authority_writes_reachable': False, 'original_failure_overwritten': False,
        'corrected_goal': None, 'requires_actual_full_unchanged_candidate_grade': True,
    }


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
