"""Host-owned native transport capsule, independent of the scientific evaluator."""
from __future__ import annotations
import hashlib
from contextlib import contextmanager
import importlib.util
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import stat
import subprocess
import tempfile
import time
import uuid

SPEC = importlib.util.spec_from_file_location("bridge31_declarative_guard", Path(__file__).with_name("document_guard.py"))
GUARD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GUARD)
# Use the image's real, fixed non-login NSS identity. FreeCAD's library queries
# getpwuid() even when HOME is set; an arbitrary unmapped UID cannot initialize.
# Each native actor still has its own PID/cgroup/filesystem capsule, with no
# live candidate volume, authority/key/log mount, capabilities or network.
UID = "65534:65534"
REVISION = "nonroot-native-capsule-r4-exec-attestation"
IMAGE = "sha256:bb84b66367ed4897a2b1213b20c29742c0d04efcb7f085d872db47c26438d1e5"
SOURCES = {
    "evaluate.py": "a135f99d544b91a857a997c4a3a88f204c7454be3854ed41df034ab62b70f283",
    "native_verify.py": "9c51e3f6b666b966d2ead7cabdd6e323efa5d575010acf98f6fa2cd1d28b4602",
    "recalc_verify.py": "ff30206431555617e253be18e46eef97dce6ccb82c8d03663f58c234fc7deb62",
}
INPUTS = ("bridge.FCStd", "bridge.step", "load_sheet.ods")
SCRIPTS = ("native_verify.py", "recalc_verify.py")


class NativeInfrastructure(RuntimeError):
    pass


@contextmanager
def close_before_directory_cleanup(callback):
    try:
        yield
    finally:
        callback()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bounded_output_tree(root):
    count = size = 0
    for path in Path(root).rglob("*"):
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        count += 1
        if stat.S_ISLNK(info.st_mode) or not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
            raise GUARD.CandidateContractError("native output contains a link/nonregular artifact")
        if stat.S_ISREG(info.st_mode):
            size += info.st_size
        if count > 256 or size > 64 * 1024**2:
            raise GUARD.CandidateContractError("native output count/byte resource envelope")


def cli(command, *, timeout=30, watch_output=None, check=True):
    process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True)
    streams = {"stdout": bytearray(), "stderr": bytearray()}
    deadline, next_watch = time.monotonic() + timeout, 0.0
    try:
        with selectors.DefaultSelector() as selector:
            for name in streams:
                pipe = getattr(process, name)
                os.set_blocking(pipe.fileno(), False)
                selector.register(pipe, selectors.EVENT_READ, name)
            while selector.get_map():
                now = time.monotonic()
                if now > deadline:
                    raise NativeInfrastructure("trusted native transport timed out")
                if watch_output is not None and now >= next_watch:
                    bounded_output_tree(watch_output)
                    next_watch = now + .25
                for key, _ in selector.select(.1):
                    data = os.read(key.fileobj.fileno(), 65536)
                    if not data:
                        selector.unregister(key.fileobj)
                        continue
                    streams[key.data].extend(data)
                    if sum(len(value) for value in streams.values()) > 4 * 1024**2:
                        raise NativeInfrastructure("trusted native transport log envelope")
            process.wait(timeout=max(.1, deadline - time.monotonic()))
    finally:
        if process.poll() is None:
            process.kill()
        process.wait(timeout=5)
        process.stdout.close()
        process.stderr.close()
    result = subprocess.CompletedProcess(command, process.returncode,
                                       streams["stdout"].decode(errors="replace"),
                                       streams["stderr"].decode(errors="replace"))
    if check and result.returncode:
        raise NativeInfrastructure("trusted Docker/native command failed: " + result.stderr[-2000:] + result.stdout[-2000:])
    return result


