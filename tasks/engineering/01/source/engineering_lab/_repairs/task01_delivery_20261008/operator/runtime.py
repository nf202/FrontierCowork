#!/usr/bin/env python3
"""Operator-only lifecycle and exact-boundary checks for the SF5-01 broker.

No model tool ACL is exposed by the collaboration API. Only commands that pass
through this broker have the container boundary verified by this module.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCKER = "/usr/local/bin/docker"
NATIVE_IMAGE = "sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088"
# Root's task01-specific resource exception relayed by runtime coordinator:
# 4 GB before new jobs after verified <250 MB remaining qualification footprint.
MIN_FREE_BYTES = 4_000_000_000


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")


def check_space():
    free = shutil.disk_usage(ROOT).free
    if free < MIN_FREE_BYTES:
        raise ValueError(f"native runtime held: {free} free bytes below {MIN_FREE_BYTES}")
    return free


def config():
    value = json.loads((ROOT / "runtime_config.json").read_text())
    required = {"schema", "task", "public_root", "frozen_inventory", "public_digest", "engine", "engine_code", "native_image"}
    if not isinstance(value, dict) or not required <= value.keys():
        raise ValueError("operator runtime configuration incomplete")
    if value["schema"] != "task01-scoped-runtime/v1" or value["native_image"] != NATIVE_IMAGE:
        raise ValueError("operator runtime identity mismatch")
    task = json.loads((ROOT / "task_identity.json").read_text())
    if any(value["task"].get(k) != task[k] for k in ("canonical_id", "display_id", "source_identity_version", "version")):
        raise ValueError("operator task identity mismatch")
    for key in ("public_root", "frozen_inventory", "engine"):
        path = Path(value[key])
        if not path.is_absolute() or path.resolve() != path:
            raise ValueError("operator runtime path is not canonical")
        path.relative_to(ROOT)
    files = value["engine_code"]
    if not isinstance(files, list) or not files or value["engine"] not in [item.get("path") for item in files]:
        raise ValueError("engine code inventory is incomplete")
    for item in files:
        path = Path(item["path"])
        if path.is_symlink() or path.resolve() != path or sha(path) != item["sha256"]:
            raise ValueError("trusted engine changed after freeze")
        path.relative_to(ROOT / "builder" / "operator")
    return value


def public_inventory(conf):
    public = Path(conf["public_root"])
    paths = sorted(public.rglob("*"))
    if any(p.is_symlink() or (not p.is_file() and not p.is_dir()) for p in paths):
        raise ValueError("public export contains nonregular objects")
    inventory = {"files": [{"path": str(p.relative_to(public)), "sha256": sha(p)} for p in paths if p.is_file()]}
    expected = json.loads(Path(conf["frozen_inventory"]).read_text())
    if inventory != expected or hashlib.sha256(canonical(inventory)).hexdigest() != conf["public_digest"]:
        raise ValueError("public export changed after freeze")
    return inventory


def session_root(run_id):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,47}", run_id):
        raise ValueError("invalid operator-selected run ID")
    result = ROOT / "runs" / run_id
    if result.resolve() != result:
        raise ValueError("operator session path is not canonical")
    return result


def inspect(run_id, conf=None, allow_stopped=False):
    conf = conf or config()
    public_inventory(conf)
    root = session_root(run_id)
    state = json.loads((root / "broker" / "state.json").read_text())
    if state.get("transport") == "fixed-no-host-args-json-stdin/v2":
        endpoint = root / "broker" / "endpoint.py"
        if endpoint.is_symlink() or sha(endpoint) != state["endpoint_sha256"] or state["broker_argv"] != [sys.executable, "-I", str(endpoint)]:
            raise ValueError("fixed endpoint binding changed")
    got = json.loads(subprocess.check_output([DOCKER, "container", "inspect", state["container_id"]], text=True))[0]
    host = got["HostConfig"]
    mounts = sorted((m["Type"], m["Source"], m["Destination"], m["RW"]) for m in got["Mounts"])
    checks = {
        "running": allow_stopped or got["State"]["Running"],
        "identity": got["Id"] == state["container_id"] and got["Name"] == "/sf5-01-" + run_id,
        "image": got["Image"] == NATIVE_IMAGE,
        "user": got["Config"]["User"] == state["user"] and state["user"].split(":")[0] != "0",
        "mounts": mounts == sorted([("bind", conf["public_root"], "/task", False), ("bind", str(root / "workspace"), "/work", True)]),
        "public_digest": got["Config"].get("Labels", {}).get("task01.public_digest") == conf["public_digest"],
        "readonly_root": host["ReadonlyRootfs"] is True,
        "no_network": host["NetworkMode"] == "none",
        "cpu": host["NanoCpus"] == 1_000_000_000,
        "memory": host["Memory"] == 1_073_741_824 and host["MemorySwap"] == 1_073_741_824,
        "caps": host["CapDrop"] == ["ALL"] and not host.get("CapAdd"),
        "unprivileged": not host["Privileged"] and "no-new-privileges" in host["SecurityOpt"],
        "namespaces": host.get("PidMode", "") != "host" and host.get("IpcMode", "") != "host",
        "devices_ports": not host.get("Devices") and not host.get("DeviceRequests") and not host.get("PortBindings"),
        "pids": host["PidsLimit"] == 256,
    }
    if not all(checks.values()):
        raise ValueError("participant boundary changed: " + repr(checks))
    return state, got, checks


def engine(conf, root, action, stage=None, timeout=1800):
    argv = [sys.executable, "-I", "-B", conf["engine"], action, "--session-root", str(root)]
    if action == "init":
        argv += ["--public-root", conf["public_root"]]
    if stage is not None:
        argv += ["--stage", stage]
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=str(Path(conf["engine"]).parent))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("start", "status", "stop"))
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    conf = config()
    inventory = public_inventory(conf)
    root = session_root(args.run_id)
    if args.action == "status":
        state, got, checks = inspect(args.run_id, conf, allow_stopped=True)
        print(json.dumps({"state": state, "boundary": checks, "running": got["State"]["Running"], "paused": got["State"]["Paused"]}, indent=2))
        return 0
    if args.action == "stop":
        state, got, checks = inspect(args.run_id, conf, allow_stopped=True)
        if got["State"]["Paused"]:
            subprocess.run([DOCKER, "unpause", state["container_id"]], check=True, capture_output=True)
        if got["State"]["Running"]:
            subprocess.run([DOCKER, "stop", "--time", "10", state["container_id"]], check=True, capture_output=True)
        write_json(root / "broker" / "stopped.json", {"container_id": state["container_id"], "all_files_preserved": True})
        print(json.dumps({"stopped": True, "all_files_preserved": True}))
        return 0
    check_space()
    if root.exists():
        raise ValueError("append-only session exists; use a fresh operator run ID")
    image = json.loads(subprocess.check_output([DOCKER, "image", "inspect", NATIVE_IMAGE], text=True))[0]
    if image["Id"] != NATIVE_IMAGE or image["Architecture"] != "arm64" or image["Os"] != "linux" or image["Config"].get("Volumes"):
        raise ValueError("exact installed image is unavailable or has undeclared volumes; no pull allowed")
    result = engine(conf, root, "init", timeout=60)
    if result.returncode:
        raise ValueError("engine initialization failed: " + result.stderr[-1000:])
    # Only this newly created, empty contestant output directory is writable
    # by the image's nobody account. Public inputs and private state retain
    # their original permissions; the container sees no operator directory.
    output = root / "workspace" / "output"
    if output.is_symlink() or output.resolve() != output or not output.is_dir():
        raise ValueError("fresh output directory is not canonical")
    output.chmod(0o777)
    (root / "broker").mkdir(mode=0o700)
    (root / "broker" / "commands").mkdir(mode=0o700)
    (root / "broker" / "facade_commands").mkdir(mode=0o700)
    # A session-specific no-argument facade fixes run identity outside the
    # contestant mount. Only JSON on stdin crosses the candidate boundary.
    endpoint = root / "broker" / "endpoint.py"
    endpoint.write_text(
        "#!/usr/bin/env python3\nimport sys\n"
        "sys.path.insert(0, " + repr(str(ROOT / "operator")) + ")\n"
        "from candidate_facade import main\n"
        "raise SystemExit(main(" + repr(args.run_id) + "))\n"
    )
    if os.getuid() == 0:
        raise ValueError("operator must be a nonroot host user")
    # FreeCAD 0.20 startup requires an existing passwd entry. The pinned
    # image includes nobody; a host numeric UID may not have such an entry.
    uid, gid = 65534, 65534
    user = f"{uid}:{gid}"
    argv = [DOCKER, "run", "--detach", "--pull=never", "--platform=linux/arm64", "--name", "sf5-01-" + args.run_id,
            "--label", "task01.public_digest=" + conf["public_digest"], "--label", "task01.role=participant",
            "--network=none", "--cpus=1", "--memory=1g", "--memory-swap=1g", "--pids-limit=256",
            "--cap-drop=ALL", "--security-opt=no-new-privileges", "--read-only",
            "--tmpfs", "/tmp:rw,nosuid,nodev,size=192m,mode=1777", "--user", user,
            "--mount", "type=bind,src=" + conf["public_root"] + ",dst=/task,readonly",
            "--mount", "type=bind,src=" + str(root / "workspace") + ",dst=/work",
            "--workdir", "/work", "--env", "HOME=/tmp/task01-home", "--env", "XDG_CACHE_HOME=/tmp/task01-cache",
            "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "OMP_NUM_THREADS=1", "--env", "OPENBLAS_NUM_THREADS=1",
            "--env", "QT_QPA_PLATFORM=offscreen", "--entrypoint", "/usr/bin/sleep", NATIVE_IMAGE, "infinity"]
    result = subprocess.run(argv, capture_output=True, text=True)
    write_json(root / "broker" / "start.json", {"argv": argv, "stdout": result.stdout, "stderr": result.stderr, "exit_code": result.returncode})
    if result.returncode:
        raise ValueError("participant start failed: " + result.stderr[-1000:])
    state = {"schema": "task01-participant/v1", "run_id": args.run_id, "container_id": result.stdout.strip(), "user": user,
             "user_reason": "existing nonroot passwd entry required by pinned FreeCAD",
             "public_digest": conf["public_digest"], "task": conf["task"], "public_root": conf["public_root"],
             "workspace": "/work", "prompt": "/task/blind_prompt.md", "hard_model_tool_confinement": False,
             "boundary": "Fixed scoped broker plus external tool-trace audit; candidate has no host-tool ACL.",
             "model_started": False, "model_result": None,
             "broker_argv": [sys.executable, "-I", str(endpoint)],
             "transport": "fixed-no-host-args-json-stdin/v2",
             "endpoint_sha256": sha(endpoint)}
    write_json(root / "broker" / "state.json", state)
    write_json(root / "broker" / "public_inventory.json", inventory)
    _, got, checks = inspect(args.run_id, conf)
    write_json(root / "broker" / "container_inspect.json", got)
    write_json(root / "broker" / "boundary.json", checks)
    print(json.dumps(state, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"status": "INFRA_HOLD", "error": str(exc)}))
        raise SystemExit(125)
