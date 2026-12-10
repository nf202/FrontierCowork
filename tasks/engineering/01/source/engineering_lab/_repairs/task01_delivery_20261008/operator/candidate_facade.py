#!/usr/bin/env python3
"""No-host-argument JSON facade preserving the frozen public task01 API."""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import candidate

CONTROLS = {
    "task01-pnr": {"action": "stage", "stage": "pnr"},
    "task01-spice": {"action": "stage", "stage": "spice"},
    "task01-cad": {"action": "stage", "stage": "cad"},
    "task01-bulletin": {"action": "bulletin"},
    "task01-release": {"action": "release"},
    "task01-evaluate": {"action": "evaluate"},
}


def unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key")
        value[key] = item
    return value


def normalize(request):
    if not isinstance(request, dict) or set(request) - {"argv", "cwd", "stdin", "timeout_seconds"}:
        raise ValueError("accepts only argv, cwd, stdin and optional timeout_seconds")
    validated = candidate.validate({"action": "exec", **request})
    argv = validated["argv"]
    if argv[0] in CONTROLS:
        if len(argv) != 1 or validated["stdin"]:
            raise ValueError("reserved public control takes no arguments or stdin")
        return CONTROLS[argv[0]]
    return validated


def main(run_id):
    try:
        if len(sys.argv) != 1:
            raise ValueError("fixed endpoint accepts no host command-line arguments")
        if not sys.flags.isolated:
            raise ValueError("fixed endpoint must be invoked with Python -I")
        raw = sys.stdin.buffer.read(candidate.MAX_REQUEST + 1)
        if len(raw) > candidate.MAX_REQUEST:
            raise ValueError("request exceeds 4 MiB")
        public_request = json.loads(raw, object_pairs_hook=unique)
        request = normalize(public_request)
        argv = [sys.executable, "-I", "-B", str(Path(__file__).resolve().parent / "candidate.py"), "--run-id", run_id]
        # Model bytes are never shell text or host flags. The only variable
        # content is serialized JSON stdin to this fixed trusted dispatcher.
        result = subprocess.run(argv, input=json.dumps(request), text=True,
                                capture_output=True,
                                timeout=1900 if request["action"] != "exec" else request["timeout_seconds"] + 60)
        # Preserve exactly the public JSON (including reserved control argv)
        # alongside the private normalized action. The external trace auditor
        # compares these outer records, then follows the hashed backend link.
        response = json.loads(result.stdout)
        if "command_id" in response:
            root = candidate.session_root(run_id)
            command_id = response["command_id"]
            source = root / "broker" / "commands" / command_id
            target = root / "broker" / "facade_commands" / command_id
            target.mkdir()
            candidate.write_json(target / "request.json", public_request)
            receipt = json.loads((source / "receipt.json").read_text())
            receipt.update({"schema": "task01-facade-command/v2",
                            "request_sha256": hashlib.sha256(candidate.canonical(public_request)).hexdigest(),
                            "backend_request_sha256": hashlib.sha256((source / "request.json").read_bytes()).hexdigest(),
                            "backend_receipt_sha256": hashlib.sha256((source / "receipt.json").read_bytes()).hexdigest(),
                            "public_api_equivalent": True})
            for kind in ("stdout", "stderr"):
                (target / (kind + ".bin")).write_bytes((source / (kind + ".bin")).read_bytes())
            candidate.write_json(target / "receipt.json", receipt)
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        return result.returncode
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "INFRA_HOLD", "error": str(exc)}))
        return 125


if __name__ == "__main__":
    raise SystemExit("Operator creates a session-specific fixed endpoint; do not call this module directly.")