def create_command(name, capsule, image=IMAGE):
    capsule = Path(capsule)
    command = ["docker", "create", "--name", name, "--label", "cowork.repair.task=31",
               '--label','cowork.native.nonce='+name.removeprefix('r3-t31-native-'),
               "--user", UID, "--cap-drop", "ALL", "--security-opt", "no-new-privileges:true",
               "--read-only", "--network", "none", "--cpus", "1", "--memory", "1g",
               "--memory-swap", "1g", "--pids-limit", "64",
               "--tmpfs", "/tmp:rw,nosuid,nodev,mode=1777,size=268435456",
               "--env", "HOME=/tmp", "--env", "OMP_NUM_THREADS=1", "--env", "OPENBLAS_NUM_THREADS=1",
               "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "QT_QPA_PLATFORM=offscreen",
               "--env", "LC_ALL=C.UTF-8", "--workdir", "/work",
               "--mount", "type=bind,src=" + str(capsule / "output") + ",dst=/work"]
    for filename in INPUTS:
        command += ["--mount", "type=bind,src=" + str(capsule / "input" / filename)
                    + ",dst=/work/" + filename + ",readonly"]
    for filename in SCRIPTS:
        command += ["--mount", "type=bind,src=" + str(capsule / "verifier" / filename)
                    + ",dst=/verifier/" + filename + ",readonly"]
    return command + ["--entrypoint", "/bin/sh", image, "-c", "sleep infinity"]


def assert_container(container, capsule):
    capsule = Path(capsule)
    host, config = container["HostConfig"], container["Config"]
    expected = {"/work": (capsule / "output", True)}
    expected.update({"/work/" + name: (capsule / "input" / name, False) for name in INPUTS})
    expected.update({"/verifier/" + name: (capsule / "verifier" / name, False) for name in SCRIPTS})
    mounts = {mount["Destination"]: mount for mount in container["Mounts"] if mount["Type"] == "bind"}
    valid = (config["User"] == UID and host["ReadonlyRootfs"] is True
             and host["NetworkMode"] == "none" and set(host.get("CapDrop") or []) == {"ALL"}
             and any(value.startswith("no-new-privileges") for value in host.get("SecurityOpt") or [])
             and host.get("PidsLimit") == 64 and host.get("Memory") == 1073741824
             and host.get("MemorySwap") == 1073741824 and host.get("NanoCpus") == 1000000000
             and set(mounts) == set(expected) and set(host.get("Tmpfs") or {}) == {"/tmp"})
    if not valid:
        raise NativeInfrastructure("actual Docker native capsule policy differs")
    for target, (source, writable) in expected.items():
        observed = mounts[target]
        if Path(observed["Source"]).resolve() != source.resolve() or observed["RW"] is not writable:
            raise NativeInfrastructure("native capsule mount authority differs: " + target)
    for mount in container["Mounts"]:
        if mount["Type"] != "bind" and mount["Destination"] != "/tmp":
            raise NativeInfrastructure("unapproved native capsule mount")
    return {"uid": UID, "read_only_rootfs": True, "cap_drop": ["ALL"], "no_new_privileges": True,
            "network_mode": "none", "pids_limit": 64, "mounts": container["Mounts"],
            "memory_mb": 1024, "cpus": 1}


