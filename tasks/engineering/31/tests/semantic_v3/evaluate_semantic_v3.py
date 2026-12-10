#!/usr/bin/env python3
"""Versioned, hash-guarded one-topic correction of the original SF5-38 evaluator."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parents[1] / "task38_delivery_20261008/private/evaluate.py"
ORIGINAL_SHA = "a135f99d544b91a857a997c4a3a88f204c7454be3854ed41df034ab62b70f283"
HELPER_SHA = "387e667f4e3120a4abd1715687f8417bc7687b05f9c53cf0d76690ff04b65805"
EXPECTED_TOKENS = ("P01", "E01", "S01", "survey_elevations.csv", "assumptions.md", "LC-01", "load_sheet.ods", "alternative", "invalidation", "FreeCAD", "LibreOffice", "sha256")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_corrected():
    if sha(ORIGINAL) != ORIGINAL_SHA:
        raise ValueError("frozen original evaluator changed")
    helper_path = HERE / "semantic_invalidation.py"
    if sha(helper_path) != HELPER_SHA:
        raise ValueError("versioned semantic helper changed")
    spec = importlib.util.spec_from_file_location("sf538_semantic_invalidation_v1", helper_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    original_source = ORIGINAL.read_text()
    tree = ast.parse(original_source, filename=str(ORIGINAL))
    before = {node.name: ast.dump(node, include_attributes=False) for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "evaluate")
    matches = [node for node in function.body if isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple)
               and all(isinstance(value, ast.Constant) for value in node.iter.elts)
               and tuple(value.value for value in node.iter.elts) == EXPECTED_TOKENS]
    if len(matches) != 1:
        raise ValueError("frozen final topic loop no longer matches exact correction target")
    target = matches[0]
    target.iter.elts = [value for value in target.iter.elts if value.value != "invalidation"]
    check = ast.Expr(value=ast.Call(func=ast.Name(id="_require_semantic_invalidation", ctx=ast.Load()),
                                  args=[ast.Name(id="memo", ctx=ast.Load())], keywords=[]))
    function.body.insert(function.body.index(target), ast.copy_location(check, target))
    ast.fix_missing_locations(tree)
    after = {node.name: ast.dump(node, include_attributes=False) for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
    if [name for name in before if before[name] != after[name]] != ["evaluate"]:
        raise ValueError("correction unexpectedly changed another evaluator function")
    namespace = {"__name__": "sf538_corrected_evaluator_v1", "__file__": str(ORIGINAL),
                 "_require_semantic_invalidation": helper.require_semantic_invalidation}
    exec(compile(tree, str(ORIGINAL), "exec"), namespace)
    proof = {"original_source": str(ORIGINAL), "original_sha256": ORIGINAL_SHA,
             "semantic_helper": str(helper_path), "semantic_helper_sha256": sha(helper_path),
             "modified_functions": ["evaluate"], "unchanged_functions": sorted(name for name in before if name != "evaluate"),
             "removed_literal_topic": "invalidation", "other_topic_tokens_unchanged": True,
             "native_runtime_paths_preserved": namespace["HERE"] == ORIGINAL.parent,
             "patched_ast_sha256": hashlib.sha256(ast.dump(tree, include_attributes=False).encode()).hexdigest()}
    return namespace, proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submission", required=True)
    parser.add_argument("--event", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    namespace, proof = load_corrected()
    try:
        result = namespace["evaluate"](args.submission, args.event)
    except Exception as error:
        result = {"goal_satisfied": False, "reason": type(error).__name__ + ": " + str(error)}
    result.update(task="SF5-38", version="2.0.0", is_model_score=False,
                  evaluator_correction_version="semantic-invalidation-v3", correction_proof=proof,
                  original_strict_result_preserved=True, no_new_model_run=True)
    destination = Path(args.output)
    if destination.exists():
        raise ValueError("refusing to overwrite correction result")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "details"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
