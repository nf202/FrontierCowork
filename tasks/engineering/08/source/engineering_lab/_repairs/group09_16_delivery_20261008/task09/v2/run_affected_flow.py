#!/usr/bin/env python3
"""Operator-only affected resource flow; no execution without a bound lease.

Candidate construction is reused from the preserved v1 private witness, not
claimed to be fresh or model-generated. The v2 actions and grading are fresh.
"""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import time

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("task09_v2_author_broker", HERE / "runtime/broker.py")
broker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(broker)
engine = broker.engine
PRIOR = HERE.parent / "evidence/author_r2/witness"
INPUTS = ("workpiece.FCStd", "workpiece.step", "workpiece.obj", "rough.ngc", "finish.ngc",
          "timeline.csv", "masks.csv", "collision_ledger.csv")


def utc(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def prior_hashes():
    return {f"{stage}/{name}": engine.sha(PRIOR / stage / name)
            for stage in ("r0", "r1") for name in INPUTS}


def require_lease(path, expected, frozen):
    if engine.sha(path) != expected:
        raise ValueError("lease hash differs")
    lease = json.loads(path.read_text())
    record = json.loads((frozen / "freeze.json").read_text())
    if lease.get("schema") != "task09-v2-affected-flow-lease/v1" or lease.get("status") != "GRANTED":
        raise ValueError("explicit granted affected-flow lease required")
    if lease.get("coordinator") != "/root/runtime_slot_coordinator" or lease.get("holder") != "/root/manage09_16_delivery":
        raise ValueError("wrong lease authority/holder")
    if lease.get("task") != broker.TASK or lease.get("public_digest") != record["public_digest"]:
        raise ValueError("lease has wrong task/freeze")
    if lease.get("image_id") != broker.IMAGE or lease.get("broker_code") != broker.code_binding() or lease.get("evaluator") != broker.evaluator_binding():
        raise ValueError("lease runtime/checker hashes differ")
    if lease.get("resources") != {"cpus": 1, "memory_bytes": 1073741824, "max_native_workers_concurrent": 1}:
        raise ValueError("wrong resource limits")
    if lease.get("native_worker_calls") != 7 or lease.get("duration_seconds") != 900 or lease.get("output_limit_bytes") != 35 * 1024 * 1024:
        raise ValueError("wrong affected-flow scope")
    now = datetime.now(timezone.utc)
    if not utc(lease["issued_at"]) <= now or (utc(lease["expires_at"]) - now).total_seconds() < 900:
        raise ValueError("lease not active for full bounded flow")
    transcript = Path(lease["coordinator_evidence"]["path"])
    if engine.sha(transcript) != lease["coordinator_evidence"]["sha256"]:
        raise ValueError("coordinator transcript changed")
    message = json.loads(transcript.read_text())
    if message.get("sender") != lease["coordinator"] or message.get("status") != "GRANTED" or not message.get("message"):
        raise ValueError("missing actual coordinator activation transcript")
    if lease.get("runner_sha256") != engine.sha(Path(__file__)):
        raise ValueError("runner changed after grant binding")
    if lease.get("prior_input_hashes") != prior_hashes():
        raise ValueError("prior candidate construction changed after lease binding")
    return lease


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute-with-lease", action="store_true")
    parser.add_argument("--freeze", type=Path)
    parser.add_argument("--lease-file", type=Path)
    parser.add_argument("--lease-sha256")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.execute_with_lease:
        print(json.dumps({"execution": False, "task": broker.TASK,
                          "broker_code": broker.code_binding(), "evaluator": broker.evaluator_binding(),
                          "model_scored": False}, indent=2))
        return
    if not all((args.freeze, args.lease_file, args.lease_sha256, args.output)):
        raise ValueError("freeze, exact lease and new evidence output are required")
    lease = require_lease(args.lease_file.resolve(), args.lease_sha256, args.freeze.resolve())
    if args.output.exists():
        raise ValueError("fresh evidence directory required; preserve prior runs")
    args.output.mkdir(parents=True)
    started = time.monotonic()
    deadline = min(time.time() + 900, utc(lease["expires_at"]).timestamp())
    os.environ["T09_NATIVE_DEADLINE_EPOCH"] = str(deadline)
    original_checked = engine.checked

    def require_time():
        if deadline - time.time() < 45:
            raise TimeoutError("operator lease lacks action and closure margin")

    def deadline_checked(argv, timeout=30):
        # Every Docker control call is bounded by the cumulative operator lease,
        # with 35 seconds retained for final container closure and evidence.
        remaining = deadline - time.time() - 35
        if remaining < 1:
            raise TimeoutError("operator control deadline reached")
        return original_checked(argv, min(timeout, remaining))

    engine.checked = deadline_checked
    summary = {"schema": "task09-v2-affected-resource-flow/v1", "model_scored": False,
               "candidate_construction_reused": True, "prior_witness": str(PRIOR),
               "prior_input_hashes": prior_hashes(), "deadline_epoch": deadline,
               "lease_sha256": args.lease_sha256, "steps": [], "passed": False}
    session = None
    try:
        require_time()
        session = broker.create(args.freeze.resolve())
        summary["session"] = session
        output = Path(session["submission_root"]) / "output"
        output.mkdir(mode=0o777)
        require_time()
        boundary = engine.probe(session["session"])
        summary["steps"].append({"action": "public_boundary_probe", "passed": boundary.get("passed") is True})
        if boundary.get("passed") is not True:
            raise ValueError("public-only runtime boundary probe failed")
        require_time()
        pristine = broker.evaluate(session["session"], "final")
        summary["steps"].append({"action": "pristine_grade_final", "outcome": pristine})
        if pristine.get("goal") is not False:
            raise ValueError("pristine goal must be false")
        for stage in ("r0", "r1"):
            require_time()
            revision = output / stage
            revision.mkdir(mode=0o777)
            for name in INPUTS:
                shutil.copy2(PRIOR / stage / name, revision / name)
                (revision / name).chmod(0o666)
            allocation = broker.allocate_blank(session["session"], stage)
            blank_id = allocation["payload"]["blank_id"]
            summary["steps"].append({"action": "allocate_blank", "stage": stage, "receipt": allocation})
            for action in ("run_path", "export_revision"):
                require_time()
                outcome = getattr(broker, action)(session["session"], stage, blank_id)
                summary["steps"].append({"action": action, "stage": stage, "outcome": outcome})
                engine.write(args.output / "progress.json", summary)
                if outcome.get("accepted") is not True:
                    raise ValueError(action + " did not accept " + stage + ": " + str(outcome.get("issues")))
            if stage == "r0":
                require_time()
                result = broker.checkpoint_r0(session["session"])
                summary["steps"].append({"action": "checkpoint_r0", "outcome": result})
                if result.get("checkpoint_accepted") is not True:
                    raise ValueError("r0 checkpoint failed: " + str(result))
                for name in ("bulletin.json", "bulletin_receipt.json"):
                    shutil.copy2(Path(session["event_root"]) / name, output / name)
                    (output / name).chmod(0o666)
        manifest = json.loads((PRIOR / "revision_manifest.json").read_text())
        manifest.update(stock_blanks_used=2, path_runs_used=2, export_attempts_used=2,
                        rerun_commands=["operator allocate_blank/run_path/export_revision r0; checkpoint_r0",
                                        "operator allocate_blank/run_path/export_revision r1; grade_final"])
        engine.write(output / "revision_manifest.json", manifest)
        require_time()
        final = broker.evaluate(session["session"], "final")
        summary["steps"].append({"action": "grade_final", "outcome": final})
        summary["passed"] = final.get("goal") is True
        if not summary["passed"]:
            raise ValueError("final goal false: " + str(final))
    except Exception as exc:
        summary["error"] = type(exc).__name__ + ": " + str(exc)
    finally:
        if session is not None:
            try:
                def closure_checked(argv, timeout=30):
                    remaining = deadline - time.time()
                    if remaining < 1:
                        raise TimeoutError("closure deadline reached; operator must close exact owned container")
                    return original_checked(argv, min(timeout, remaining))
                engine.checked = closure_checked
                engine.stop(session["session"])
                summary["container_removed"] = True
            except Exception as exc:
                summary["container_removed"] = False
                summary["closure_error"] = str(exc)
            try:
                root, _ = engine.load_session(session["session"])
                summary["session_evidence_root"] = str(root)
                summary["session_bytes"] = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
            except Exception as exc:
                summary["inventory_error"] = str(exc)
        engine.checked = original_checked
        summary["elapsed_seconds"] = time.monotonic() - started
        summary["within_lease_duration"] = summary["elapsed_seconds"] <= 900
        summary["within_output_limit"] = summary.get("session_bytes", 0) <= lease["output_limit_bytes"]
        summary["passed"] = summary["passed"] and summary.get("container_removed") is True and summary["within_lease_duration"] and summary["within_output_limit"]
        engine.write(args.output / "affected_flow.json", summary)
    print(json.dumps(summary, indent=2))
    if not summary["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
