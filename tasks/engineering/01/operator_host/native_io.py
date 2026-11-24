"""Private native I/O admission: fresh read-only copies and fixed output groups.

Never chmod candidate captures, source fixtures, authority directories or keys.
The only permission grant is a newly created empty native output directory.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import uuid

ADMISSION_IMAGE = "sha256:191f0d719d2fe1fadb91b9062dc8a21aa62dd8439bb8db4eea0da76454c24549"
FIXED_WORKERS = {(0, 0), (1000, 1000), (0, 1000)}


def remove_worker(name):
    """A timeout cannot publish files until its exact private worker is gone."""
    if not re.fullmatch(r"(?:task05-[0-9a-f]{32}|sf5-t01-stage-[0-9a-f]{16}|sf45-native-[0-9a-f]{12})", name):
        raise RuntimeError("Refusing cleanup of an unrecognized native worker")
    removed = subprocess.run(["docker", "rm", "-f", name], capture_output=True, text=True, timeout=30)
    if removed.returncode:
        absent = {"Error response from daemon: No such container: " + name,
                  "Error: No such container: " + name}
        if removed.stderr.strip() not in absent:
            raise RuntimeError("Native worker removal could not be confirmed before readback: " + removed.stderr[-1000:])
    return {"exact_container": name, "removed_or_already_absent": True}


def admission_program(worker_gid):
    if worker_gid not in {0, 1000}:
        raise RuntimeError("Unrecognized fixed native worker group")
    return (
        "import json,os,stat; p='/out'; "
        "fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW); "
        "before=os.fstat(fd); assert stat.S_ISDIR(before.st_mode); assert not os.listdir(fd); "
        "os.fchown(fd,-1," + str(worker_gid) + "); os.fchmod(fd,0o2770); "
        "after=os.fstat(fd); assert after.st_uid==before.st_uid and after.st_gid==" + str(worker_gid) + " and stat.S_IMODE(after.st_mode)==0o2770; "
        "print(json.dumps({'schema':'native-output-admission-v1','owner_uid_preserved':True,"
        "'worker_gid':" + str(worker_gid) + ",'directory_mode':'2770','other_users_denied':True})); os.close(fd)"
    )


def prepare_output(output, worker):
    if tuple(worker) not in FIXED_WORKERS:
        raise RuntimeError("Native output worker is not a fixed approved identity")
    output = Path(output)
    if output.is_symlink() or not output.is_dir() or any(output.iterdir()):
        raise RuntimeError("Output admission requires a new empty real directory")
    name = "native-output-grant-" + uuid.uuid4().hex[:12]
    argv = ["docker", "run", "--rm", "--pull=never", "--name", name, "--platform=linux/arm64",
            "--network=none", "--read-only", "--user=0:0", "--cap-drop=ALL",
            "--cap-add=CHOWN", "--cap-add=FOWNER", "--cap-add=FSETID",
            "--security-opt=no-new-privileges", "--cpus=.25", "--memory=64m", "--pids-limit=32",
            "--workdir=/", "--mount", "type=bind,src=" + str(output.resolve()) + ",dst=/out",
            "--entrypoint=python3", ADMISSION_IMAGE, "-I", "-c", admission_program(worker[1])]
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=45)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
        raise RuntimeError("Native output admission timed out")
    if result.returncode:
        raise RuntimeError("Native output admission failed: " + result.stderr[-1500:])
    receipt = json.loads(result.stdout)
    if receipt.get("worker_gid") != worker[1] or receipt.get("directory_mode") != "2770":
        raise RuntimeError("Unexpected native output admission receipt")
    return {"argv": argv, "worker_uid": worker[0], "receipt": receipt}


def stage_inputs(source, parent):
    """Make an independent 0444/0555 RO-only mount, preserving original modes."""
    source, parent = Path(source), Path(parent)
    info = source.lstat()
    if not (stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode)):
        raise ValueError("Native input root is linked/special")
    destination = Path(tempfile.mkdtemp(prefix="readonly-native-input-", dir=parent))
    files, directories, total = {}, [destination], 0

    def copy_file(path, target):
        nonlocal total
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as reader:
            before = os.fstat(reader.fileno())
            if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
                raise ValueError("Linked/special native input rejected")
            digest, size = hashlib.sha256(), 0
            with target.open("xb") as writer:
                while True:
                    block = reader.read(65536)
                    if not block:
                        break
                    size += len(block)
                    total += len(block)
                    if total > 402653184:
                        raise RuntimeError("Native input admission infrastructure capacity exceeded")
                    digest.update(block)
                    writer.write(block)
            after = os.fstat(reader.fileno())
            if ((before.st_ino, before.st_dev, before.st_size, before.st_mtime_ns) !=
                (after.st_ino, after.st_dev, after.st_size, after.st_mtime_ns) or size != before.st_size):
                raise RuntimeError("Private input changed during admission")
        target.chmod(0o444)
        files[target.relative_to(destination).as_posix()] = digest.hexdigest()
        if len(files) > 20000:
            raise RuntimeError("Native input admission infrastructure entry capacity exceeded")

    def tree(path, target):
        for item in sorted(os.scandir(path), key=lambda entry: entry.name):
            mode, child = item.stat(follow_symlinks=False).st_mode, target / item.name
            if stat.S_ISDIR(mode):
                child.mkdir()
                directories.append(child)
                tree(Path(item.path), child)
            elif stat.S_ISREG(mode):
                copy_file(Path(item.path), child)
            else:
                raise ValueError("Linked/special native input rejected")

    if stat.S_ISDIR(info.st_mode):
        tree(source, destination)
        admitted = destination
    else:
        admitted = destination / source.name
        copy_file(source, admitted)
    for directory in reversed(directories):
        directory.chmod(0o555)
    return admitted, {"schema": "readonly-native-input-admission-v1",
                      "regular_files_sha256": files, "total_bytes": total,
                      "file_mode": "0444", "directory_mode": "0555",
                      "source_bytes_and_modes_unchanged": True,
                      "execute_and_setid_bits_removed": True}


def readback_program():
    """Only controlled native output is traversed; no symlink is followed."""
    return """import json,os,stat
