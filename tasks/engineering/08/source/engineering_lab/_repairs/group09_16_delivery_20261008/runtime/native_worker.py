#!/usr/bin/env python3
"""Run one native revision with no authority, witness or host workspace mount."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import time
import uuid

IMAGE = "sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8"


def bounded_native(argv, container, output, timeout=300, limit=2 * 1024 * 1024):
    started, written, failure = time.monotonic(), 0, None
    paths = [output / "native_stdout.txt", output / "native_stderr.txt"]
    with paths[0].open("wb") as stdout, paths[1].open("wb") as stderr:
        process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        streams = selectors.DefaultSelector()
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
        streams.close()
        if failure:
            subprocess.run(["docker", "rm", "--force", container], capture_output=True, timeout=15)
            if process.poll() is None:
                process.kill()
        code = process.wait(timeout=15)
    if code or failure:
        subprocess.run(["docker", "rm", "--force", container], capture_output=True, timeout=15)
    def excerpt(path, size):
        with path.open("rb") as stream:
            return stream.read(size).decode("utf-8", errors="replace")
    result = subprocess.CompletedProcess(argv, 124 if failure == "timeout" else 125 if failure else code,
                                         excerpt(paths[0], 200000), excerpt(paths[1], 50000))
    return result, {"timeout_sec": timeout, "output_limit_bytes": limit, "recorded_bytes": written,
                    "failure": failure, "elapsed_seconds": time.monotonic() - started}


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
    (output / "goal_config.json").write_text(json.dumps({
        "public": "/public", "out": "/out", "stage": args.stage,
        "bulletin": "/event/bulletin.json" if args.stage == "r1" else None,
    }) + "\n")
    name = "native09-" + uuid.uuid4().hex
    argv = [
        "docker", "run", "--rm", "--pull=never", "--name", name,
        "--platform=linux/arm64", "--network=none", "--read-only", "--user=65534:65534",
        "--cap-drop=ALL", "--security-opt=no-new-privileges", "--cpus=1", "--memory=1g", "--pids-limit=256",
        "--tmpfs", "/tmp:rw,nosuid,nodev,size=268435456,mode=1777",
        "--env=HOME=/tmp/native-worker", "--env=QT_QPA_PLATFORM=offscreen",
        "--env=PYTHONDONTWRITEBYTECODE=1", "--env=OMP_NUM_THREADS=1", "--env=OPENBLAS_NUM_THREADS=1",
        "--env=T09_PUBLIC=/public",
        "--env=T09_GOAL_CONFIG=/out/goal_config.json",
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
    argv.append("mkdir -p /tmp/native-worker\n" + replay + "\nreplay_status=$?\nif [ \"$replay_status\" -ne 0 ]; then exit \"$replay_status\"; fi\n/usr/bin/freecadcmd /worker/geometry_goal.py")
    result, limits = bounded_native(argv, name, output)
    record = {
        "schema": "task09-minimal-native-worker/v1", "argv": argv,
        "exit_code": result.returncode, "stdout": result.stdout[-200000:], "stderr": result.stderr[-50000:],
        "worker_code": [{"path": str(goal), "sha256": hashlib.sha256(goal.read_bytes()).hexdigest()}],
        "authority_mounted": False, "witness_mounted": False, "model_scored": False,
        "limits": limits,
    }
    (output / "worker_run.json").write_text(json.dumps(record, indent=2) + "\n")
    if limits["failure"] or not (output / "result.json").is_file():
        raise RuntimeError("native worker omitted replay result")
    parsed = json.loads((output / "result.json").read_text())
    print(json.dumps({"passed": parsed.get("passed") is True, "issues": parsed.get("issues", [])[:20]}))
    # Domain failures are valid grading outcomes, not infrastructure failures.
    return 0 if result.returncode in (0, 1, 125) else result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
