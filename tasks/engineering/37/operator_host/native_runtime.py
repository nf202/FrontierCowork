"""MIT: Task37 OR2 private transport. Science stays in the retained builder modules."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile
import time
import uuid

NATIVE = "sha256:140a5bff8f8a9e3af7d0a4863eea372ae8d570f9696d5647905dd9dee9d14927"
HELPER = "sha256:191f0d719d2fe1fadb91b9062dc8a21aa62dd8439bb8db4eea0da76454c24549"
LIMIT_INPUT = 402653184


class NativeInfrastructure(RuntimeError):
    pass


class CandidateBudgetExhausted(ValueError):
    pass


def call(argv, timeout):
    return subprocess.run(argv, capture_output=True, text=True, timeout=timeout)


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def require(ok, why):
    if not ok:
        raise NativeInfrastructure(why)


def canonical_cap_set(values, *, allow_none=False):
    """Docker CAP_NAME and NAME are one capability, never extra authority."""
    if values is None and allow_none:
        return set()
    require(type(values) is list, "capabilities must be a list (native null means none)")
    known = {"CHOWN", "FOWNER", "FSETID", "DAC_OVERRIDE"}
    result = set()
    for value in values:
        require(type(value) is str, "capability names must be strings")
        name = value.removeprefix("CAP_")
        require(name in known, "unknown or repeatedly prefixed capability")
        require(name not in result, "duplicate canonical capability")
        result.add(name)
    return result


def stage(source, parent):
    """New0444/0555 copies only. Never chmod source/candidate/old evidence."""
    source = Path(source)
    require(not source.is_symlink(), "ordinary private input root")
    dest = Path(tempfile.mkdtemp(prefix="or2-readonly-input-", dir=parent))
    entries, total = {}, 0
    paths = [source] if source.is_file() else sorted(source.rglob("*"))
    require(source.is_file() or source.is_dir(), "ordinary input root")
    for item in paths:
        info = item.lstat()
        target = dest / (source.name if source.is_file() else item.relative_to(source))
        require(not item.is_symlink(), "no linked private input")
        if stat.S_ISDIR(info.st_mode):
            target.mkdir(parents=True, exist_ok=True)
        else:
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "ordinary singlelink input")
            total += info.st_size
            require(total <= LIMIT_INPUT and len(entries) < 20000, "original input capacity")
            target.parent.mkdir(parents=True, exist_ok=True)
            with os.fdopen(os.open(item, os.O_RDONLY | os.O_NOFOLLOW), "rb") as reader:
                opened = os.fstat(reader.fileno())
                require((opened.st_dev, opened.st_ino, opened.st_size, opened.st_mtime_ns) ==
                        (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns), "input open identity")
                h = hashlib.sha256()
                size = 0
                with target.open("xb") as writer:
                    while block := reader.read(65536):
                        size += len(block)
                        require(size <= info.st_size, "growing input")
                        h.update(block)
                        writer.write(block)
                ended = os.fstat(reader.fileno())
                require(size == info.st_size and (ended.st_ino, ended.st_size, ended.st_mtime_ns) ==
                        (info.st_ino, info.st_size, info.st_mtime_ns), "stable complete input")
            target.chmod(0o444)
            entries[target.relative_to(dest).as_posix()] = h.hexdigest()
    for directory in sorted((p for p in dest.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        directory.chmod(0o555)
    dest.chmod(0o555)
    return (dest / source.name if source.is_file() else dest), {"files": entries, "bytes": total}


GRANT = """import json,os,stat
fd=os.open('/out',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
s=os.fstat(fd)
assert stat.S_ISDIR(s.st_mode) and not os.listdir(fd)
os.fchown(fd,-1,1000);os.fchmod(fd,0o2770)
t=os.fstat(fd)
assert t.st_uid==s.st_uid and t.st_gid==1000 and stat.S_IMODE(t.st_mode)==0o2770
os.close(fd)
print(json.dumps({'worker_gid':1000,'directory_mode':'2770','owner_uid_preserved':True}))
"""
READBACK = """import json,os,stat
count=0;total=0
def walk(fd):
 global count,total
 for name in os.listdir(fd):
  s=os.stat(name,dir_fd=fd,follow_symlinks=False)
  assert stat.S_ISDIR(s.st_mode) or (stat.S_ISREG(s.st_mode) and s.st_nlink==1)
  child=os.open(name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=fd)
  try:
   t=os.fstat(child);assert (t.st_ino,t.st_dev,t.st_mode,t.st_nlink)==(s.st_ino,s.st_dev,s.st_mode,s.st_nlink)
   if stat.S_ISDIR(t.st_mode):
    walk(child);os.fchmod(child,0o755)
   else:
    assert stat.S_ISREG(t.st_mode) and t.st_nlink==1
    count+=1;total+=t.st_size
    assert count<=20000 and total<=1073741824
    if stat.S_IMODE(t.st_mode)!=0o444:os.fchmod(child,0o644)
  finally:os.close(child)
fd=os.open('/out',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
walk(fd);os.fchmod(fd,0o2770);os.close(fd)
print(json.dumps({'ordinary_files':count,'bytes':total,'nofollow':True,'readonly0444_preserved':True}))
"""


def one(create, *, image, user, entrypoint, command, receipt_path, timeout, runner=call, whole_deadline=False):
    """One create/start, authoritative terminal, normal same-CID rm/absence."""
    token = uuid.uuid4().hex
    deadline = time.monotonic() + timeout if whole_deadline else None
    def invoke(arguments, step_timeout):
        if deadline is not None:
            remaining = deadline - time.monotonic()
            require(remaining > 0, "original whole helper45s budget exhausted")
            step_timeout = min(step_timeout, remaining)
        return runner(arguments, step_timeout)
    label = "cowork.task37.or2"
    argv = [*create, "--label", label + "=" + token, "--entrypoint=" + entrypoint, image, *command]
    receipt = {"schema": "task37-or2-owned-process/v1", "create_argv": argv, "expected_image": image,
               "user": user, "command": command, "no_retry": True, "CID": None, "complete": False}
    save(receipt_path, receipt)
    try:
        result = invoke(argv, 30)
        receipt["create"] = {"rc": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
        require(result.returncode == 0 and len(result.stdout.strip()) == 64
                and all(c in "0123456789abcdef" for c in result.stdout.strip()), "single owned create/fullCID")
        cid = receipt["CID"] = result.stdout.strip()
        save(receipt_path, receipt)
        start_error = None
        try:
            started = invoke(["docker", "start", "--attach", cid], timeout)
            receipt["attach"] = {"rc": started.returncode, "stdout": started.stdout, "stderr": started.stderr}
        except (OSError, subprocess.TimeoutExpired) as error:
            start_error = error
            receipt["attach"] = {"observation_unknown": True, "error": type(error).__name__ + ": " + str(error)}
        inspected = invoke(["docker", "inspect", cid], 20)
        require(inspected.returncode == 0, "authoritative terminal inspect")
        records = json.loads(inspected.stdout)
        require(isinstance(records, list) and len(records) == 1 and isinstance(records[0], dict),
                "one exact-CID inspection record")
        info = records[0]
        config, state = info["Config"], info["State"]
        receipt["terminal"] = {k: info[k] for k in ("Id", "Image", "State", "Mounts", "HostConfig")}
        receipt["terminal"]["Config"] = {k: config[k] for k in ("User", "Entrypoint", "Cmd", "Labels")}
        require(info["Id"] == cid and info["Image"] == image and config["User"] == user
                and config["Entrypoint"] == [entrypoint] and config["Cmd"] == command
                and config["Labels"].get(label) == token, "actual CID/image/UID/label/argv")
        h = info["HostConfig"]
        is_native = image == NATIVE
        expected_caps = canonical_cap_set([x.split("=", 1)[1] for x in create if x.startswith("--cap-add=")])
        require(h["NetworkMode"] == "none" and h["ReadonlyRootfs"] is True
                and h["Privileged"] is False and h["CapDrop"] == ["ALL"]
                and canonical_cap_set(h.get("CapAdd"), allow_none=is_native) == expected_caps
                and any(x in ("no-new-privileges", "no-new-privileges:true") for x in h["SecurityOpt"])
                and h["Memory"] == (1073741824 if is_native else 67108864)
                and h["NanoCpus"] == (1000000000 if is_native else 250000000)
                and h["PidsLimit"] == (128 if is_native else 32)
                and not h.get("PortBindings"), "actual fixed resource/security profile")
        bindings = {}
        for i, item in enumerate(create):
            if item == "--mount":
                parts = dict(x.split("=", 1) for x in create[i + 1].split(",") if "=" in x)
                bindings[parts["dst"]] = (parts["src"], "readonly" not in create[i + 1].split(","))
        require(len(info["Mounts"]) == len(bindings), "all and only declared mounts")
        for mount in info["Mounts"]:
            expected_source, writable = bindings[mount["Destination"]]
            require(mount["Type"] == "bind" and mount["RW"] is writable
                    and mount["Source"] in (expected_source, "/host_mnt" + expected_source),
                    "actual exact authority bind and access mode")
        require(state["Status"] == "exited" and state["Running"] is False and state["Pid"] == 0
                and state["OOMKilled"] is False and not state["Error"] and type(state["ExitCode"]) is int
                and 0 <= state["ExitCode"] <= 255,
                "true daemon terminal, not transport/timeout/OOM")
        stamps = [datetime.datetime.fromisoformat(state[k].replace("Z", "+00:00"))
                  for k in ("StartedAt", "FinishedAt")]
        require(all(s.tzinfo and s.year > 2000 for s in stamps) and stamps[1] >= stamps[0], "real native timestamps")
        require(start_error is None, "local start output observation unknown; daemon state alone cannot pass")
        require(started.returncode in (0, state["ExitCode"]), "native output transport exit differs")
        removed = invoke(["docker", "rm", cid], 30)
        receipt["remove"] = {"rc": removed.returncode, "stdout": removed.stdout, "stderr": removed.stderr}
        require(removed.returncode == 0 and removed.stdout.strip() == cid, "normal exact terminal CID cleanup")
        absent = invoke(["docker", "ps", "--all", "--no-trunc", "--filter", "id=" + cid,
                         "--format", "{{.ID}}"], 20)
        receipt["absence"] = {"rc": absent.returncode, "stdout": absent.stdout, "stderr": absent.stderr}
        require(absent.returncode == 0 and not absent.stdout.strip(),
                "typed exact full-CID absence and reachable same daemon, not stderr spelling")
        receipt["complete"] = True
        return {"returncode": state["ExitCode"], "stdout": started.stdout, "stderr": started.stderr}
    except Exception as error:
        receipt["infrastructure_error"] = type(error).__name__ + ": " + str(error)
        raise NativeInfrastructure("Owned process incomplete; no retry/force/score: " + str(error)) from error
    finally:
        save(receipt_path, receipt)


def helper(output, script, kind):
    """Fixed output-only programs. Each helper now retains its actual CID."""
    create = ["docker", "create", "--pull=never", "--platform=linux/arm64", "--name",
              "task37-or2-" + kind + "-" + uuid.uuid4().hex[:12], "--network=none", "--read-only",
              "--user=0:0", "--cap-drop=ALL", "--security-opt=no-new-privileges",
              "--cpus=.25", "--memory=64m", "--pids-limit=32", "--workdir=/"]
    for capability in (("CHOWN", "FOWNER", "FSETID") if kind == "grant" else ("DAC_OVERRIDE", "FOWNER", "FSETID")):
        create.append("--cap-add=" + capability)
    create += ["--mount", "type=bind,src=" + str(output.resolve()) + ",dst=/out"]
    result = one(create, image=HELPER, user="0:0", entrypoint="python3", command=["-I", "-c", script],
                 receipt_path=output.parent / (output.name + "." + kind + ".json"), timeout=45,
                 whole_deadline=True)
    require(result["returncode"] == 0, "fixed helper program failed")
    return json.loads(result["stdout"])


def install(broker, workspace):
    require(broker.IMAGE == NATIVE, "unchanged exact scientific software image")
    errors = []
    original = broker.command

    def healthy():
        if errors:
            raise NativeInfrastructure("Prior authoritative infrastructure failure: " + repr(errors))

    def control(argv, timeout=360):
        if argv[:2] not in (["docker", "pause"], ["docker", "unpause"]):
            return original(argv, timeout=timeout)
        try:
            cid = getattr(broker, "_bridge_container_id", None)
            require(cid and argv == ["docker", argv[1], cid], "current bridge lifecycle authority")
            result = original(argv, timeout=timeout)
            inspected = original(["docker", "inspect", cid], timeout=20)
            require(result["returncode"] == inspected["returncode"] == 0, "lifecycle transport")
            info = json.loads(inspected["stdout"])[0]
            require(info["Id"] == cid and info["State"]["Running"] is True
                    and info["State"]["Paused"] is (argv[1] == "pause"), "actual bridge lifecycle state")
            return result
        except Exception as error:
            errors.append(str(error))
            raise NativeInfrastructure("Bridge lifecycle is infrastructure, not science") from error

    def native(snapshot, output, notice=None):
        healthy()
        try:
            output = Path(output)
            output.mkdir(parents=True, exist_ok=False)
            helper(output, GRANT, "grant")
            submission, submission_receipt = stage(snapshot, output.parent)
            public, public_receipt = stage(broker.PUBLIC, output.parent)
            command = ["/task/runtime/run.py", "run", "/submission", "/result/run"]
            if notice is not None:
                (output / "issued_notice.json").write_text(json.dumps(notice, indent=2) + "\n")
                (output / "issued_notice.json").chmod(0o444)
                command += ["--notice", "/result/issued_notice.json"]
            create = ["docker", "create", "--pull=never", "--name",
                      "sf45-native-" + hashlib.sha256(str(output).encode()).hexdigest()[:12],
                      "--cpus=1", "--memory=1g", "--network=none", "--read-only", "--cap-drop=ALL",
                      "--security-opt=no-new-privileges", "--pids-limit=128", "--user=1000:1000",
                      "--workdir=/tmp", "--env=PYTHONDONTWRITEBYTECODE=1",
                      "--tmpfs", "/tmp:rw,nosuid,nodev,size=128m,mode=1777"]
            for source, destination, readonly in ((public, "/task", True), (submission, "/submission", True),
                                                   (output, "/result", False)):
                create += ["--mount", "type=bind,src=" + str(source.resolve()) + ",dst=" + destination
                           + (",readonly" if readonly else "")]
            save(output.parent / (output.name + ".inputs.json"),
                 {"submission": submission_receipt, "public": public_receipt, "source_modes_unchanged": True})
            remaining = broker.NATIVE_DEADLINE - time.monotonic()
            if remaining < 3:
                raise CandidateBudgetExhausted("bounded native phase time exhausted before launch")
            result = one(create, image=NATIVE, user="1000:1000", entrypoint="python3", command=command,
                         receipt_path=output.parent / (output.name + ".native-completion.json"),
                         timeout=min(300, remaining - 2))
            helper(output, READBACK, "readback")
            return result
        except CandidateBudgetExhausted:
            raise
        except Exception as error:
            errors.append(str(error))
            raise NativeInfrastructure("Native admission/completion/readback invalid") from error

    broker.command = control
    broker.native_private = native
    broker.assert_native_infrastructure = healthy
