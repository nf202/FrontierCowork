#!/usr/bin/env python3
"""Bind completed independent evidence to the central delivery schema.

This script writes only a new admission manifest. The central checker determines
readiness and no missing check is converted into a pass here.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def ref(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review", required=True, type=Path)
    ap.add_argument("--native-evidence", required=True, type=Path)
    ap.add_argument("--native-entrypoint", required=True, type=Path)
    ap.add_argument("--private-witness", required=True, type=Path)
    ap.add_argument("--compatibility-evidence", type=Path)
    args = ap.parse_args()
    conf = json.loads((ROOT / "runtime_config.json").read_text())
    review = json.loads(args.review.read_text())
    native = json.loads(args.native_evidence.read_text())
    if review["task"] != conf["task"] or review["frozen_export_digest"] != conf["public_digest"]:
        raise ValueError("independent review identity/freeze mismatch")
    if review["reviewer_id"] == "/root/manage01_delivery/builder":
        raise ValueError("builder cannot supply independent review")
    if native.get("scope") != "full_task" or native.get("executed") is not True or native.get("exit_code") != 0:
        raise ValueError("full native task has not completed successfully")
    entry = args.native_entrypoint.resolve()
    argv = native.get("resolved_argv", native["argv"])
    if str(entry) not in argv:
        raise ValueError("native entrypoint does not match executed argv")
    path = ROOT / "admission_manifest.json"
    if path.exists() or path.is_symlink():
        raise ValueError("preserve existing admission record; new version required")
    manifest = {"admission_schema": "delivery-admission/v1", "task": conf["task"],
        "builder_id": "/root/manage01_delivery/builder",
        "public": {"root": conf["public_root"], "prompt": "blind_prompt.md", "required_inputs": ["DELIVERY.md", "task_card.md", "source_trace.md", "starter/assets/edge_controller.sv", "starter/assets/flow.sdc", "starter/assets/openroad_config.mk", "starter/assets/power.cir", "starter/assets/loadstep.csv", "starter/assets/analog_monitor.sp", "starter/assets/package_fixture.FCStd", "starter/assets/package_envelope.step", "starter/assets/eco_initial.md"]},
        "frozen_export": {"inventory": ref(ROOT / "freeze_inventory.json"), "digest": conf["public_digest"]},
        "evaluator": {"argv": [sys.executable, "-B", conf["engine"], "evaluate", "--session-root", "SUBMISSION"], "entrypoint": ref(conf["engine"]), "code": conf["engine_code"]},
        "native_test": {"argv": argv, "entrypoint": ref(entry), "runtime": native.get("runtime", " + ".join(native.get("runtime_images", [conf["native_image"]]))), "evidence": ref(args.native_evidence)},
        "operator_private_files": [ref(args.private_witness), ref(entry), ref(ROOT / "operator/runtime.py"), ref(ROOT / "operator/candidate.py")],
        "review": {"report": ref(args.review)},
        "runtime_handoff": {"configuration": ref(ROOT / "runtime_config.json"), "hard_model_tool_confinement": False, "tool_boundary": "Fixed scoped broker protocol plus complete external tool-trace audit", "outside_private_read_invalidates_trial": True},
        "harbor": {"status": "HOLD_NATIVE_BRIDGE", "formal_runtime_verified": False}, "model_result": None}
    if args.compatibility_evidence:
        manifest["native_evidence_version_compatibility"] = {
            "report": ref(args.compatibility_evidence),
            "scope": "Root-authorized narrow numeric parser correction; original native wrapper version and completed outputs retained, with independent dependency proof.",
            "prior_native_execution_relabelled": False,
            "fresh_contestant_uses_final_evaluator_and_runtime": True,
        }
    if native.get("native_execution_reused"):
        manifest["native_test"]["execution_mode"] = "verified_complete_native_evidence_reuse"
        manifest["native_test"]["reran_native"] = False
        manifest["native_test"]["original_helper_failure_preserved"] = True
    with path.open("x") as stream:
        stream.write(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"manifest": ref(path), "readiness": "CENTRAL_CHECK_REQUIRED", "model_result": None}))


if __name__ == "__main__":
    main()
