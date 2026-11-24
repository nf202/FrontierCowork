#!/usr/bin/env python3
"""Append-only transport successor; never transfer or manufacture model results."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def ref(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    old_path = ROOT / "admission_manifest.json"
    old = json.loads(old_path.read_text())
    review_path = ROOT / "validator/review_transport_v2.json"
    review = json.loads(review_path.read_text())
    conf = json.loads((ROOT / "runtime_config.json").read_text())
    assert review["task"] == old["task"] == conf["task"]
    assert review["frozen_export_digest"] == old["frozen_export"]["digest"] == conf["public_digest"]
    assert all(gate["passed"] for gate in review["checks"].values())
    assert old["evaluator"]["code"] == conf["engine_code"]
    for item in conf["engine_code"]:
        assert ref(item["path"]) == item
    snapshots = []
    for item in old["operator_private_files"][2:4]:
        path = ROOT / "operator/snapshots/transport_v1" / Path(item["path"]).name
        snapshot = ref(path)
        assert snapshot["sha256"] == item["sha256"]
        snapshots.append({"original_reference": item, "preserved_snapshot": snapshot})
    old["operator_private_files"] = [ref(item["path"]) for item in old["operator_private_files"]]
    old["operator_private_files"].append(ref(ROOT / "operator/candidate_facade.py"))
    old["review"] = {"report": ref(review_path)}
    old["evaluator"]["argv"].insert(1, "-I")
    old["runtime_handoff"]["transport"] = "fixed-no-host-args-json-stdin/v2"
    old["runtime_handoff"]["candidate_api"] = "Literal JSON argv/cwd/stdin, optional timeout_seconds; reserved singleton public control argv"
    old["runtime_handoff"]["public_evaluate_semantics_preserved"] = True
    old["runtime_handoff"]["external_trace_command_records"] = "runs/<run-id>/broker/facade_commands"
    old["transport_successor"] = {
        "prior_admission": ref(old_path), "prior_review": ref(ROOT / "validator/review.json"),
        "old_operator_bytes_preserved": snapshots,
        "public_and_evaluator_unchanged": True, "native_execution_relabelled": False,
        "scientific_retest": False,
        "scope": "Fixed JSON facade, isolated trusted imports, command lifetime cleanup and external trace request equivalence. Public event actions and evaluator semantics unchanged.",
    }
    path = ROOT / "admission_manifest_transport_v2.json"
    with path.open("x") as out:
        out.write(json.dumps(old, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"manifest": ref(path), "status": "CENTRAL_CHECK_REQUIRED"}, indent=2))


if __name__ == "__main__":
    main()
