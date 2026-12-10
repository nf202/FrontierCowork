#!/usr/bin/env python3
"""Run the 16R2 native checker with explicit code/reference mounts and no secrets."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import subprocess
import time
import uuid

PACKAGE = Path(__file__).resolve().parents[1]
OPERATOR = PACKAGE / "operator"
IMAGE = "sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8"
GUARD_PATH = Path(__file__).resolve().parents[3] / "runtime/native_mount_guard.py"
GUARD_SPEC = importlib.util.spec_from_file_location("task16_mounted_bytes_guard", GUARD_PATH)
mount_guard = importlib.util.module_from_spec(GUARD_SPEC)
GUARD_SPEC.loader.exec_module(mount_guard)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bounded_native(argv, container, output, timeout=540, limit=2 * 1024 * 1024):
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
    for name in ("public", "submission", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--phase", choices=("checkpoint", "final"), required=True)
    parser.add_argument("--event", default="")
    args = parser.parse_args()
    if args.public.is_symlink() or args.submission.is_symlink():
        raise ValueError("symlink input roots rejected")
    public, submission, output = (p.resolve() for p in (args.public, args.submission, args.out))
    if not public.is_dir() or not submission.is_dir():
        raise ValueError("ordinary native input directories required")
    contract_path = OPERATOR / "native_worker_contract.json"
    contract = json.loads(contract_path.read_text())
    if contract.get("schema") != "task16r2-native-worker-contract/v1":
        raise ValueError("unsupported native worker contract")
    names = contract.get("code_files")
    entrypoint = contract.get("entrypoint")
    if not isinstance(names, list) or not names or len(set(names)) != len(names) or entrypoint not in names:
        raise ValueError("explicit unique checker code files required")
    code = []
    for name in names:
        if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_/-]+\.py", name) or ".." in Path(name).parts:
            raise ValueError("unsupported native code path")
        if any(word in Path(name).name.lower() for word in ("author", "witness", "solution", "seal", "evaluate")):
            raise ValueError("author, witness or authority code cannot be mounted")
        source = OPERATOR / name
        if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(OPERATOR.resolve()):
            raise ValueError("unsafe checker code dependency")
        code.append((name, source.resolve()))
    reference = OPERATOR / "reference/inspection_truth.npz"
    if not reference.is_file() or reference.is_symlink():
        raise ValueError("fixed independent inspection reference is absent")
    output.mkdir(parents=True, exist_ok=True)
    output.chmod(0o777)
    event = output.parent / (output.name + "-event")
    event.mkdir(exist_ok=True)
    if args.event:
        source = Path(args.event)
        if source.is_symlink() or not source.is_file():
            raise ValueError("invalid released event")
        shutil.copy2(source, event / "supplier_event.json")
    proof_files = {"/checker/" + relative: (source, True) for relative, source in code}
    proof_files["/reference/inspection_truth.npz"] = (reference, False)
    proof_files.update({"/event/" + path.name: (path, False) for path in event.iterdir() if path.is_file()})
    bootstrap, mount_manifest_sha = mount_guard.prepare(event,
        {"/public": (public, True), "/submission": (submission, False)}, proof_files)
    entry = "/checker/" + entrypoint
    bootstrap += "\nentry=" + repr(entry) + "\nsys.argv=[entry,*sys.argv[1:]]\nsys.path.insert(0,str(pathlib.Path(entry).parent))\n__file__=entry\nexec(compile(verified_code[entry],entry,'exec'),globals())\n"
    name = "native16r2-" + uuid.uuid4().hex
    argv = [
        "docker", "run", "--rm", "--pull=never", "--name", name,
        "--label=task16r2-native-worker=" + name,
        "--platform=linux/arm64", "--network=none", "--read-only", "--user=65534:65534",
        "--cap-drop=ALL", "--security-opt=no-new-privileges", "--cpus=1", "--memory=1g", "--pids-limit=256",
        "--tmpfs", "/tmp:rw,nosuid,nodev,size=268435456,mode=1777",
        "--env=HOME=/tmp/native-worker", "--env=QT_QPA_PLATFORM=offscreen",
        "--env=PYTHONDONTWRITEBYTECODE=1", "--env=OMP_NUM_THREADS=1", "--env=OPENBLAS_NUM_THREADS=1",
        "--mount", "type=bind,src=" + str(public) + ",dst=/public,readonly",
        "--mount", "type=bind,src=" + str(submission) + ",dst=/submission,readonly",
        "--mount", "type=bind,src=" + str(reference.resolve()) + ",dst=/reference/inspection_truth.npz,readonly",
        "--mount", "type=bind,src=" + str(event) + ",dst=/event,readonly",
        "--mount", "type=bind,src=" + str(output) + ",dst=/out",
    ]
    for relative, source in code:
        argv.extend(["--mount", "type=bind,src=" + str(source) + ",dst=/checker/" + relative + ",readonly"])
    argv.extend([
        "--entrypoint=/usr/bin/python3", IMAGE, "-c", bootstrap,
        "--public", "/public", "--submission", "/submission", "--out", "/out",
        "--phase", args.phase,
        "--inspection-reference", "/reference/inspection_truth.npz",
    ])
    if args.event:
        argv.extend(["--event", "/event/supplier_event.json"])
    result, limits = bounded_native(argv, name, output)
    record = {
        "schema": "task16r2-minimal-native-worker/v1", "argv": argv, "exit_code": result.returncode,
        "stdout": result.stdout[-200000:], "stderr": result.stderr[-50000:],
        "checker_code": [{"path": str(source), "sha256": sha(source)} for _, source in code],
        "checker_contract": {"path": str(contract_path), "sha256": sha(contract_path)},
        "inspection_reference": {"path": str(reference), "sha256": sha(reference)},
        "authority_mounted": False, "witness_mounted": False, "model_scored": False,
        "mount_manifest_sha256": mount_manifest_sha,
        "mount_verification_scope": "pre-native byte snapshot and exact checked entry; imported code and native inputs may be reopened",
        "mounted_bytes_verified": "MOUNTED_BYTES_VERIFIED " + mount_manifest_sha in result.stdout,
        "limits": limits,
    }
    (output / "worker_run.json").write_text(json.dumps(record, indent=2) + "\n")
    result_path = output / "native_result.json"
    if limits["failure"] or not record["mounted_bytes_verified"] or not result_path.is_file():
        raise RuntimeError("native checker omitted its result")
    parsed = json.loads(result_path.read_text())
    print(json.dumps({"passed": parsed.get("passed") is True, "goal": parsed.get("goal") is True, "issues": parsed.get("issues", [])[:20]}))
    return 0 if result.returncode in (0, 1, 125) else result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
