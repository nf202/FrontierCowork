#!/usr/bin/env python3
"""V2 native revision worker; classify gouge even after a domain failure.

Derived from the preserved v1 worker. No authority, witness or workspace mount.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import selectors
import shlex
import shutil
import subprocess
import sys
import time
import uuid

IMAGE = "sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8"
GUARD_PATH = Path(__file__).resolve().parents[3] / "runtime/native_mount_guard.py"
GUARD_SPEC = importlib.util.spec_from_file_location("task09_mounted_bytes_guard", GUARD_PATH)
mount_guard = importlib.util.module_from_spec(GUARD_SPEC)
GUARD_SPEC.loader.exec_module(mount_guard)


def bounded_native(argv, container, output, timeout=300, limit=2 * 1024 * 1024):
    started, written, failure, code = time.monotonic(), 0, None, 125
    transport = output.parent / (output.name + "-transport")
    transport.mkdir(exist_ok=True)
    paths = [transport / "native_stdout.txt", transport / "native_stderr.txt"]
    cleanup = {"container": container, "remove_attempts": [], "client_killed": False,
               "client_reaped": False, "container_absent": False, "errors": []}

    def remove_exact():
        try:
            result = subprocess.run(["docker", "rm", "--force", container], capture_output=True, text=True, timeout=15)
            cleanup["remove_attempts"].append({"exit_code": result.returncode, "stderr": result.stderr[-2000:]})
        except Exception as exc:
            cleanup["remove_attempts"].append({"error": type(exc).__name__ + ": " + str(exc)})

    def inspect_absent():
        try:
            result = subprocess.run(["docker", "inspect", container], capture_output=True, text=True, timeout=5)
            absent = result.returncode != 0 and any(marker in result.stderr.lower()
                                                   for marker in ("no such object", "no such container"))
            cleanup["container_absent"] = absent
            if not absent:
                cleanup["errors"].append("exact-container absence unproven: " + result.stderr[-2000:])
            return absent
        except Exception as exc:
            cleanup["errors"].append("inspection: " + type(exc).__name__ + ": " + str(exc))
            return False

    with paths[0].open("wb") as stdout, paths[1].open("wb") as stderr:
        process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        streams = selectors.DefaultSelector()
        try:
            for pipe, target in ((process.stdout, stdout), (process.stderr, stderr)):
                os.set_blocking(pipe.fileno(), False)
                streams.register(pipe, selectors.EVENT_READ, target)
            while streams.get_map() or process.poll() is None:
                if time.monotonic() - started > timeout:
                    failure = "timeout"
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
                    remaining = limit - written
                    key.data.write(chunk[:remaining])
                    written += min(len(chunk), remaining)
                    if len(chunk) > remaining:
                        failure = "output_limit"
                        break
                if failure:
                    break
        except Exception as exc:
            failure = "controller_error"
            cleanup["errors"].append(type(exc).__name__ + ": " + str(exc))
        finally:
            streams.close()
            try:
                if failure:
                    remove_exact()
            finally:
                # Removal failure must never skip client kill/reap.
                if process.poll() is None and failure:
                    try:
                        process.kill()
                        cleanup["client_killed"] = True
                    except ProcessLookupError:
                        pass
                    except Exception as exc:
                        cleanup["errors"].append("client kill: " + str(exc))
                try:
                    code = process.wait(timeout=15)
                    cleanup["client_reaped"] = True
                except subprocess.TimeoutExpired:
                    failure = failure or "client_wait_timeout"
                    try:
                        process.kill()
                        cleanup["client_killed"] = True
                    except ProcessLookupError:
                        pass
                    except Exception as exc:
                        cleanup["errors"].append("client kill after wait: " + str(exc))
                    try:
                        code = process.wait(timeout=5)
                        cleanup["client_reaped"] = True
                    except Exception as exc:
                        cleanup["errors"].append("client reap: " + str(exc))
                except Exception as exc:
                    failure = failure or "client_wait_error"
                    cleanup["errors"].append("client wait: " + str(exc))
                for pipe in (process.stdout, process.stderr):
                    try:
                        pipe.close()
                    except Exception:
                        pass
    if failure or code:
        remove_exact()
    if not inspect_absent() and not (failure or code):
        remove_exact()
        inspect_absent()
    if not cleanup["client_reaped"] or not cleanup["container_absent"]:
        failure = "cleanup_unresolved"
    def excerpt(path, size):
        with path.open("rb") as stream:
            return stream.read(size).decode("utf-8", errors="replace")
    result = subprocess.CompletedProcess(argv, 124 if failure == "timeout" else 125 if failure else code,
                                         excerpt(paths[0], 200000), excerpt(paths[1], 50000))
    return result, {"timeout_sec": timeout, "output_limit_bytes": limit, "recorded_bytes": written,
                    "failure": failure, "cleanup": cleanup, "elapsed_seconds": time.monotonic() - started}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("public", "revision", "out", "goal-script"):
        parser.add_argument("--" + option, type=Path, required=True)
    parser.add_argument("--stage", choices=("r0", "r1"), required=True)
    parser.add_argument("--bulletin", default="")
    args = parser.parse_args()
    if any(path.is_symlink() for path in (args.public, args.revision, args.goal_script)):
        raise ValueError("symlink inputs rejected")
    public, revision, output, goal = (path.resolve() for path in (args.public, args.revision, args.out, args.goal_script))
    if not all(path.is_dir() for path in (public, revision)) or not goal.is_file() or goal.name != "geometry_goal.py":
        raise ValueError("ordinary public/revision directories and exact goal script required")
    output.mkdir(parents=True, exist_ok=True)
    output.chmod(0o777)
    event = output.parent / (output.name + "-event")
    event.mkdir(exist_ok=True)
    if args.stage == "r1":
        bulletin = Path(args.bulletin).resolve()
        if not bulletin.is_file() or bulletin.is_symlink():
            raise ValueError("released bulletin is required for r1")
        shutil.copy2(bulletin, event / "bulletin.json")
    (event / "goal_config.json").write_text(json.dumps({
        "public": "/public", "out": "/out", "stage": args.stage,
        "bulletin": "/event/bulletin.json" if args.stage == "r1" else None,
    }) + "\n")
    proof_files = {"/worker/geometry_goal.py": (goal, True)}
    proof_files.update({"/event/" + path.name: (path, False) for path in event.iterdir() if path.is_file()})
    bootstrap, mount_manifest_sha = mount_guard.prepare(event,
        {"/public": (public, True), "/revision": (revision, False)}, proof_files)
    name = "native09-" + uuid.uuid4().hex
    argv = [
        "docker", "run", "--rm", "--pull=never", "--name", name,
        "--label=task09-native-worker=" + name,
        "--platform=linux/arm64", "--network=none", "--read-only", "--user=65534:65534",
        "--cap-drop=ALL", "--security-opt=no-new-privileges", "--cpus=1", "--memory=1g", "--pids-limit=256",
        "--tmpfs", "/tmp:rw,nosuid,nodev,size=268435456,mode=1777",
        "--env=HOME=/tmp/native-worker", "--env=QT_QPA_PLATFORM=offscreen",
        "--env=PYTHONDONTWRITEBYTECODE=1", "--env=OMP_NUM_THREADS=1", "--env=OPENBLAS_NUM_THREADS=1",
        "--env=T09_PUBLIC=/public",
        "--env=T09_GOAL_CONFIG=/event/goal_config.json",
        "--mount", "type=bind,src=" + str(public) + ",dst=/public,readonly",
        "--mount", "type=bind,src=" + str(revision) + ",dst=/revision,readonly",
        "--mount", "type=bind,src=" + str(goal) + ",dst=/worker/geometry_goal.py,readonly",
        "--mount", "type=bind,src=" + str(event) + ",dst=/event,readonly",
        "--mount", "type=bind,src=" + str(output) + ",dst=/out",
        "--entrypoint=/bin/bash", IMAGE, "--noprofile", "--norc", "-c",
    ]
    # stage is argparse-constrained, all paths here are fixed container paths.
    replay = "/usr/bin/python3 /public/starter/tools/run_native.py --revision /revision --stage " + args.stage + " --out /out"
    if args.stage == "r1":
        replay += " --bulletin /event/bulletin.json"
    argv.append("mkdir -p /tmp/native-worker\n/usr/bin/python3 -c " + shlex.quote(bootstrap) + "\npreflight_status=$?\nif [ \"$preflight_status\" -ne 0 ]; then exit \"$preflight_status\"; fi\n" + replay + "\nreplay_status=$?\nif [ -f /out/cad_shape.brep ] && [ -f /out/rough_stock.brep ] && [ -f /out/finish_stock.brep ]; then\n  /usr/bin/freecadcmd /worker/geometry_goal.py\n  goal_status=$?\n  if [ \"$goal_status\" -ne 0 ]; then exit \"$goal_status\"; fi\nfi\nexit \"$replay_status\"")
    timeout = 300
    # Optional operator-only cumulative native lease. This host environment is
    # never inherited from the participant container and can only shorten work.
    deadline = os.environ.get("T09_NATIVE_DEADLINE_EPOCH")
    if deadline is not None:
        deadline = float(deadline)
        if not math.isfinite(deadline):
            raise ValueError("invalid operator native deadline")
        timeout = min(timeout, deadline - time.time() - 105)
        if timeout < 1:
            raise TimeoutError("operator lease lacks native cleanup margin")
    result, limits = bounded_native(argv, name, output, timeout=timeout)
    record = {
        "schema": "task09-minimal-native-worker/v2", "argv": argv,
        "exit_code": result.returncode, "stdout": result.stdout[-200000:], "stderr": result.stderr[-50000:],
        "worker_code": [{"path": str(goal), "sha256": hashlib.sha256(goal.read_bytes()).hexdigest()}],
        "authority_mounted": False, "witness_mounted": False, "model_scored": False,
        "mount_manifest_sha256": mount_manifest_sha,
        "mount_verification_scope": "pre-native byte snapshot; native applications reopen read-only inputs",
        "mounted_bytes_verified": "MOUNTED_BYTES_VERIFIED " + mount_manifest_sha in result.stdout,
        "limits": limits,
    }
    (output / "worker_run.json").write_text(json.dumps(record, indent=2) + "\n")
    if limits["failure"] or not record["mounted_bytes_verified"] or not (output / "result.json").is_file():
        raise RuntimeError("native worker omitted replay result")
    parsed = json.loads((output / "result.json").read_text())
    print(json.dumps({"passed": parsed.get("passed") is True, "issues": parsed.get("issues", [])[:20]}))
    # Domain failures are valid grading outcomes, not infrastructure failures.
    return 0 if result.returncode in (0, 1, 125) else result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
