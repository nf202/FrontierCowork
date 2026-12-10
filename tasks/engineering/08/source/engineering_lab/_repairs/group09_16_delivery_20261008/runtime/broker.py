#!/usr/bin/env python3
"""Operator lifecycle for the 09/16 delivery runtime.

Only execute() and checkpoint_r0() with one operator-fixed session are participant operations.
No evaluator, witness, signing material or host directory is exposed by it.
"""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
import time
import uuid

GROUP = Path(__file__).resolve().parents[1]
RUNTIME = Path(__file__).resolve().parent
BASE = GROUP.parent / "package333840_delivery_20261008" / "sandbox.py"
SPEC = importlib.util.spec_from_file_location("delivery_runtime_09_16_base", BASE)
engine = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(engine)
engine.HERE = RUNTIME
engine.TASKS = {
    "09": {"image": "sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8", "prompt": "task.md"},
    "16": {"image": "sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8", "prompt": "task.md"},
}


def canonical_digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


engine.digest = canonical_digest

OUTPUT_LIMIT = 2 * 1024 * 1024


def _clear_background(record):
    # No participant process may outlive its request. Files and the container
    # remain persistent; process 1 is the broker-owned sleep. This root-only
    # operator operation is never exposed as a participant command.
    script = """import json,os,pathlib,signal
me=os.getpid(); killed=[]
for p in pathlib.Path('/proc').iterdir():
 if p.name.isdigit() and int(p.name) not in (1,me):
  try:
   status=(p/'status').read_text(); uid=int(next(x for x in status.splitlines() if x.startswith('Uid:')).split()[1])
   if uid==65534: os.kill(int(p.name),signal.SIGKILL); killed.append(int(p.name))
  except (FileNotFoundError,ProcessLookupError,PermissionError): pass
print(json.dumps({'terminated_participant_pids':killed}))
"""
    return json.loads(engine.checked(["exec", "--user=0:0", record["container"], "/usr/bin/python3", "-c", script], 10))


def bounded_execute(session, script, timeout=60):
    if type(script) is not str or len(script.encode("utf-8")) > 131072:
        raise ValueError("script must be at most 128 KiB")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or not 1 <= timeout <= 180:
        raise ValueError("timeout must be finite and between 1 and 180 seconds")
    root, record = engine.load_session(session)
    engine.inspect_session(record)
    if engine.digest(engine.inventory(record["public_root"])) != record["public_digest"]:
        raise ValueError("public bytes changed")
    audit_root = root / "operator" / ("exec-" + str(time.time_ns()))
    audit_root.mkdir()
    args = ["docker", "exec", "--user=" + engine.UID, "--workdir=/submission", record["container"], "/usr/bin/timeout", "--signal=TERM", "--kill-after=3", str(timeout), "/bin/bash", "--noprofile", "--norc", "-c", script]
    stdout_path, stderr_path = audit_root / "stdout.txt", audit_root / "stderr.txt"
    limit_exceeded = False
    host_timeout = False
    started = time.monotonic()
    cleanup = None
    written = 0
    try:
        with stdout_path.open("wb") as stdout, stderr_path.open("wb") as stderr:
            process = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            streams = selectors.DefaultSelector()
            for pipe, target in ((process.stdout, stdout), (process.stderr, stderr)):
                os.set_blocking(pipe.fileno(), False)
                streams.register(pipe, selectors.EVENT_READ, target)
            while streams.get_map() or process.poll() is None:
                if time.monotonic() - started > timeout + 8:
                    host_timeout = True
                    break
                ready = streams.select(0.05) if streams.get_map() else []
                if not streams.get_map() and process.poll() is None:
                    time.sleep(0.05)
                for key, _ in ready:
                    chunk = os.read(key.fileobj.fileno(), 65536)
                    if not chunk:
                        streams.unregister(key.fileobj)
                        key.fileobj.close()
                        continue
                    remaining = OUTPUT_LIMIT - written
                    key.data.write(chunk[:remaining])
                    written += min(len(chunk), remaining)
                    if len(chunk) > remaining:
                        limit_exceeded = True
                        break
                if limit_exceeded:
                    break
            streams.close()
            if process.poll() is None and (limit_exceeded or host_timeout):
                cleanup = _clear_background(record)
                process.kill()
            code = process.wait(timeout=10)
    finally:
        cleanup = _clear_background(record)
    def bounded_text(path, maximum):
        with path.open("rb") as stream:
            return stream.read(maximum).decode("utf-8", errors="replace")
    result = {
        "exit_code": 125 if limit_exceeded else 124 if host_timeout else code,
        "stdout": bounded_text(stdout_path, 200000),
        "stderr": bounded_text(stderr_path, 50000),
        "output_limit_exceeded": limit_exceeded,
        "host_timeout": host_timeout,
    }
    engine.write(audit_root / "receipt.json", {
        "script_sha256": hashlib.sha256(script.encode()).hexdigest(),
        "timeout_sec": timeout,
        "output_limit_bytes": OUTPUT_LIMIT,
        "cleanup": cleanup,
        "result": result,
    })
    return result


