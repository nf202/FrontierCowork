#!/usr/bin/env python3
"""Fixed task01 broker; model supplies one JSON request, never host arguments."""
from __future__ import annotations

import argparse
import base64
import fcntl
import hashlib
import json
import math
from pathlib import PurePosixPath
from pathlib import Path
import subprocess
import sys
import time

# -I omits the script directory. Add only this fixed operator-owned module
# directory, never a contestant cwd, environment path or request-derived path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import DOCKER, ROOT, canonical, check_space, config, engine, inspect, session_root, write_json

MAX_REQUEST = 4 * 1024 * 1024
MAX_OUTPUT = 2 * 1024 * 1024
SUPERVISOR = r'''
import base64, json, os, selectors, signal, subprocess, sys, tempfile, time
r=json.load(sys.stdin); limit=2*1024*1024
for d in (os.environ['HOME'],os.environ['XDG_CACHE_HOME']): os.makedirs(d,exist_ok=True)
start=time.monotonic(); timed_out=False; output_limit=False; killed_at=None
with tempfile.TemporaryFile() as inp:
    inp.write(r.get('stdin','').encode()); inp.seek(0)
    try:
        child=subprocess.Popen(r['argv'],cwd=r['cwd'],stdin=inp,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    except OSError as exc:
        print(json.dumps({'exit_code':127,'stdout_b64':'','stderr_b64':base64.b64encode(str(exc).encode()).decode(),'timed_out':False,'output_limit_exceeded':False,'elapsed_seconds':time.monotonic()-start})); sys.exit(0)
    sel=selectors.DefaultSelector(); sel.register(child.stdout,selectors.EVENT_READ,'stdout'); sel.register(child.stderr,selectors.EVENT_READ,'stderr')
    bufs={'stdout':bytearray(),'stderr':bytearray()}
    while sel.get_map() or child.poll() is None:
        if killed_at is None and time.monotonic()-start>r['timeout_seconds']:
            timed_out=True; killed_at=time.monotonic()
            try: os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError: pass
        for key,_ in sel.select(.1):
            block=os.read(key.fileobj.fileno(),65536)
            if not block: sel.unregister(key.fileobj); key.fileobj.close(); continue
            buf=bufs[key.data]; room=limit-len(buf); buf.extend(block[:max(0,room)])
            if len(block)>room and killed_at is None:
                output_limit=True; killed_at=time.monotonic()
                try: os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError: pass
        if killed_at is not None and time.monotonic()-killed_at>3: break
    rc=child.wait(timeout=3)
    # A completed command must not leave detached output-silent descendants
    # executing in the persistent workspace after its receipt is returned.
    try: os.killpg(child.pid,signal.SIGKILL)
    except ProcessLookupError: pass
print(json.dumps({'exit_code':rc,'stdout_b64':base64.b64encode(bufs['stdout']).decode(),'stderr_b64':base64.b64encode(bufs['stderr']).decode(),'timed_out':timed_out,'output_limit_exceeded':output_limit,'elapsed_seconds':time.monotonic()-start}))
'''


def validate(request):
    if not isinstance(request, dict):
        raise ValueError("request must be an object")
    action = request.get("action", "exec")
    if not isinstance(action, str):
        raise ValueError("action must be a string")
    if action == "exec":
        if set(request) - {"action", "argv", "cwd", "stdin", "timeout_seconds"}:
            raise ValueError("exec accepts only action, argv, cwd, stdin, timeout_seconds")
        argv = request.get("argv")
        if not isinstance(argv, list) or not argv or len(argv) > 1024 or any(not isinstance(v, str) or "\0" in v for v in argv) or not argv[0]:
            raise ValueError("argv must be nonempty strings without NUL")
        stdin = request.get("stdin", "")
        if not isinstance(stdin, str):
            raise ValueError("stdin must be a string")
        cwd = request.get("cwd", "/work")
        if not isinstance(cwd, str) or "\0" in cwd or not cwd.startswith("/") or str(PurePosixPath(cwd)) != cwd or ".." in PurePosixPath(cwd).parts:
            raise ValueError("cwd must be a canonical absolute container path")
        if not any(cwd == root or cwd.startswith(root + "/") for root in ("/work", "/task", "/tmp")):
            raise ValueError("cwd must be within public task, workspace, or temporary directory")
        timeout = request.get("timeout_seconds", 120)
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or not 1 <= timeout <= 900:
            raise ValueError("timeout_seconds must be finite and between 1 and 900")
        return {"action": action, "argv": argv, "cwd": cwd, "stdin": stdin, "timeout_seconds": timeout}
    if action == "stage":
        if set(request) != {"action", "stage"} or request["stage"] not in ("pnr", "spice", "cad"):
            raise ValueError("stage request requires only action and pnr|spice|cad stage")
        return request
    if action in ("bulletin", "release", "evaluate"):
        if set(request) != {"action"}:
            raise ValueError("callback accepts no paths, process, image, or environment arguments")
        return request
    raise ValueError("unsupported broker action")


