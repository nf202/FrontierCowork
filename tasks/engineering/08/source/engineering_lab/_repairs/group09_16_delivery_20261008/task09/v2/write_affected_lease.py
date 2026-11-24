#!/usr/bin/env python3
"""Wrap an actual coordinator grant in a hashed operator transcript, not a signature."""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("task09_affected_lease_runner", HERE / "run_affected_flow.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
broker, engine = runner.broker, runner.engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transcript", type=Path, required=True)
    parser.add_argument("--freeze", type=Path, required=True)
    parser.add_argument("--expires-at", required=True)
    parser.add_argument("--lease-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    transcript = json.loads(args.transcript.read_text())
    if transcript.get("sender") != "/root/runtime_slot_coordinator" or transcript.get("status") != "GRANTED" or not transcript.get("message"):
        raise ValueError("actual coordinator grant transcript required")
    frozen = json.loads((args.freeze / "freeze.json").read_text())
    if frozen["broker_code"] != broker.code_binding() or frozen["evaluator"] != broker.evaluator_binding():
        raise ValueError("freeze runtime/evaluator changed")
    if engine.digest(engine.inventory(args.freeze / "public")) != frozen["public_digest"]:
        raise ValueError("frozen public changed")
    if args.output.exists():
        raise ValueError("do not overwrite earlier leases")
    lease = {
        "schema": "task09-v2-affected-flow-lease/v1", "status": "GRANTED",
        "lease_id": args.lease_id, "coordinator": transcript["sender"],
        "holder": "/root/manage09_16_delivery", "task": broker.TASK,
        "issued_at": datetime.now(timezone.utc).isoformat(), "expires_at": args.expires_at,
        "public_digest": frozen["public_digest"], "image_id": broker.IMAGE,
        "broker_code": broker.code_binding(), "evaluator": broker.evaluator_binding(),
        "resources": {"cpus": 1, "memory_bytes": 1073741824, "max_native_workers_concurrent": 1},
        "native_worker_calls": 7, "duration_seconds": 900, "output_limit_bytes": 35 * 1024 * 1024,
        "prior_input_hashes": runner.prior_hashes(),
        "runner_sha256": engine.sha(HERE / "run_affected_flow.py"),
        "coordinator_evidence": {"path": str(args.transcript.resolve()), "sha256": engine.sha(args.transcript)},
        "cryptographic_coordinator_signature": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    engine.write(args.output, lease)
    print(json.dumps({"path": str(args.output.resolve()), "sha256": engine.sha(args.output)}, indent=2))


if __name__ == "__main__":
    main()