engine.execute = bounded_execute


def code_binding():
    return [
        {"path": str(path), "sha256": engine.sha(path)}
        for path in (BASE, Path(__file__).resolve(), RUNTIME / "native_worker.py")
    ]


def evaluator_binding(task):
    entrypoint = GROUP / ("task" + task) / "operator" / "evaluate.py"
    if not entrypoint.is_file():
        raise ValueError("independent operator evaluator is missing")
    files = [entrypoint, entrypoint.parent / "geometry_goal.py"]
    if any(not p.is_file() for p in files):
        raise ValueError("private native goal evaluator is missing")
    return [{"path": str(p), "sha256": engine.sha(p)} for p in files]


def require_code_binding(record):
    if record.get("broker_code") != code_binding():
        raise ValueError("broker code is not bound to this freeze; review a new version")


def freeze(task):
    """Freeze only a complete, deliberately selected public delivery."""
    source = GROUP / ("task" + task) / "public"
    if not (source / engine.TASKS[task]["prompt"]).is_file():
        raise ValueError("task public delivery is incomplete")
    before = engine.inventory(source)
    export_digest = engine.digest(before)
    destination = RUNTIME / "freezes" / ("task" + task + "-" + export_digest)
    if not destination.exists():
        destination.mkdir(parents=True)
        shutil.copytree(source, destination / "public")
        if before != engine.inventory(source) or before != engine.inventory(destination / "public"):
            raise ValueError("public source changed during freeze")
        engine.write(destination / "inventory.json", before)
        engine.write(destination / "freeze.json", {
            "task": task,
            "public_digest": export_digest,
            "source": str(source),
            "image_id": engine.TASKS[task]["image"],
            "broker_code": code_binding(),
            "evaluator": evaluator_binding(task),
            "model_scored": False,
        })
    record = json.loads((destination / "freeze.json").read_text())
    if engine.inventory(destination / "public") != before:
        raise ValueError("frozen public changed; create a new reviewed version")
    require_code_binding(record)
    if record.get("evaluator") != evaluator_binding(task):
        raise ValueError("operator evaluator changed; create a new reviewed version")
    return destination


def create(task, frozen):
    record = json.loads((Path(frozen) / "freeze.json").read_text())
    require_code_binding(record)
    return engine.create(task, frozen)


