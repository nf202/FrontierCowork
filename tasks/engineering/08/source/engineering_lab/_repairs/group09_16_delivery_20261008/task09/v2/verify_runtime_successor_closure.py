#!/usr/bin/env python3
"""Read-only hash/AST comparison. Does not import a broker or run native code."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
GROUP = HERE.parents[1]
PUBLIC = "798c29157749f85e2d2c2b7e284e5e7d55eecc76f8d377b3ef39cc8de54ebb14"
OLD = HERE / "runtime/freezes" / ("09R2-" + PUBLIC + "-runtime-1fb670ba9bdfb54c")
NEW = HERE / "runtime_r3/freezes" / ("09R2-" + PUBLIC + "-runtime-68fa7dd193f823b7")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ref(path):
    return {"path": str(Path(path).resolve()), "sha256": sha(path)}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def verify_ref(value):
    assert ref(value["path"]) == value, value["path"]


def inventory(root):
    files = []
    for path in sorted(root.rglob("*")):
        assert not path.is_symlink(), str(path)
        if path.is_file():
            files.append({"path": path.relative_to(root).as_posix(), "sha256": sha(path)})
    return {"files": files}


def dump(node):
    return ast.dump(node, include_attributes=False)


def node(text):
    return ast.parse(text).body[0]


def main():
    old, new = load(OLD / "freeze.json"), load(NEW / "freeze.json")
    assert sha(OLD / "freeze.json") == "b69988dc0041bcf4a18a6aa63f620355d520662c4b276cf829ceacce34f7d0b9"
    assert sha(NEW / "freeze.json") == "6f233ebcd7910d03766be7b69525941bc345cb1cacd57966d91f0771493c3085"
    old_inventory, new_inventory = inventory(OLD / "public"), inventory(NEW / "public")
    assert old_inventory == new_inventory == load(OLD / "inventory.json") == load(NEW / "inventory.json")
    assert digest(old_inventory) == old["public_digest"] == new["public_digest"] == PUBLIC
    assert old["evaluator"] == new["evaluator"]
    assert old["image_id"] == new["image_id"]
    for entry in old["broker_code"] + new["broker_code"] + old["evaluator"]:
        verify_ref(entry)
    old_by_path = {row["path"]: row for row in old["broker_code"]}
    new_by_path = {row["path"]: row for row in new["broker_code"]}
    common = sorted(set(old_by_path) & set(new_by_path))
    assert len(common) == 4
    assert all(old_by_path[path] == new_by_path[path] for path in common)
    native_worker = HERE / "runtime/native_worker.py"
    assert str(native_worker) in common
    old_broker, new_broker = HERE / "runtime/broker.py", HERE / "runtime_r3/broker.py"
    old_tree, new_tree = ast.parse(old_broker.read_text()), ast.parse(new_broker.read_text())
    old_functions = {item.name: item for item in old_tree.body if isinstance(item, ast.FunctionDef)}
    new_functions = {item.name: item for item in new_tree.body if isinstance(item, ast.FunctionDef)}
    assert set(old_functions) == set(new_functions)
    changed = sorted(name for name in old_functions if dump(old_functions[name]) != dump(new_functions[name]))
    assert changed == ["_checked_session", "code_binding"], changed
    hold = node('if (root / "operator/cleanup-blocked.json").exists():\n    raise ValueError("terminal cleanup HOLD; this session cannot be reused")')
    normalized_session = copy.deepcopy(new_functions["_checked_session"])
    assert dump(normalized_session.body[1]) == dump(hold)
    del normalized_session.body[1]
    assert dump(normalized_session) == dump(old_functions["_checked_session"])
    normalized_binding = copy.deepcopy(new_functions["code_binding"])
    tuple_node = normalized_binding.body[0].value.generators[0].iter
    assert isinstance(tuple_node, ast.Tuple)
    assert dump(tuple_node.elts[-2]) == dump(ast.Name(id="CLEANUP", ctx=ast.Load()))
    del tuple_node.elts[-2]
    assert dump(normalized_binding) == dump(old_functions["code_binding"])
    additions = [
        'CLEANUP = GROUP / "runtime/same_uid_cleanup.py"',
        'CLEANUP_SPEC = importlib.util.spec_from_file_location("task09_r3_same_uid_cleanup", CLEANUP)',
        'cleanup = importlib.util.module_from_spec(CLEANUP_SPEC)',
        'CLEANUP_SPEC.loader.exec_module(cleanup)',
        'core._clear_background = lambda record: cleanup.clean(engine, record)',
        'core.bounded_execute = lambda session, script, timeout=60: cleanup.execute(engine, session, script, timeout)',
        'engine.execute = core.bounded_execute',
    ]
    allowed = {dump(node(text)) for text in additions}
    old_worker = node('WORKER = HERE / "native_worker.py"')
    new_worker = node('WORKER = PACKAGE / "runtime/native_worker.py"')
    assert sum(dump(item) == dump(old_worker) for item in old_tree.body) == 1
    assert sum(dump(item) == dump(new_worker) for item in new_tree.body) == 1
    normalized_new = []
    found_additions = []
    for item in new_tree.body[1:]:
        if dump(item) in allowed:
            found_additions.append(dump(item))
            continue
        if dump(item) == dump(new_worker):
            item = old_worker
        if isinstance(item, ast.FunctionDef) and item.name in changed:
            item = old_functions[item.name]
        normalized_new.append(item)
    assert sorted(found_additions) == sorted(allowed)
    assert [dump(item) for item in old_tree.body[1:]] == [dump(item) for item in normalized_new]
    # The discarded first nodes are docstrings, not executable statements.
    assert isinstance(old_tree.body[0], ast.Expr) and isinstance(old_tree.body[0].value, ast.Constant)
    assert isinstance(new_tree.body[0], ast.Expr) and isinstance(new_tree.body[0].value, ast.Constant)
    proof = HERE / "evidence/affected_flow_r1/native_full_task.json"
    full = load(proof)
    assert full["positive_goal"] is True and full["pristine_goal"] is False
    for entry in full["artifacts"]:
        verify_ref(entry)
    failed = GROUP / "review/v2_native_run_r1/review_result.json"
    assert load(failed)["passed"] is False
    rows = []
    for name in sorted(old_functions):
        rows.append({"name": name, "old_ast_sha256": hashlib.sha256(dump(old_functions[name]).encode()).hexdigest(),
                     "new_ast_sha256": hashlib.sha256(dump(new_functions[name]).encode()).hexdigest(),
                     "ast_identical": name not in changed})
    return {
        "schema": "sf5-09-runtime-successor-dependency-closure/v1",
        "task": "SF5-09", "delivery_version": "delivery-20261008-r2",
        "source_identity_version": "SF5-09@sha256:a9c7e5b9ca91c3139e55edca73e9bc4e15d750786d73ba76b5d139eb010b6fe1",
        "analysis": {"kind": "read_only_source_hash_and_ast_comparison", "executed": True,
                     "argv": ["python3", "-B", str(Path(__file__).resolve())], "cwd": str(Path.cwd()),
                     "entrypoint": ref(__file__), "native_started": False, "broker_imported": False},
        "predecessor_freeze": ref(OLD / "freeze.json"),
        "successor_freeze": ref(NEW / "freeze.json"),
        "predecessor_runtime_code_digest": digest(old["broker_code"]),
        "successor_runtime_code_digest": digest(new["broker_code"]),
        "public_digest": PUBLIC, "public_file_count": len(old_inventory["files"]),
        "public_bytes_identical": True,
        "public_inventories": [ref(OLD / "inventory.json"), ref(NEW / "inventory.json")],
        "evaluator_goal_ledger_bytes_identical": True, "evaluator_code": old["evaluator"],
        "native_worker_bytes_identical": True, "native_worker": ref(native_worker),
        "unchanged_shared_runtime_dependencies": [old_by_path[path] for path in common],
        "predecessor_broker": ref(old_broker), "successor_broker": ref(new_broker),
        "new_cleanup_module": ref(GROUP / "runtime/same_uid_cleanup.py"),
        "broker_function_ast_comparison": rows,
        "identical_function_count": len(rows) - len(changed),
        "changed_functions": changed,
        "whole_module_ast_equal_after_exact_allowlisted_wiring_normalization": True,
        "allowlisted_deltas": [
            "Module docstring identifies successor runtime.",
            "WORKER now resolves from PACKAGE to the same preserved native_worker.py bytes because broker moved under runtime_r3.",
            "Load the new same-UID cleanup module; replace core cleanup and bounded execute; wire engine.execute to it.",
            "code_binding adds the cleanup module; resolved self path binds the new broker. Other dependency bytes stay identical.",
            "_checked_session rejects an existing operator/cleanup-blocked.json before any session use.",
            "Module HERE is the successor path, so freeze/session roots are separate; task/version/public/evaluator semantics remain unchanged."
        ],
        "new_cleanup_semantics_not_claimed_as_executed_here": [
            "Cleanup executes as UID65534 with isolated Python; cap-drop ALL remains unchanged.",
            "Bounded repeated process scans kill live same-UID descendants, excluding PID1/self/zombies, and verify no live residuals or scan/kill errors.",
            "Unknown cleanup creates terminal HOLD and attempts exact-owned-container closure; session reuse is denied.",
            "Host docker-exec client kill/reap is handled independently before cleanup and recorded."
        ],
        "preserved_engineering_full_task_evidence": ref(proof),
        "preserved_engineering_artifact_refs_rehashed": len(full["artifacts"]),
        "preserved_failed_runtime_review": ref(failed),
        "reuse_boundary": {
            "engineering_predicates_unchanged": True,
            "eligible_for_root_considered_reuse": ["Unchanged public engineering assets and full-task predicate definitions", "Preserved private construction witness and actual CAD/cutter/media feasibility evidence", "Unchanged private geometry, resource-ledger and controller source semantics"],
            "not_reusable_as_successor_acceptance": ["Failed predecessor lifecycle/isolation/reset evidence", "Old session identity, private resource ledger/key/head, charged-action receipts, checkpoint seal or event receipts", "Claims that old native workers executed under the successor runtime code binding"],
            "old_authority_receipts_may_be_rebound_or_copied": False,
            "reason": "Ledger/checkpoint bindings include exact session, public/image/evaluator/runtime-code identities. The successor runtime digest differs. New sessions require their own fresh authority, actions, event and seals; copying or relabeling prior receipts is not valid.",
            "fresh_successor_evidence_required": ["Actual successor cleanup/persistence/reset and public-only runtime review", "Independent required boundary/native negative cases on the selected successor", "Any successor-authority or fullflow coverage required by root's final evidence-reuse decision"]
        },
        "acceptance_judgment": None,
        "root_decides_fullflow_evidence_reuse": True,
        "successor_runtime_admitted": False,
        "model_scored": False,
        "note": "This source comparison preserves, rather than rewrites, prior evidence. It does not assert successor native execution or final admission."
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, ensure_ascii=False))
