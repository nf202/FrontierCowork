#!/usr/bin/env python3
"""Create one fresh admitted task09 session only after exact operator activation."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
BROKER = HERE / "runtime_r3/broker.py"
FREEZE = HERE / "runtime_r3/freezes/09R2-798c29157749f85e2d2c2b7e284e5e7d55eecc76f8d377b3ef39cc8de54ebb14-runtime-68fa7dd193f823b7"
BINDINGS = {
    HERE / "delivery_manifest.json": "22f17eadf68806df799fdceedba0c527dd961c8e94c40930a8f31c569c2d4c51",
    HERE.parents[1] / "review/task09_v2_delivery_review.json": "adae3d996f610123947edee47db9afbc41900ae31d709e814f9e3257295207e0",
    BROKER: "2443dd07979eef35007e6edf34f6b2c296115925c0feb8c8509fb933492fe805",
    FREEZE / "freeze.json": "6f233ebcd7910d03766be7b69525941bc345cb1cacd57966d91f0771493c3085",
    HERE / "PARTICIPANT_BRIEF_R3_TEMPLATE.md": "8616ed5aa23f1c3f88cb464c237d013df7dcd6c0dfd5195c4d043755f6bf53aa",
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grant-file", type=Path, required=True)
    parser.add_argument("--grant-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if sha(args.grant_file) != args.grant_sha256:
        raise ValueError("activation transcript changed")
    activation = json.loads(args.grant_file.read_text())
    if (activation.get("status") != "GRANTED" or activation.get("task") != "09R2"
            or activation.get("scope") != "fresh_pristine_immediate_dispatch"
            or not activation.get("coordinator_message") or not activation.get("dispatcher_message")):
        raise ValueError("fresh immediate-dispatch activation is missing")
    for path, expected in BINDINGS.items():
        if sha(path) != expected:
            raise ValueError("sealed delivery dependency changed: " + str(path))
    output = args.output.resolve()
    if not output.is_relative_to(HERE / "dispatch") or output.exists():
        raise ValueError("new task-owned dispatch evidence directory required")
    workspace = HERE.parents[4]
    check = subprocess.run([sys.executable, "-B", str(workspace / "_repairs/delivery_admission_20261008/admission.py"),
                            "--workspace", str(workspace), "--check", str(HERE / "delivery_manifest.json")],
                           capture_output=True, text=True, timeout=30)
    admission = json.loads(check.stdout)
    if check.returncode or admission.get("status") != "READY" or admission.get("missing") != []:
        raise ValueError("current scoped admission does not pass")
    output.mkdir(parents=True)
    spec = importlib.util.spec_from_file_location("task09_fresh_dispatch_operator", BROKER)
    broker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(broker)
    session = None
    evidence = {"schema": "task09-fresh-pristine-dispatch/v1", "passed": False,
                "activation": {"path": str(args.grant_file.resolve()), "sha256": args.grant_sha256},
                "sealed_files": [{"path": str(path), "sha256": expected} for path, expected in BINDINGS.items()],
                "admission": admission, "model_launched_by_creator": False,
                "model_scored": False, "hard_model_tool_confinement": False}
    path = output / "pristine_handoff.json"
    try:
        session = broker.create(FREEZE)
        root, record, freeze = broker._checked_session(session["session"])
        probe = broker.engine.probe(session["session"])
        if probe.get("passed") is not True:
            raise ValueError("fresh public-only boundary probe failed")
        submission = broker.engine.inventory(record["submission_root"])
        event = broker.engine.inventory(record["event_root"])
        ledger = broker._ledger(root, record)
        state = ledger._state(ledger._read())
        if submission["files"] or event["files"] or state["usage"] != {
                "stock_blanks_used": 0, "path_runs_used": 0, "export_attempts_used": 0}:
            raise ValueError("new session is not pristine")
        if any(Path(record["submission_root"]).iterdir()) or any(Path(record["event_root"]).iterdir()):
            raise ValueError("new session contains unexpected directories")
        template = (HERE / "PARTICIPANT_BRIEF_R3_TEMPLATE.md").read_text()
        brief = output / "participant_brief.md"
        filled = template.replace("FIXED_SESSION_ID", session["session"])
        brief.write_text(filled)
        if brief.read_text() != filled or "FIXED_SESSION_ID" in filled:
            raise ValueError("participant brief readback failed")
        evidence.update(passed=True, session=session, boundary_probe=probe,
                        pristine_submission=submission, pristine_event=event, trusted_usage=state["usage"],
                        public_only_brief={"path": str(brief), "sha256": sha(brief)},
                        original_authority_copied_or_rebound=False,
                        participant_alive_for_immediate_authorized_dispatch=True)
        serialized = json.dumps(evidence, indent=2) + "\n"
        path.write_text(serialized)
        if path.read_text() != serialized or json.loads(path.read_text()) != evidence:
            raise ValueError("pristine handoff readback failed")
        handoff_sha = sha(path)
    except Exception as exc:
        evidence["passed"] = False
        evidence["error"] = type(exc).__name__ + ": " + str(exc)
        if session:
            try:
                broker.engine.stop(session["session"])
                evidence["failed_setup_session_removed"] = True
            except Exception as cleanup:
                evidence["cleanup_error"] = str(cleanup)
        try:
            path.write_text(json.dumps(evidence, indent=2) + "\n")
        except Exception as persistence:
            print(json.dumps({"session": session, "handoff_failure": evidence,
                              "failure_record_write_error": str(persistence)}), file=sys.stderr)
        raise
    print(json.dumps({"session": session["session"], "handoff": str(path), "sha256": handoff_sha,
                      "public_only_brief": evidence["public_only_brief"], "passed": True}, indent=2))


if __name__ == "__main__":
    main()