def execute(session_id, script, timeout=60):
    """Participant operation; the operator fixes session_id before dispatch."""
    root, record = engine.load_session(session_id)
    freeze_record = json.loads((Path(record["public_root"]).parent / "freeze.json").read_text())
    require_code_binding(freeze_record)
    with (root / "operator/broker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return bounded_execute(session_id, script, timeout)


def evaluate(session_id, phase):
    """External native grading; only checkpoint is exposed as a task action."""
    if phase not in ("checkpoint", "final"):
        raise ValueError("unsupported grading phase")
    root, record = engine.load_session(session_id)
    frozen = json.loads((Path(record["public_root"]).parent / "freeze.json").read_text())
    require_code_binding(frozen)
    if record["task"] != "09" or frozen.get("evaluator") != evaluator_binding("09"):
        raise ValueError("unbound evaluator or unsupported task")
    with (root / "operator/broker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        engine.inspect_session(record)
        if engine.digest(engine.inventory(record["public_root"])) != record["public_digest"]:
            raise ValueError("public bytes changed")
        _clear_background(record)
        candidate = Path(record["submission_root"]) / "output"
        candidate_inventory = engine.inventory(candidate)
        total_bytes = sum((candidate / row["path"]).stat().st_size for row in candidate_inventory["files"])
        if total_bytes > 64 * 1024 * 1024:
            raise ValueError("submission exceeds the 64 MiB native replay limit")
        attempt = root / "operator" / (phase + "-" + uuid.uuid4().hex)
        attempt.mkdir()
        snapshot = attempt / "submission"
        shutil.copytree(candidate, snapshot)
        if engine.inventory(snapshot) != candidate_inventory or engine.inventory(candidate) != candidate_inventory:
            raise ValueError("submission changed during snapshot")
        grading, authority = attempt / "grading", root / "operator/authority"
        grading.mkdir()
        authority.mkdir(mode=0o700, exist_ok=True)
        authority.chmod(0o700)
        command_file = attempt / "native_command.json"
        engine.write(command_file, [
            sys.executable, str(RUNTIME / "native_worker.py"),
            "--public", record["public_root"],
            "--goal-script", str(GROUP / "task09/operator/geometry_goal.py"),
            "--revision", "{revision}", "--out", "{out}", "--stage", "{stage}",
            "--bulletin", "{bulletin}",
        ])
        argv = [
            sys.executable, str(GROUP / "task09/operator/evaluate.py"),
            "--public", record["public_root"], "--submission", str(snapshot),
            "--output", str(grading), "--seal-dir", str(authority), "--phase", phase,
            "--replay-command-json", str(command_file),
        ]
        environment = dict(os.environ, T09_SESSION_ID=session_id, T09_IMAGE_ID=record["image_id"], T09_PUBLIC_DIGEST=record["public_digest"], T09_RUNTIME_CODE_DIGEST=engine.digest(code_binding()))
        engine.checked(["pause", record["container"]])
        try:
            # Host controller handles only JSON, hashes and HMAC. All candidate
            # native readback runs through the minimal worker, without secrets.
            result = subprocess.run(argv, env=environment, text=True, capture_output=True, timeout=660)
        finally:
            engine.checked(["unpause", record["container"]])
        evidence = {
            "schema": "task09-external-grading-run/v1", "phase": phase,
            "argv": argv, "exit_code": result.returncode,
            "stdout": result.stdout[-200000:], "stderr": result.stderr[-50000:],
            "public_digest": record["public_digest"], "candidate_inventory": candidate_inventory,
            "evaluator": frozen["evaluator"], "authority_mounted_in_native_worker": False,
            "participant_paused_during_native_replay": True, "model_scored": False,
        }
        engine.write(attempt / "run.json", evidence)
        if result.returncode != 0 or not (grading / "evaluation.json").is_file():
            return {"checkpoint_accepted": False, "goal": False, "error": "external native replay failed"}
        evaluation = json.loads((grading / "evaluation.json").read_text())
        if phase == "checkpoint" and evaluation.get("checkpoint_accepted") is True and evaluation.get("issues") == []:
            for name in ("bulletin.json", "bulletin_receipt.json"):
                payload = grading / name
                destination = Path(record["event_root"]) / name
                if not payload.is_file() or payload.is_symlink():
                    raise ValueError("external grader omitted a valid event file")
                if destination.exists() and destination.read_bytes() != payload.read_bytes():
                    raise ValueError("an incompatible bulletin already exists")
                shutil.copy2(payload, destination)
                destination.chmod(0o444)
            return {"checkpoint_accepted": True, "event_paths": ["/event/bulletin.json", "/event/bulletin_receipt.json"], "goal": False}
        return {"checkpoint_accepted": False, "goal": evaluation.get("goal") is True, "issues": evaluation.get("issues", [])}


def checkpoint_r0(session_id):
    return evaluate(session_id, "checkpoint")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("freeze")
    p.add_argument("--task", choices=engine.TASKS, required=True)
    p = commands.add_parser("create")
    p.add_argument("--task", choices=engine.TASKS, required=True)
    p.add_argument("--freeze", required=True)
    for name in ("exec", "probe", "stop", "checkpoint_r0", "grade_final"):
        p = commands.add_parser(name)
        p.add_argument("--session", required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        result = {"freeze": str(freeze(args.task)), "model_scored": False}
    elif args.command == "create":
        result = create(args.task, args.freeze)
    elif args.command == "probe":
        result = engine.probe(args.session)
    elif args.command == "stop":
        engine.stop(args.session)
        result = {"stopped": args.session}
    elif args.command == "checkpoint_r0":
        result = checkpoint_r0(args.session)
    elif args.command == "grade_final":
        result = evaluate(args.session, "final")
    else:
        request = json.load(sys.stdin)
        if not isinstance(request, dict) or set(request) - {"script", "timeout"}:
            raise ValueError("unsupported participant operation")
        result = execute(args.session, request["script"], request.get("timeout", 60))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