def public_text(value):
    # Candidate output may quote operator errors; host location is not a useful
    # task input. Authoritative diagnostics remain in the external command log.
    return value.replace(str(ROOT), "[operator]")


def execute(request, state):
    argv = [DOCKER, "exec", "--interactive", "--user", state["user"], "--workdir", "/work", state["container_id"],
            "/usr/bin/python3", "-I", "-c", SUPERVISOR]
    result = subprocess.run(argv, input=canonical(request), capture_output=True, timeout=request["timeout_seconds"] + 15)
    if result.returncode:
        raise ValueError("container supervisor failed: " + result.stderr.decode(errors="replace")[-1000:])
    payload = json.loads(result.stdout)
    stdout = base64.b64decode(payload.pop("stdout_b64"), validate=True)
    stderr = base64.b64decode(payload.pop("stderr_b64"), validate=True)
    if len(stdout) > MAX_OUTPUT or len(stderr) > MAX_OUTPUT:
        raise ValueError("container output limit violated")
    return payload, stdout, stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    raw = sys.stdin.buffer.read(MAX_REQUEST + 1)
    if len(raw) > MAX_REQUEST:
        raise ValueError("request exceeds 4 MiB")
    request = validate(json.loads(raw))
    conf = config()
    root = session_root(args.run_id)
    with (root / "broker" / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state, got, checks = inspect(args.run_id, conf)
        if got["State"]["Paused"]:
            raise ValueError("participant session is paused for operator intervention")
        command_id = str(time.time_ns())
        dest = root / "broker" / "commands" / command_id
        dest.mkdir()
        write_json(dest / "request.json", request)
        start = time.monotonic()
        paused = False
        try:
            if request["action"] == "exec":
                check_space()
                payload, stdout, stderr = execute(request, state)
            else:
                if request["action"] == "stage":
                    check_space()
                subprocess.run([DOCKER, "pause", state["container_id"]], check=True, capture_output=True)
                paused = True
                action = "run" if request["action"] == "stage" else request["action"]
                result = engine(conf, root, action, request.get("stage"), timeout=1800)
                stdout, stderr = result.stdout.encode(), result.stderr.encode()
                payload = {"exit_code": result.returncode, "elapsed_seconds": time.monotonic() - start, "timed_out": False, "output_limit_exceeded": False}
                if len(stdout) > MAX_OUTPUT or len(stderr) > MAX_OUTPUT:
                    raise ValueError("native callback emitted excessive output; inspect operator logs")
        except (ValueError, OSError, subprocess.SubprocessError) as exc:
            stdout, stderr = b"", str(exc).encode()
            payload = {"exit_code": 125, "elapsed_seconds": time.monotonic() - start, "timed_out": isinstance(exc, subprocess.TimeoutExpired), "output_limit_exceeded": False, "status": "INFRA_HOLD"}
        finally:
            if paused:
                unpause = subprocess.run([DOCKER, "unpause", state["container_id"]], capture_output=True, text=True)
                if unpause.returncode:
                    write_json(dest / "unpause_failure.json", {"exit_code": unpause.returncode, "stderr": unpause.stderr})
                    stderr += b"\nParticipant session could not resume; operator intervention required."
                    payload.update({"exit_code": 125, "status": "INFRA_HOLD"})
        (dest / "stdout.bin").write_bytes(stdout)
        (dest / "stderr.bin").write_bytes(stderr)
        receipt = {"schema": "task01-command/v1", "command_id": command_id, "run_id": args.run_id,
                   "container_id": state["container_id"], "public_digest": conf["public_digest"],
                   "request_sha256": hashlib.sha256(canonical(request)).hexdigest(),
                   "stdout_sha256": hashlib.sha256(stdout).hexdigest(), "stderr_sha256": hashlib.sha256(stderr).hexdigest(),
                   "action": request["action"], "hard_model_tool_confinement": False, **payload}
        write_json(dest / "receipt.json", receipt)
        with (root / "broker" / "command_log.jsonl").open("a") as stream:
            stream.write(canonical(receipt).decode() + "\n")
    print(json.dumps({"command_id": command_id, **payload, "stdout": public_text(stdout.decode(errors="replace")), "stderr": public_text(stderr.decode(errors="replace"))}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "INFRA_HOLD", "error": public_text(str(exc))}))
        raise SystemExit(125)
