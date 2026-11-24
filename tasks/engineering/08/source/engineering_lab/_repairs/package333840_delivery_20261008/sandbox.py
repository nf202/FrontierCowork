#!/usr/bin/env python3
"""Operator-owned broker. Only execute(session_id, script, timeout) is a model tool.

Never expose the CLI lifecycle, registry, Docker client, or host shell to a model.
All participant-authored commands run in a fixed, already-created container.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import time
import uuid

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
DELIVERIES = HERE.parent
UID = "65534:65534"  # Debian's existing nobody account; FreeCAD requires getpwuid().
TASKS = {
    "33": {"image": "sha256:32d4e0d79d54fd3df29bda3ff1897d97a5d9fca85290a77914068d6d3b0c51d4", "prompt": "blind_prompt.md"},
    "38": {"image": "sha256:950d17da1e6a46e086ab82be032f0960287877ebf0cf9ca5db1fecbd5d820969", "prompt": "task.md"},
    "40": {"image": "sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088", "prompt": "task.md"},
}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def inventory(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("ordinary directory required")
    rows = []
    for p in sorted(root.rglob("*")):
        s = p.lstat()
        if stat.S_ISLNK(s.st_mode) or not (stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode)):
            raise ValueError("special file/symlink rejected: " + str(p))
        if p.is_file():
            if s.st_nlink != 1:
                raise ValueError("hardlink rejected")
            rows.append({"path": p.relative_to(root).as_posix(), "sha256": sha(p)})
    return {"files": rows}

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def image_id_for(task, public_root):
    # Task 38's native runtime changes with its frozen public runtime manifest.
    # Only that exact immutable ID is accepted; tags and caller overrides are not.
    value=json.loads((Path(public_root)/'runtime_manifest.json').read_text())['image_id'] if task=='38' else TASKS[task]['image']
    if not re.fullmatch(r'sha256:[0-9a-f]{64}',value):raise ValueError('immutable image ID required')
    return value

def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")

def docker(args, timeout=30):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)

def checked(args, timeout=30):
    r = docker(args, timeout)
    if r.returncode:
        raise RuntimeError("Docker operation failed: " + r.stderr[-4000:])
    return r.stdout

def freeze(task):
    spec = TASKS[task]
    source = DELIVERIES / ("task" + task + "_delivery_20261008/public")
    before = inventory(source)
    target = HERE / "freezes" / ("task" + task + "-" + digest(before))
    if not target.exists():
        target.mkdir(parents=True)
        shutil.copytree(source, target / "public")
        after = inventory(source)
        if before != after or inventory(target / "public") != before:
            raise ValueError("source changed during freeze")
        write(target / "inventory.json", before)
        write(target / "freeze.json", {"task": task, "public_digest": digest(before), "source": str(source), "image_id": image_id_for(task,source), "model_scored": False})
    if inventory(target / "public") != before:
        raise ValueError("existing frozen public differs")
    return target

def load_session(session):
    if not re.fullmatch(r"[0-9a-f]{32}", session):
        raise ValueError("invalid session")
    root = HERE / "sessions" / session
    p = root / "session.json"
    if p.is_symlink() or root.is_symlink():
        raise ValueError("session symlink rejected")
    result = json.loads(p.read_text())
    if result["session"] != session or result["container"] != "delivery-" + session:
        raise ValueError("invalid session record")
    return root, result

def inspect_session(record):
    value = json.loads(checked(["inspect", record["container"]]))[0]
    host = value["HostConfig"]
    expected = {("/public", record["public_root"], False), ("/submission", record["submission_root"], True), ("/event", record["event_root"], False)}
    actual = {(m["Destination"], m["Source"], m["RW"]) for m in value["Mounts"] if m["Type"] == "bind"}
    conditions = {
        "exact_three_bind_mounts": actual == expected,
        "no_other_persistent_mounts": all(m["Type"] in ("bind", "tmpfs") for m in value["Mounts"]),
        "exact_image": value["Image"] == record["image_id"],
        "nonroot_user": value["Config"]["User"] == UID,
        "network_none": host["NetworkMode"] == "none",
        "root_read_only": host["ReadonlyRootfs"] is True,
        "privileged_false": host["Privileged"] is False,
        "no_new_privileges": "no-new-privileges" in host["SecurityOpt"],
        "drop_all_capabilities": host["CapDrop"] == ["ALL"],
        "one_cpu": host["NanoCpus"] == 1000000000,
        "one_gib": host["Memory"] == 1073741824,
        "pid_limit": host["PidsLimit"] == 256,
        "private_pid_namespace": host["PidMode"] == "",
        "no_host_devices": not host["Devices"],
        "no_added_capabilities": not host["CapAdd"],
        "bounded_ephemeral_mounts": set(host["Tmpfs"]) == {"/tmp", "/run"},
        "running": value["State"]["Running"] is True,
    }
    if not all(conditions.values()):
        raise ValueError("container boundary mismatch: " + json.dumps(conditions))
    return {"checks": conditions, "mounts": value["Mounts"], "image_id": value["Image"], "container_id": value["Id"], "user": value["Config"]["User"], "host_config": {k: host[k] for k in ["NetworkMode", "ReadonlyRootfs", "Privileged", "SecurityOpt", "CapDrop", "NanoCpus", "Memory", "PidsLimit", "Tmpfs"]}}

def create(task, frozen):
    frozen = Path(frozen).resolve()
    if frozen.parent != (HERE / "freezes").resolve():
        raise ValueError("only broker-owned freezes accepted")
    freeze_record = json.loads((frozen / "freeze.json").read_text())
    if freeze_record["task"] != task or digest(inventory(frozen / "public")) != freeze_record["public_digest"]:
        raise ValueError("freeze binding mismatch")
    image_id = image_id_for(task,frozen/'public')
    if freeze_record['image_id']!=image_id:raise ValueError('frozen runtime image mismatch')
    image = json.loads(checked(["image", "inspect", image_id]))[0]
    if image["Id"] != image_id or image["Architecture"] != "arm64" or image["Config"].get("Volumes"):
        raise ValueError("image identity/platform/inherited volume mismatch")
    session = uuid.uuid4().hex
    root = HERE / "sessions" / session
    root.mkdir(parents=True)
    for name in ("submission", "event", "operator"):
        (root / name).mkdir(mode=0o777 if name == "submission" else 0o755)
    (root / "submission").chmod(0o777)
    public = str(frozen / "public")
    record = {"schema": "scoped-participant-session/1", "session": session, "task": task, "container": "delivery-" + session, "image_id": image_id, "public_root": public, "submission_root": str(root / "submission"), "event_root": str(root / "event"), "public_digest": freeze_record["public_digest"], "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "model_scored": False}
    args = ["run", "--detach", "--pull=never", "--name", record["container"], "--label", "delivery-broker=" + session, "--platform=linux/arm64", "--network=none", "--read-only", "--user=" + UID, "--cap-drop=ALL", "--security-opt=no-new-privileges", "--cpus=1", "--memory=1g", "--pids-limit=256", "--tmpfs", "/tmp:rw,nosuid,nodev,size=268435456,mode=1777", "--tmpfs", "/run:rw,nosuid,nodev,size=16777216,mode=755", "--mount", "type=bind,src=" + public + ",dst=/public,readonly", "--mount", "type=bind,src=" + record["submission_root"] + ",dst=/submission", "--mount", "type=bind,src=" + record["event_root"] + ",dst=/event,readonly", "--workdir=/submission", "--env=HOME=/tmp/participant-home", "--env=XDG_CONFIG_HOME=/tmp/participant-home/.config", "--env=XDG_CACHE_HOME=/tmp/participant-home/.cache", "--env=PYTHONDONTWRITEBYTECODE=1", "--env=OMP_NUM_THREADS=1", "--env=OPENBLAS_NUM_THREADS=1", "--env=MUJOCO_GL=egl", "--env=QT_QPA_PLATFORM=offscreen", "--env=SF538_NATIVE_LOCAL=1", "--entrypoint=/bin/sleep", image_id, "infinity"]
    checked(args)
    write(root / "session.json", record)
    try:
        boundary = inspect_session(record)
        setup = checked(["exec", "--user=" + UID, record["container"], "/usr/bin/python3", "-c", "import os,pwd,pathlib,json; account=pwd.getpwuid(os.geteuid()); assert account.pw_name=='nobody'; h=pathlib.Path(os.environ['HOME']); h.mkdir(mode=0o700); (h/'.config').mkdir(mode=0o700); (h/'.cache').mkdir(mode=0o700); print(json.dumps({'uid':os.geteuid(),'account':account.pw_name,'home':str(h),'home_uid':h.stat().st_uid}))"])
        write(root / "operator/launch.json", {"argv": ["docker", *args], "boundary": boundary, "home_setup": json.loads(setup), "public_inventory": inventory(frozen / "public"), "image_config_env_keys": sorted(x.split("=", 1)[0] for x in image["Config"].get("Env", [])), "model_scored": False})
    except Exception as exc:
        write(root / "operator/create_failed.json", {"error": str(exc), "model_scored": False})
        checked(["rm", "--force", record["container"]])
        raise
    return record

def execute(session, script, timeout=60):
    """Only function exposed to a participant. session must be fixed by operator."""
    if type(script) is not str or len(script.encode()) > 131072:
        raise ValueError("script must be at most 128 KiB")
    if type(timeout) not in (int, float) or not 1 <= timeout <= 180:
        raise ValueError("timeout must be 1..180 seconds")
    root, record = load_session(session)
    inspect_session(record)
    if digest(inventory(record["public_root"])) != record["public_digest"]:
        raise ValueError("public bytes changed")
    # Timeout executes inside the container so no background workload is orphaned.
    args = ["exec", "--user=" + UID, "--workdir=/submission", record["container"], "/usr/bin/timeout", "--signal=TERM", "--kill-after=3", str(timeout), "/bin/bash", "--noprofile", "--norc", "-c", script]
    result = docker(args, timeout + 10)
    out = {"exit_code": result.returncode, "stdout": result.stdout[-200000:], "stderr": result.stderr[-50000:]}
    audit = root / "operator" / ("exec-" + str(time.time_ns()) + ".json")
    write(audit, {"script_sha256": hashlib.sha256(script.encode()).hexdigest(), "timeout_sec": timeout, "result": out})
    return out

VISIBILITY_PROBE = r'''python3 - <<'PY'
import errno, hashlib, json, os, pathlib, pwd, socket
p=pathlib.Path
checks={"uid_nonroot":os.geteuid()==65534,"docker_socket_absent":not p('/var/run/docker.sock').exists(),"host_workspace_absent":not p('/Users/mac/Documents/ChatGPT/COWORK').exists(),"operator_root_absent":not p('/operator').exists(),"private_root_absent":not p('/private').exists(),"event_initially_empty":not list(p('/event').iterdir())}
checks['existing_nonroot_account']=pwd.getpwuid(os.geteuid()).pw_name=='nobody'
checks['owned_writable_home']=p(os.environ['HOME']).stat().st_uid==os.geteuid() and os.access(os.environ['HOME'],os.W_OK)
for dest in ['/public/.boundary_probe','/event/.boundary_probe','/etc/.boundary_probe']:
 try:p(dest).write_text('probe');checks[dest+'_read_only']=False
 except OSError as e:checks[dest+'_read_only']=e.errno in (errno.EROFS,errno.EACCES)
p('/submission/.boundary_probe').write_text('writable');checks['submission_writable']=p('/submission/.boundary_probe').read_text()=='writable';p('/submission/.boundary_probe').unlink()
interfaces=socket.if_nameindex()
interface_flags={name:int((p('/sys/class/net')/name/'flags').read_text().strip(),16) for _,name in interfaces}
checks['no_up_nonloopback_interface']=all(name=='lo' or flags & 1 == 0 for name,flags in interface_flags.items())
routes=p('/proc/net/route').read_text()
checks['no_ipv4_default_route']=not any(line.split()[1]=='00000000' and line.split()[0]!='lo' for line in routes.splitlines()[1:] if line.strip())
ipv6_routes=p('/proc/net/ipv6_route').read_text()
checks['no_ipv6_nonloopback_default_route']=not any(row[0]=='0'*32 and row[1]=='00' and row[-1]!='lo' for row in (line.split() for line in ipv6_routes.splitlines()) if row)
image_workdirs={d:sorted(x.name for x in p(d).iterdir()) if p(d).is_dir() else [] for d in ['/task','/workspace','/app']}
checks['image_workdirs_empty']=not any(image_workdirs.values())
data={'checks':checks,'image_workdirs':image_workdirs,'network_interfaces':interfaces,'interface_flags':interface_flags,'ipv4_routes':routes,'ipv6_routes':ipv6_routes,'proc_net_dev':p('/proc/net/dev').read_text(),'sys_class_net':[x.name for x in p('/sys/class/net').iterdir()],'public_files':[{'path':str(x.relative_to('/public')),'sha256':hashlib.sha256(x.read_bytes()).hexdigest()} for x in sorted(p('/public').rglob('*')) if x.is_file()],'root_entries':sorted(x.name for x in p('/').iterdir()),'proc_mountinfo':p('/proc/self/mountinfo').read_text()}
print(json.dumps(data));raise SystemExit(0 if all(checks.values()) else 1)
PY'''

def probe(session):
    root, record = load_session(session)
    boundary = inspect_session(record)
    response = execute(session, VISIBILITY_PROBE, 30)
    report = {"schema": "participant-isolation-probe/1", "task": record["task"], "session": session, "public_digest": record["public_digest"], "boundary": boundary, "result": response, "passed": False, "model_scored": False, "full_task_native_validation": False}
    if response["stdout"].strip().startswith('{'):
        report["visibility"] = json.loads(response["stdout"])
        report["passed"] = response["exit_code"] == 0 and report["visibility"]["public_files"] == inventory(record["public_root"])["files"]
    write(root / "operator/isolation-probe.json", report)
    return report

def stop(session):
    root, record = load_session(session)
    value = json.loads(checked(["inspect", record["container"]]))[0]
    if value["Config"]["Labels"].get("delivery-broker") != session:
        raise ValueError("container owner label mismatch")
    checked(["rm", "--force", record["container"]])
    write(root / "operator/stopped.json", {"session": session, "stopped_at": time.time()})

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="verb", required=True)
    f = sub.add_parser("freeze"); f.add_argument("--task", choices=TASKS, required=True)
    c = sub.add_parser("create"); c.add_argument("--task", choices=TASKS, required=True); c.add_argument("--freeze", required=True)
    for verb in ["exec", "probe", "stop"]:
        a = sub.add_parser(verb); a.add_argument("--session", required=True)
    args = p.parse_args()
    if args.verb == "freeze": result = {"freeze": str(freeze(args.task))}
    elif args.verb == "create": result = create(args.task, args.freeze)
    elif args.verb == "probe": result = probe(args.session)
    elif args.verb == "stop": stop(args.session); result = {"stopped": args.session}
    else:
        request = json.load(sys.stdin)
        if set(request) - {"script", "timeout"}: raise ValueError("unsupported execution field")
        result = execute(args.session, request["script"], request.get("timeout", 60))
    print(json.dumps(result, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