flags=os.O_RDONLY|os.O_NOFOLLOW
root=os.open('/out',flags|os.O_DIRECTORY)
count=0;size=0
def walk(fd):
 global count,size
 for name in os.listdir(fd):
  info=os.stat(name,dir_fd=fd,follow_symlinks=False)
  if stat.S_ISDIR(info.st_mode):
   child=os.open(name,flags|os.O_DIRECTORY,dir_fd=fd)
   try:walk(child);os.fchmod(child,0o755)
   finally:os.close(child)
  elif stat.S_ISREG(info.st_mode) and info.st_nlink==1:
   child=os.open(name,flags,dir_fd=fd)
   try:
    current=os.fstat(child)
    if not stat.S_ISREG(current.st_mode) or current.st_nlink!=1:raise ValueError('Changed output inode')
    count+=1;size+=current.st_size
    if count>20000 or size>1073741824:raise ValueError('Native output infrastructure capacity exceeded')
    os.fchmod(child,0o644)
   finally:os.close(child)
  else:raise ValueError('Linked/special native output rejected')
walk(root);os.fchmod(root,0o2770);os.close(root)
print(json.dumps({'ordinary_files':count,'total_bytes':size,'nofollow':True,'files_mode':'0644','directories_mode':'0755'}))
"""


def readable_output(output):
    """Host reads generated 0600 data only after the fixed worker has exited."""
    output = Path(output)
    if output.is_symlink() or not output.is_dir():
        raise RuntimeError("Native output readback requires its exact real directory")
    name = "native-output-readback-" + uuid.uuid4().hex[:12]
    argv = ["docker", "run", "--rm", "--pull=never", "--name", name, "--platform=linux/arm64",
            "--network=none", "--read-only", "--user=0:0", "--cap-drop=ALL",
            "--cap-add=DAC_OVERRIDE", "--cap-add=FOWNER", "--cap-add=FSETID",
            "--security-opt=no-new-privileges", "--cpus=.25", "--memory=64m", "--pids-limit=32",
            "--workdir=/", "--mount", "type=bind,src=" + str(output.resolve()) + ",dst=/out",
            "--entrypoint=python3", ADMISSION_IMAGE, "-I", "-c", readback_program()]
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=45)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
        raise RuntimeError("Native output readback timed out")
    if result.returncode:
        raise RuntimeError("Native output readback failed: " + result.stderr[-1500:])
    return {"argv": argv, "receipt": json.loads(result.stdout)}
