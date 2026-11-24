#!/usr/bin/env python3
"""Run the central checker and record the exact pristine successor handoff."""
import json
from pathlib import Path
import subprocess
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import ROOT, inspect, sha


def ref(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": sha(path)}


def main():
    workspace = ROOT.parents[2]
    manifest = ROOT / "admission_manifest_transport_v2.json"
    checker = workspace / "_repairs/delivery_admission_20261008/admission.py"
    registry = workspace / "engineering_lab/_repairs/delivery_identity_20261008_r6.json"
    argv = [sys.executable, "-I", "-B", str(checker), "--identity-registry", str(registry), "--check", str(manifest)]
    process = subprocess.run(argv, capture_output=True, text=True, check=True)
    central = json.loads(process.stdout)
    assert central["status"] == "READY" and central["missing"] == [], central
    state, container, checks = inspect("candidate-02")
    run = ROOT / "runs/candidate-02"
    assert list((run / "broker/commands").iterdir()) == []
    assert list((run / "broker/facade_commands").iterdir()) == []
    assert sorted(p.name for p in (run / "workspace/output").iterdir()) == ["events.json"]
    preflight = json.loads((run / "broker/pristine_preflight_v2.json").read_text())
    assert preflight["passed"] and preflight["initial_goal"] is False
    assert preflight["container_id"] == state["container_id"]
    assert container["State"]["Running"] and not container["State"]["Paused"]
    ready = {"schema": "task01-ready-handoff/v2", "status": "READY_FOR_AUTHORIZED_DISPATCH_WITH_EXTERNAL_TRACE_AUDIT",
             "task": state["task"], "manifest": ref(manifest), "central_check": central,
             "central_argv": argv, "central_checker": ref(checker), "identity_registry": ref(registry),
             "review": ref(ROOT / "validator/review_transport_v2.json"),
             "transport_actual_evidence": ref(ROOT / "validator/evidence/transport_v2_final/report.json"),
             "public_digest": central["frozen_export_digest"], "evaluator_code_digest": central["evaluator_code_digest"],
             "candidate": {"run_id": "candidate-02", "container_id": state["container_id"],
                           "state": ref(run / "broker/state.json"), "endpoint": ref(run / "broker/endpoint.py"),
                           "broker_argv": state["broker_argv"], "pristine_preflight": ref(run / "broker/pristine_preflight_v2.json"),
                           "initial_goal": False, "candidate_requests_before_dispatch": 0,
                           "external_audit_commands": str(run / "broker/facade_commands")},
             "launch_handoff": ref(ROOT / "LAUNCH_HANDOFF_V2.md"),
             "public_runtime_brief": ref(ROOT / "PUBLIC_RUNTIME_BRIEF_V2.md"),
             "prior_admission_preserved": ref(ROOT / "admission_manifest.json"),
             "public_evaluator_unchanged": True, "native_relabelled": False,
             "hard_model_tool_confinement": False, "complete_external_trace_audit_required": True,
             "dispatch_owner": "/root/blind_dispatch_coordinator", "model_started": False, "model_result": None,
             "harbor_status": "SOURCE_ONLY_HOLD_NATIVE_BRIDGE"}
    out = ROOT / "READY_TRANSPORT_V2.json"
    with out.open("x") as stream:
        stream.write(json.dumps(ready, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"ready": ref(out), "manifest": ref(manifest), "handoff": ready["launch_handoff"], "status": ready["status"]}, indent=2))


if __name__ == "__main__":
    main()
