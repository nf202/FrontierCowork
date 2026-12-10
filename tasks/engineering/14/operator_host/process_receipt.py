"""Task14 transport-only receipts. No native/scientific fallback or retry."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import time


class Infrastructure(RuntimeError):
    pass


def write_new(path, value):
    with open(path, "x", opener=lambda p, f: os.open(p, f, 0o600)) as out:
        out.write(json.dumps(value, indent=2, allow_nan=False) + "\n")


def stream_pin(path):
    with open(path, "rb") as stream:
        return {"path": str(path), "bytes": os.fstat(stream.fileno()).st_size,
                "sha256": hashlib.file_digest(stream, "sha256").hexdigest()}


def inventory(path, *, allow_missing=False):
    root = Path(path)
    try:
        root.lstat()
    except FileNotFoundError:
        if allow_missing:
            return {"path": str(root), "kind": "missing", "files": {}, "bytes": 0}
        raise
    if root.is_symlink() or not (root.is_file() or root.is_dir()):
        raise Infrastructure("ordinary declared input required")
    files = [root] if root.is_file() else sorted(root.rglob("*"))
    found, total = {}, 0
    for item in files:
        s = item.lstat()
        if stat.S_ISDIR(s.st_mode):
            continue
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
            raise Infrastructure("input link/special type")
        total += s.st_size
        if len(found) >= 20000 or total > 512 * 1024**2:
            raise Infrastructure("input receipt bound; no scientific score")
        h = hashlib.sha256()
        with os.fdopen(os.open(item, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
            opened = os.fstat(stream.fileno())
            identity = lambda x: (x.st_dev, x.st_ino, x.st_size, x.st_mtime_ns, x.st_ctime_ns)
            if identity(opened) != identity(s):
                raise Infrastructure("input replaced before hashing")
            size = 0
            while block := stream.read(1048576):
                size += len(block); h.update(block)
            if size != s.st_size or identity(os.fstat(stream.fileno())) != identity(s):
                raise Infrastructure("input changed while hashing")
        found[item.name if root.is_file() else str(item.relative_to(root))] = {"bytes": size, "sha256": h.hexdigest()}
    return {"path": str(root), "kind": "file" if root.is_file() else "directory", "files": found, "bytes": total}


def run_process(command, stem, *, authority, cwd, environment, timeout, context, inputs, owned=None, runner=subprocess.run):
    """Same original blocking subprocess.run budget; exclusive intent/result/logs."""
    authority = Path(authority)
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,180}", stem) or not isinstance(command, list) or not all(type(v) is str for v in command):
        raise Infrastructure("fixed argv/stem required")
    # Absent/ordinary-file candidate output remains for the unchanged evaluator
    # to reject scientifically; missing trusted inputs are infrastructure.
    snapshot = lambda: {name: inventory(path, allow_missing=name == "submission") for name, path in inputs.items()}
    before = snapshot()
    start = datetime.datetime.now(datetime.UTC).isoformat()
    intent = {"schema": "task14-blocking-process-intent/v1", "argv": command, "cwd": str(cwd),
        "stdin": "DEVNULL", "timeout_sec": timeout, "context": context, "owned": owned,
        "inputs_before": before, "start_UTC": start, "no_retry": True}
    write_new(authority / (stem + ".intent.json"), intent)
    result = {"schema": "task14-blocking-process-result/v1", "intent_sha256": hashlib.sha256((authority / (stem + ".intent.json")).read_bytes()).hexdigest(),
        "argv": command, "start_UTC": start, "complete_observation": False, "returncode": None,
        "remote_state_unknown": owned is not None, "error": None, "inputs_unchanged": False}
    logs = {kind: authority / (stem + "." + kind + ".log") for kind in ("stdout", "stderr")}
    started = time.monotonic()
    try:
        with logs["stdout"].open("xb") as stdout, logs["stderr"].open("xb") as stderr:
            observed = runner(command, env=environment, cwd=cwd, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, timeout=timeout)
        result.update(returncode=observed.returncode, complete_observation=True, remote_state_unknown=observed.returncode != 0)
        result["inputs_unchanged"] = before == snapshot()
        if not result["inputs_unchanged"]:
            raise Infrastructure("declared readonly inputs changed")
        if type(observed.returncode) is not int or observed.returncode != 0:
            raise Infrastructure("trusted blocking process returned nonzero")
    except Exception as error:
        result["error"] = type(error).__name__ + ": " + str(error)
        if not result["complete_observation"]:
            result["remote_state_unknown"] = True
        raise Infrastructure("Task14 process infrastructure invalid; no retry/score") from error
    finally:
        result.update(end_UTC=datetime.datetime.now(datetime.UTC).isoformat(), elapsed_sec=time.monotonic() - started)
        result["streams"] = {kind: stream_pin(path) for kind, path in logs.items() if path.is_file()}
        write_new(authority / (stem + ".process.json"), result)
    return result


def query(argv, *, deadline, runner=subprocess.run):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise Infrastructure("original35s cleanup deadline exhausted")
    record = {"argv": argv, "complete_observation": False, "returncode": None, "stdout": "", "stderr": "", "error": None}
    try:
        value = runner(argv, text=True, capture_output=True, timeout=min(10, remaining))
        if type(value.returncode) is not int or type(value.stdout) is not str or type(value.stderr) is not str:
            raise Infrastructure("metadata reply types invalid")
        record.update(complete_observation=True, returncode=value.returncode, stdout=value.stdout, stderr=value.stderr)
        if len(value.stdout.encode()) + len(value.stderr.encode()) > 65536:
            raise Infrastructure("fixed metadata response exceeds64KiB")
    except Exception as error:
        record["error"] = type(error).__name__ + ": " + str(error)
    return record


def author_run(process, *, command, stem, authority, name, token, image, context, runner=subprocess.run):
    """Normal blocking run--rm + exact current name absence, not full-CID proof.

    On abnormal paths, only a positively inspected same name/image/nonce may be
    stopped/removed once. No force, repeat, global cleanup or daemon repair.
    """
    if name != "cowork14-private-author-" + token or not re.fullmatch(r"[0-9a-f]{32}", token):
        raise Infrastructure("fixed author name/nonce")
    own = {"name": name, "token": token, "image_id": image}
    if command[:3] != ["docker", "run", "--rm"] or command.count(image) != 1 or "--name" not in command or command[command.index("--name") + 1] != name or "--label=cowork-r3-private-author=" + token not in command:
        raise Infrastructure("fixed source author argv/identity")
    record = {"schema": "task14-private-author-lifecycle/v1", "owned": own, "context": context, "argv": command,
        "actual_CID": None, "complete": False, "process_started": False, "normal_blocking_return": False,
        "daemon_terminal_inspected": False, "queries": [], "cleanup_actions": [], "error": None,
        "terminal_scope": "BLOCKING_DOCKER_RUN_RC0_ONLY_NO_FULL_CHILD_CID_INSPECT"}
    record.update(author_process_timeout_sec=1800, metadata_before_timeout_sec=10, cleanup_timeout_sec=35)
    def checked(args, deadline):
        r = query(["docker", *args], deadline=deadline, runner=runner); record["queries"].append(r)
        if not r["complete_observation"] or r["error"] or r["returncode"] != 0:
            raise Infrastructure("author lifecycle metadata/cleanup unknown")
        return r["stdout"].strip()
    failure = None
    try:
        # A source-bound daemon identity receipt, not a health repair/fallback.
        record["daemon_before"] = checked(["info", "--format", "{{.ID}}"], time.monotonic() + 10)
        if not re.fullmatch(r"[A-Za-z0-9-]{16,80}", record["daemon_before"]):
            raise Infrastructure("daemon identity unavailable")
        record["process_started"] = True
        process(owned=own)
        record["normal_blocking_return"] = True
    except Exception as error:
        failure = error; record["error"] = type(error).__name__ + ": " + str(error)
    finally:
        if record["process_started"]:
            deadline = time.monotonic() + 35
            try:
                ps = ["ps", "--all", "--no-trunc", "--filter", "name=^/" + name + "$", "--format", "{{.ID}}"]
                found = checked(ps, deadline)
                if found:
                    if not re.fullmatch(r"[0-9a-f]{64}", found):
                        raise Infrastructure("ambiguous exact author name")
                    # Project only identity/state, never Config.Env or secrets.
                    fmt = '{"Id":{{json .Id}},"Image":{{json .Image}},"Name":{{json .Name}},"State":{{json .State}},"token":{{json (index .Config.Labels "cowork-r3-private-author")}}}'
                    info = json.loads(checked(["inspect", "--format", fmt, found], deadline))
                    if info.get("Id") != found or info.get("Image") != image or info.get("Name") != "/" + name or info.get("token") != token:
                        raise Infrastructure("owned author actual identity mismatch; cleanup refused")
                    record["actual_CID"] = found; record["inspect_before_cleanup"] = info
                    if record["normal_blocking_return"]:
                        failure = Infrastructure("run--rm returned0 but owned container remains; no success")
                        record["error"] = str(failure)
                    if info["State"].get("Running") is True:
                        checked(["stop", "--time=1", found], deadline)
                        record["cleanup_actions"].append({"action": "stop", "CID": found})
                    # Auto-remove can complete after stop: inspect only if still present.
                    present = checked(ps, deadline)
                    if present:
                        if present != found:
                            raise Infrastructure("author exact identity changed during cleanup")
                        after = json.loads(checked(["inspect", "--format", fmt, found], deadline))
                        state = after["State"]
                        if after["Id"] != found or after["Image"] != image or after["token"] != token or state.get("Running") is not False or state.get("Pid") != 0 or state.get("Status") != "exited":
                            raise Infrastructure("author not daemon-terminal; normal rm refused")
                        record["terminal_before_remove"] = after; record["daemon_terminal_inspected"] = True
                        checked(["rm", found], deadline)
                        record["cleanup_actions"].append({"action": "rm", "CID": found})
                    if checked(ps, deadline):
                        raise Infrastructure("author final exact name absence unproven")
                record["exact_name_absent"] = True
                record["daemon_after"] = checked(["info", "--format", "{{.ID}}"], deadline)
                if record["daemon_after"] != record.get("daemon_before"):
                    raise Infrastructure("author daemon identity changed")
                record["complete"] = record["normal_blocking_return"] and failure is None
            except Exception as error:
                failure = error; record["error"] = type(error).__name__ + ": " + str(error)
        process_receipt = Path(authority) / (stem + ".process.json")
        record["process_receipt"] = {"path": str(process_receipt), "sha256": hashlib.sha256(process_receipt.read_bytes()).hexdigest()} if process_receipt.is_file() else None
        write_new(Path(authority) / (stem + ".author.json"), record)
    if failure is not None or not record["complete"]:
        raise Infrastructure("Task14 author lifecycle unknown/invalid; no scientific0") from failure
    return record