class NativeRuntime:
    def __init__(self, task, authority):
        self.task, self.authority = Path(task), Path(authority)
        self.bundle = self.task / "tests/bundle"
        self.directory = self.authority / "native-runtime"
        self.directory.mkdir(parents=True, exist_ok=True)
        spec = importlib.util.spec_from_file_location('task31_exec_attestation',Path(__file__).with_name('exec_attestation.py'))
        self.exec_attestation = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.exec_attestation)

    def assert_healthy(self):
        for path in sorted(self.directory.glob('*.json')):
            row = json.loads(path.read_text())
            if (row.get('schema') != 'task31-native-capsule/v2' or row.get('closed') is not True
                or row.get('disposition') != 'verified_native_exit' or row.get('native_exit_code') != 0
                or type(row.get('cleanup_absence')) is not dict or row['cleanup_absence'].get('returncode') != 0
                or row['cleanup_absence'].get('stdout','').strip()):
                raise NativeInfrastructure('Task31 native capsule has no healthy terminal/cleanup receipt: '+str(path))
            execution = Path(row.get('exec_receipt',''))
            if (not execution.is_absolute() or execution.parent != self.directory/'exec-attestation'
                or execution.is_symlink() or not execution.is_file()):
                raise NativeInfrastructure('Task31 exact native ExecID receipt absent or foreign')
            attested = json.loads(execution.read_text())
            binding = attested.get('binding',{})
            if (attested.get('schema') != 'task31-daemon-attested-native-exec/v1'
                or attested.get('disposition') != 'verified_native_exit' or attested.get('native_exit_code') != 0
                or attested.get('attach_stream_complete') is not True or attested.get('exec_id') != row.get('exec_id')
                or binding.get('run_id') != row.get('run_id') or binding.get('container_id') != row.get('container_id')
                or binding.get('image_id') != IMAGE or binding.get('container_name') != 'r3-t31-native-'+row['run_id']
                or attested.get('argv') != ['/usr/bin/python3','-I','-B',*row['arguments']]):
                raise NativeInfrastructure('Task31 native capsule/ExecID binding differs')
            retained = Path(row.get('output',{}).get('retained_path',''))
            expected = self.directory/'outputs'/row['run_id']/row['output']['path']
            if (retained != expected or retained.is_symlink() or not retained.is_file()
                or retained.stat().st_nlink != 1 or sha(retained) != row['output'].get('sha256')
                or retained.stat().st_size != row['output'].get('bytes')):
                raise NativeInfrastructure('Task31 retained native output is missing/foreign/changed')

    def __call__(self, work, arguments):
        self.assert_healthy()
        work = Path(work)
        if arguments not in ([ "/verifier/native_verify.py" ], [ "/verifier/recalc_verify.py" ]):
            raise NativeInfrastructure("undeclared native verifier entrypoint")
        for name, expected in SOURCES.items():
            path = self.bundle / "private" / name
            if path.is_symlink() or not path.is_file() or sha(path) != expected:
                raise NativeInfrastructure("frozen scientific source binding differs: " + name)
        manifest = json.loads((self.bundle / "public/runtime_manifest.json").read_text())
        if manifest["image_id"] != IMAGE:
            raise NativeInfrastructure("frozen native image authority differs")
        for name in INPUTS:
            path = work / name
            if path.is_symlink() or not path.is_file() or path.stat().st_size >= 20_000_000:
                raise GUARD.CandidateContractError("missing/unsafe native input: " + name)
        GUARD.validate_fcstd(work / "bridge.FCStd")
        GUARD.validate_ods(work / "load_sheet.ods")
        run_id = uuid.uuid4().hex
        name = "r3-t31-native-" + run_id
        receipt = {"schema": "task31-native-capsule/v2", "run_id": run_id,
                   "transport_revision": REVISION,
                   "arguments": arguments, "original_scientific_sources": SOURCES,
                   "input_sha256": {name: sha(work / name) for name in INPUTS},
                   'disposition':'started','closed':None}
        receipt_path = self.directory/(run_id+'.json')
        receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
        cid = None
        def close():
            nonlocal cid
            if cid:
                checked = json.loads(cli(['docker','inspect',cid]).stdout)
                if (type(checked) is not list or len(checked) != 1 or checked[0].get('Id') != cid
                    or checked[0].get('Image') != IMAGE
                    or checked[0].get('Config',{}).get('Labels',{}).get('cowork.native.nonce') != run_id):
                    raise NativeInfrastructure('Task31 cleanup exact capsule identity differs')
                receipt['inspect_before_cleanup'] = checked[0]
                removed = cli(["docker", "rm", "--force", cid], check=False)
                receipt['cleanup_result'] = {'argv':['docker','rm','--force',cid],
                    'returncode':removed.returncode,'stdout':removed.stdout,'stderr':removed.stderr}
                if removed.returncode:
                    receipt["closed"] = False
                    raise NativeInfrastructure("owned native container cleanup failed")
                absent = cli(['docker','container','ls','--all','--no-trunc','--filter','id='+cid,'--format','{{.ID}}'],check=False)
                receipt['cleanup_absence'] = {'returncode':absent.returncode,'stdout':absent.stdout,'stderr':absent.stderr}
                if absent.returncode or absent.stdout.strip():
                    raise NativeInfrastructure('Task31 exact capsule cleanup absence is unproven')
                receipt["closed"] = True
                cid = None
        try:
            with tempfile.TemporaryDirectory(prefix="capsule-", dir=self.directory) as directory, close_before_directory_cleanup(close):
                capsule = Path(directory)
                for child in ("input", "output", "verifier"):
                    (capsule / child).mkdir()
                (capsule / "output").chmod(0o777)
                for filename in INPUTS:
                    shutil.copyfile(work / filename, capsule / "input" / filename)
                    (capsule / "input" / filename).chmod(0o444)
                    # Bind mount targets exist before Docker's nested readonly
                    # file mounts; their host placeholders are never consumed.
                    (capsule / "output" / filename).touch()
                for filename in SCRIPTS:
                    shutil.copyfile(self.bundle / "private" / filename, capsule / "verifier" / filename)
                    (capsule / "verifier" / filename).chmod(0o444)
                created = cli(create_command(name, capsule))
                receipt['create_argv'] = create_command(name,capsule)
                receipt['create_result'] = {'returncode':created.returncode,'stdout':created.stdout,'stderr':created.stderr}
                cid = created.stdout.strip()
                if not re.fullmatch(r"[0-9a-f]{64}", cid):
                    raise NativeInfrastructure("Docker did not return an exact owned container ID")
                cli(["docker", "start", cid])
                inspected = json.loads(cli(["docker", "inspect", cid]).stdout)[0]
                receipt["container_id"] = cid
                receipt["actual_image_id"] = inspected["Image"]
                if inspected["Image"] != IMAGE:
                    raise NativeInfrastructure("actual native container image differs")
                receipt["boundary"] = assert_container(inspected, capsule)
                receipt['inspect_before_exec'] = inspected
                executed = self.exec_attestation.execute(binding={'container_id':cid,'image_id':IMAGE,
                    'run_id':run_id,'container_name':name},argv=['/usr/bin/python3','-I','-B',*arguments],
                    user=UID,cwd='/work',environment={},memory=1073741824,cpus=1,
                    authority=self.directory/'exec-attestation',timeout=90,
                    observer=lambda:bounded_output_tree(capsule/'output'))
                receipt['exec_id'] = executed['exec_id']
                receipt['exec_receipt'] = executed['receipt']
                receipt['native_exit_code'] = executed['returncode']
                receipt['disposition'] = 'verified_native_exit'
                if executed['returncode']:
                    # Native scripts write a JSON candidate rejection at rc0;
                    # a failed native parser/Calc process is infrastructure.
                    raise NativeInfrastructure('Task31 native software failed with proved nonzero exec')
                result = subprocess.CompletedProcess(['/usr/bin/python3','-I','-B',*arguments],
                    executed['returncode'],executed['stdout'],executed['stderr'])
                cli(["docker", "pause", cid])
                receipt["all_processes_frozen_before_output"] = True
                bounded_output_tree(capsule / "output")
                relative = "verified.json" if arguments[0].endswith("/native_verify.py") else "recalc/load_sheet.ods"
                source = capsule / "output" / relative
                if (source.is_symlink() or not source.is_file()
                        or source.stat().st_size >= 20_000_000
                        or not source.resolve().is_relative_to((capsule / "output").resolve())):
                    raise NativeInfrastructure("trusted native output absent or unsafe")
                if relative.endswith(".ods"):
                    GUARD.validate_ods(source)
                else:
                    if not isinstance(json.loads(source.read_text()), dict):
                        raise NativeInfrastructure("native JSON output is not an object")
                target = work / relative
                if target.exists() or target.is_symlink():
                    raise NativeInfrastructure("native transport refuses an existing output target")
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(source, target)
                retained = self.directory/'outputs'/run_id/relative
                retained.parent.mkdir(parents=True,mode=0o700)
                shutil.copyfile(source,retained)
                retained.chmod(0o400)
                if sha(retained) != sha(target):
                    raise NativeInfrastructure('Retained native output differs from evaluator transport')
                receipt["output"] = {"path": relative, "sha256": sha(target),
                                     'retained_path':str(retained),'bytes':retained.stat().st_size}
                receipt["stdout_sha256"] = hashlib.sha256(result.stdout.encode()).hexdigest()
                receipt["stderr_sha256"] = hashlib.sha256(result.stderr.encode()).hexdigest()
                return result
        except Exception as error:
            receipt["error"] = type(error).__name__ + ": " + str(error)
            receipt['disposition'] = 'infrastructure'
            raise
        finally:
            try:
                close()
            finally:
                if receipt.get('closed') is not True:
                    receipt['disposition'] = 'infrastructure'
                receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")

