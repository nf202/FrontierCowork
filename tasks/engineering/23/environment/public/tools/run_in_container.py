#!/usr/bin/env python3
"""Run the native helper in the frozen, locally cached amd64 tool image.

Uses the native CLI exactly. Container-control evidence is written to a fresh
sibling directory, never to the native --out directory. No image is pulled.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import tempfile
import time
import uuid

IMAGE = "sha256:4354a1ccecbb582218a74f6e381c24aabcaf2a2afb049b992fa3188fab7f1470"
CLEANUP_SECONDS = 15
ATTACH_BYTES = 2 * 1024 * 1024
CONTROL_BYTES = 64 * 1024
LABEL = "capture-native-wrapper"
CID_PATTERN = re.compile(r"[0-9a-f]{64}")


def native_module():
    path = Path(__file__).resolve().with_name("run_native.py")
    spec = importlib.util.spec_from_file_location("capture_native_sibling", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def canonical_absence(result: subprocess.CompletedProcess, target: str) -> bool:
    return (result.returncode != 0 and result.stdout.strip() in ("", "[]")
            and result.stderr.strip().casefold() in {
                f"error: no such object: {target}",
                f"error: no such container: {target}",
                f"error response from daemon: no such object: {target}",
                f"error response from daemon: no such container: {target}"})


def command(argv: list[str], *, deadline: float, max_seconds: float,
            limit: int = CONTROL_BYTES, log_path: Path | None = None) -> subprocess.CompletedProcess:
    """Bound both captured streams while draining them; kill only this client group."""
    stop = min(deadline, time.monotonic() + max_seconds)
    if stop <= time.monotonic():
        raise TimeoutError("container command deadline exhausted")
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               shell=False, start_new_session=True)
    output = {"stdout": bytearray(), "stderr": bytearray()}
    seen = 0
    selector = selectors.DefaultSelector()
    stream = log_path.open("wb") if log_path is not None else None
    try:
        for name in output:
            pipe = getattr(process, name)
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, name)
        while selector.get_map():
            remaining = stop - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("container command wall limit exceeded")
            for key, _ in selector.select(min(0.1, remaining)):
                data = os.read(key.fileobj.fileno(), 65536)
                if not data:
                    selector.unregister(key.fileobj)
                    continue
                room = max(0, limit - seen)
                kept = data[:room]
                output[key.data].extend(kept)
                if stream is not None:
                    stream.write(kept)
                seen += len(data)
                if seen > limit:
                    raise RuntimeError(f"container command output exceeded {limit} bytes")
        process.wait(timeout=max(0.001, stop - time.monotonic()))
        return subprocess.CompletedProcess(argv, process.returncode,
            output["stdout"].decode("utf-8", "replace"), output["stderr"].decode("utf-8", "replace"))
    finally:
        # Do this even after the CLI exits, so any local client descendants stop.
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            process.wait(timeout=1)
        finally:
            selector.close()
            process.stdout.close()
            process.stderr.close()
            if stream is not None:
                stream.close()


def native_argv(args) -> list[str]:
    argv = ["-I", "/runner/run_native.py", "--rtl", "/inputs/candidate.sv",
            "--stimulus", "/inputs/stimulus.jsonl", "--out", "/out",
            "--width", str(args.width), "--max-bytes", str(args.max_bytes),
            "--api", str(args.api), "--ready-pattern", args.ready_pattern,
            "--max-cycles", str(args.max_cycles)]
    for flag in ("flow", "synth", "equivalence"):
        if getattr(args, flag):
            argv.append("--" + flag)
    return argv


def create_argv(args, name: str, token: str) -> list[str]:
    tools = Path(__file__).resolve().parent
    for path in (tools, args.rtl, args.stimulus, args.out):
        if "," in str(path):
            raise ValueError("Docker bind-mount paths must not contain commas")
    return ["docker", "create", "--name", name, "--label", f"{LABEL}={token}",
            "--pull", "never", "--platform", "linux/amd64", "--network", "none",
            "--read-only", "--cpus", "1", "--memory", "1g", "--memory-swap", "1g",
            "--pids-limit", "128", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--user", f"{os.getuid()}:{os.getgid()}", "--tmpfs", "/tmp:rw,nosuid,nodev,size=128m",
            "--mount", f"type=bind,source={tools},target=/runner,readonly",
            "--mount", f"type=bind,source={args.rtl},target=/inputs/candidate.sv,readonly",
            "--mount", f"type=bind,source={args.stimulus},target=/inputs/stimulus.jsonl,readonly",
            "--mount", f"type=bind,source={args.out},target=/out",
            "--entrypoint", "python3", IMAGE, *native_argv(args)]


def validate_args(args, native) -> None:
    # Reuse the exact sibling parser and stimulus validator, never arbitrary args.
    native.validate_arguments(args)
    args.rtl = args.rtl.resolve(strict=True)
    args.stimulus = args.stimulus.resolve(strict=True)
    args.out = args.out.resolve()
    if not args.rtl.is_file() or args.rtl.stat().st_size > 1024 * 1024:
        raise ValueError("RTL must be a regular file no larger than 1 MiB")
    if not args.stimulus.is_file():
        raise ValueError("stimulus must be a regular file")
    if len(native.load_stimulus(args.stimulus, args.width)) > args.max_cycles:
        raise ValueError("stimulus row count exceeds max-cycles")
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        raise ValueError("output directory must be fresh and empty; existing evidence was preserved")


def run(args, native, runner=command) -> int:
    started = time.monotonic()
    budget = 300 if args.equivalence else 150
    deadline = started + budget
    run_deadline = deadline - CLEANUP_SECONDS
    validate_args(args, native)
    args.out.mkdir(parents=True, exist_ok=True)
    control = Path(tempfile.mkdtemp(prefix=args.out.name + ".control-", dir=args.out.parent))
    token = uuid.uuid4().hex
    name = "capture-native-" + token
    report = {"schema": 1, "image": IMAGE, "name": name, "native_out": str(args.out),
              "control_directory": str(control), "whole_wall_seconds": budget,
              "cleanup_reserve_seconds": CLEANUP_SECONDS, "attach_limit_bytes": ATTACH_BYTES,
              "control_command_limit_bytes": CONTROL_BYTES, "status": "failed", "commands": []}
    cid = None
    create_attempted = False
    interrupted_signal = None
    previous = {}

    def interrupted(signum, _frame):
        nonlocal interrupted_signal
        interrupted_signal = signum
        raise RuntimeError(f"container wrapper interrupted by signal {signum}")

    def invoke(argv, seconds=5, *, cleanup=False, attached=False):
        entry = {"argv": argv}
        report["commands"].append(entry)
        before = time.monotonic()
        try:
            result = runner(argv, deadline=deadline - 1 if cleanup else run_deadline,
                            max_seconds=seconds, limit=ATTACH_BYTES if attached else CONTROL_BYTES,
                            log_path=control / "container.log" if attached else None)
            entry.update(returncode=result.returncode)
            if not attached:
                entry.update(stdout=result.stdout, stderr=result.stderr)
            return result
        except Exception as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            entry["wall_seconds"] = time.monotonic() - before

    def inspect(target, *, cleanup=False):
        return invoke(["docker", "inspect", "--type", "container", "--format", "{{json .}}", target],
                      3, cleanup=cleanup)

    try:
        for signum in (signal.SIGINT, signal.SIGTERM):
            previous[signum] = signal.signal(signum, interrupted)
        argv = create_argv(args, name, token)
        report["create_argv"] = argv
        create_attempted = True
        created = invoke(argv, 10)
        if created.returncode != 0 or CID_PATTERN.fullmatch(created.stdout.strip()) is None:
            raise RuntimeError("docker create did not return a successful exact container ID")
        cid = created.stdout.strip()
        report["cid"] = cid
        attached = invoke(["docker", "start", "--attach", cid], budget, attached=True)
        report["attach_returncode"] = attached.returncode
        state_result = inspect(cid)
        if state_result.returncode != 0:
            raise RuntimeError("container state inspection failed")
        detail = json.loads(state_result.stdout)
        if detail.get("Id") != cid or detail.get("Image") != IMAGE:
            raise RuntimeError("container identity did not match the created container")
        report["container_state"] = detail["State"]
        if (attached.returncode != 0 or detail["State"].get("Running") is not False
                or detail["State"].get("ExitCode") != 0 or detail["State"].get("OOMKilled")
                or detail["State"].get("Error")):
            raise RuntimeError("container/native process did not complete successfully")
        report["native_completed"] = True
    except BaseException as exc:
        report["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        # A second interruption must not skip exact-ID cleanup.
        for signum in previous:
            signal.signal(signum, signal.SIG_IGN)
        if cid is None and create_attempted:
            try:
                found = inspect(name, cleanup=True)
                if canonical_absence(found, name):
                    report["cid_absent"] = True
                    report["cleanup"] = "create left no named container"
                elif found.returncode == 0:
                    detail = json.loads(found.stdout)
                    candidate = detail.get("Id", "")
                    if (CID_PATTERN.fullmatch(candidate) and detail.get("Image") == IMAGE
                            and detail.get("Config", {}).get("Labels", {}).get(LABEL) == token):
                        cid = candidate
                        report["cid"] = cid
                        report["cid_recovered_after_create_error"] = True
                    else:
                        raise RuntimeError("could not validate ownership of incomplete create")
                else:
                    raise RuntimeError("incomplete create state is unknown")
            except Exception as exc:
                report["cleanup_error"] = f"{type(exc).__name__}: {exc}"
        if cid is not None:
            try:
                removed = invoke(["docker", "rm", "--force", cid], 5, cleanup=True)
                report["cleanup_returncode"] = removed.returncode
            except Exception as exc:
                report["cleanup_error"] = f"{type(exc).__name__}: {exc}"
            try:
                absent = inspect(cid, cleanup=True)
                report["cid_absent"] = canonical_absence(absent, cid)
                if not report["cid_absent"]:
                    report["cleanup_error"] = "exact container absence was not confirmed"
            except Exception as exc:
                report["cid_absent"] = False
                report["cleanup_error"] = f"{type(exc).__name__}: {exc}"
        report["interrupted_signal"] = interrupted_signal
        report["elapsed_seconds"] = time.monotonic() - started
        if report["elapsed_seconds"] >= budget:
            report["error"] = "whole invocation deadline exceeded, including cleanup"
        if (report.get("native_completed") and report.get("cleanup_returncode") == 0
                and report.get("cid_absent") and not report.get("error") and not report.get("cleanup_error")):
            report["status"] = "completed"
        receipt = control / "wrapper_receipt.json"
        receipt.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        # Include receipt publication in the inclusive timing decision.
        report["elapsed_seconds"] = time.monotonic() - started
        if report["elapsed_seconds"] >= budget:
            report.update(status="failed", error="whole invocation deadline exceeded, including receipt")
        receipt.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    print(f"wrapper receipt: {receipt}")
    return 0 if report["status"] == "completed" else 125


def main(argv=None) -> int:
    native = native_module()
    parser = native.parser()
    parser.description = __doc__
    args = parser.parse_args(argv)
    return run(args, native)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"run_in_container: {exc}", file=sys.stderr)
        raise SystemExit(125)
