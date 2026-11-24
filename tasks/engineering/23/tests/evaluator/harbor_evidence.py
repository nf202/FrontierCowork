"""Publish bounded evaluator evidence after the caller has completed UID cleanup."""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import time

from native_evidence import GROUP_FILE, PROOF_FILES, ROOT_FILES

TOTAL_BYTES = 256 * 1024 * 1024
MAX_MEMBERS = 1024
ORDINARY_BYTES = 12 * 1024 * 1024
PROOF_BYTES = 32 * 1024 * 1024
SUBMITTED_BYTES = 1024 * 1024
MANIFEST_BYTES = 1024 * 1024
CHUNK_BYTES = 64 * 1024
RUN_NAME = re.compile(r"capture26-evaluation-[a-z0-9_]{8}\Z")
CAMPAIGNS = frozenset({"api1-w32-max32-source", "api2-w32-max32-source",
                       "api2-w64-max47-source", "api2-w64-max47-synth"})
NATIVE_DIRS = CAMPAIGNS | {"probe-native"}
PROOF_DIRS = frozenset({"probe-native", "api2-w64-max47-synth"})
SUBMITTED = frozenset({"rtl/capture_bridge.sv", "host/decode_capture.py",
                       "tests/regression.py", "release.md"})
RUN_FILES = frozenset({"probe.sv", "probe.jsonl", "trusted-isolation-canary",
                       "submitted-regression.log", "regression_semantics.json", "release_evidence.json",
                       *(name + ".jsonl" for name in CAMPAIGNS)})


class HarborEvidenceError(RuntimeError):
    """Incomplete or unsafe export; no evaluation or reward may be published."""


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid,
            info.st_gid, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _limit(parts, directory):
    """Return a leaf limit only for the evaluator's fixed work-tree shape."""
    if len(parts) == 1 and directory and RUN_NAME.fullmatch(parts[0]):
        return 0
    tail = parts[1:]
    if directory:
        if tail in (("submitted",), ("submitted", "rtl"), ("submitted", "host"),
                    ("submitted", "tests")) or len(tail) == 1 and tail[0] in NATIVE_DIRS:
            return 0
        if len(tail) in (2, 3) and tail[0] in PROOF_DIRS and tail[1] == "proof" and (
                len(tail) == 2 or tail[2] == "parts"):
            return 0
    elif len(tail) == 1 and (tail[0] in RUN_FILES or re.fullmatch(r"semantic-0(?:[0-8][0-9]|9[01])\.log", tail[0])):
        return ORDINARY_BYTES
    elif tail and tail[0] == "submitted" and "/".join(tail[1:]) in SUBMITTED:
        return SUBMITTED_BYTES
    elif len(tail) == 2 and tail[0] in NATIVE_DIRS and tail[1] in ROOT_FILES | {"worker.log"}:
        return ORDINARY_BYTES
    elif len(tail) == 3 and tail[0] in PROOF_DIRS and tail[1] == "proof" and tail[2] in PROOF_FILES:
        return PROOF_BYTES
    elif (len(tail) == 4 and tail[0] in PROOF_DIRS and tail[1:3] == ("proof", "parts")
          and GROUP_FILE.fullmatch(tail[3])):
        return PROOF_BYTES
    raise HarborEvidenceError("unexpected evaluator evidence path: " + "/".join(parts))


def export_harbor_evidence(work: Path, destination: Path, *, timeout=30.0) -> dict:
    """Copy one run through stable no-follow handles, then publish its manifest.

    The caller must have reaped the evaluator and killed every candidate UID
    process. The source is the caller's actual scratch/work, never a report path.
    A missing work directory returns unavailable diagnostics without publishing.
    Existing destination evidence is never replaced. The aggregate byte/member
    limits include the generated manifest; no submitted executable is run here.
    """
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or not 0 < timeout <= 30:
        raise HarborEvidenceError("evidence export timeout must be in (0, 30] seconds")
    deadline = time.monotonic() + timeout
    work, destination = Path(work), Path(destination)
    stage = None
    source_fd = parent_fd = None
    files = {}
    total = 0
    members = 2  # The generated manifest and copied work directory.

    def active():
        if time.monotonic() >= deadline:
            raise HarborEvidenceError("Harbor evidence export deadline exceeded")

    def directory(path, *, parent=None, device=None):
        active()
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                             dir_fd=parent)
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISDIR(info.st_mode) or device is not None and info.st_dev != device:
                raise HarborEvidenceError("evidence directory type or device changed")
            return descriptor
        except BaseException:
            os.close(descriptor)
            raise

    def names(descriptor):
        nonlocal members
        result = []
        with os.scandir(descriptor) as entries:
            for entry in entries:
                active()
                members += 1
                if members > MAX_MEMBERS:
                    raise HarborEvidenceError("Harbor evidence member capacity exceeded")
                result.append(entry.name)
        return sorted(result)

    def leaf(parent, name, target, relative, cap, declared):
        nonlocal total
        descriptor = None
        try:
            active()
            if not stat.S_ISREG(declared.st_mode) or declared.st_nlink != 1 or declared.st_dev != source_device:
                raise HarborEvidenceError("evidence is not a single-link regular file: " + relative)
            descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                                 dir_fd=parent)
            before = os.fstat(descriptor)
            if _identity(before) != _identity(declared):
                raise HarborEvidenceError("evidence changed before copy: " + relative)
            if before.st_size < 0 or before.st_size > cap or total + before.st_size > TOTAL_BYTES:
                raise HarborEvidenceError("Harbor evidence byte capacity exceeded: " + relative)
            digest, copied = hashlib.sha256(), 0
            with target.open("xb") as output:
                os.fchmod(output.fileno(), 0o600)
                while True:
                    active()
                    chunk = os.read(descriptor, min(CHUNK_BYTES, cap - copied + 1))
                    if not chunk:
                        break
                    copied += len(chunk)
                    total += len(chunk)
                    if copied > cap or copied > before.st_size or total > TOTAL_BYTES:
                        raise HarborEvidenceError("Harbor evidence grew past byte capacity: " + relative)
                    digest.update(chunk)
                    output.write(chunk)
            active()
            after = os.fstat(descriptor)
            named = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if copied != before.st_size or _identity(before) != _identity(after) or _identity(after) != _identity(named):
                raise HarborEvidenceError("evidence changed during copy: " + relative)
            files[relative] = {"sha256": digest.hexdigest(), "bytes": copied}
        finally:
            if descriptor is not None:
                os.close(descriptor)

    def walk(descriptor, target, parts):
        before = os.fstat(descriptor)
        for name in names(descriptor):
            active()
            child_parts = (*parts, name)
            declared = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
            is_directory = stat.S_ISDIR(declared.st_mode)
            cap = _limit(child_parts, is_directory)
            if is_directory:
                child = directory(name, parent=descriptor, device=source_device)
                try:
                    if _identity(declared) != _identity(os.fstat(child)):
                        raise HarborEvidenceError("evidence directory changed before copy")
                    (target / name).mkdir(mode=0o700)
                    walk(child, target / name, child_parts)
                    if _identity(declared) != _identity(os.stat(name, dir_fd=descriptor, follow_symlinks=False)):
                        raise HarborEvidenceError("evidence directory changed during copy")
                finally:
                    os.close(child)
            else:
                leaf(descriptor, name, target / name, "work/" + "/".join(child_parts), cap, declared)
        if _identity(before) != _identity(os.fstat(descriptor)):
            raise HarborEvidenceError("evidence directory changed during enumeration")

    try:
        active()
        try:
            source_fd = directory(work)
        except FileNotFoundError:
            return {"status": "unavailable", "reason": "evaluator work directory is absent"}
        source_info = os.fstat(source_fd)
        source_device = source_info.st_dev
        runs = names(source_fd)
        if len(runs) != 1 or not RUN_NAME.fullmatch(runs[0]):
            raise HarborEvidenceError("evidence must contain exactly one evaluator run")
        parent_fd = directory(destination.parent)
        try:
            os.stat(destination.name, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise HarborEvidenceError("evidence destination already exists")
        if members > MAX_MEMBERS:
            raise HarborEvidenceError("Harbor evidence member capacity exceeded")
        stage = Path(tempfile.mkdtemp(prefix=".capture26-evidence-stage-", dir=destination.parent))
        stage.chmod(0o700)
        (stage / "work").mkdir(mode=0o700)
        # walk accounts for the same root entries, so undo the root preflight.
        members -= len(runs)
        walk(source_fd, stage / "work", ())
        if _identity(source_info) != _identity(os.stat(work, follow_symlinks=False)):
            raise HarborEvidenceError("evaluator work path changed during export")
        manifest = {"schema": 1, "task_id": "26", "status": "completed", "files": files,
                    "bytes": total, "file_count": len(files), "member_count": members}
        content = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode("utf-8")
        if len(content) > MANIFEST_BYTES or total + len(content) > TOTAL_BYTES:
            raise HarborEvidenceError("Harbor evidence manifest exceeds byte capacity")
        active()
        with (stage / "manifest.json").open("xb") as output:
            os.fchmod(output.fileno(), 0o600)
            output.write(content)
        active()
        # Root-only parent and UID quiescence are prerequisites; refuse stale
        # destinations again immediately before the atomic directory rename.
        try:
            os.stat(destination.name, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise HarborEvidenceError("evidence destination appeared during export")
        os.rename(stage.name, destination.name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
        stage = None
        active()
        return {"status": "completed", "manifest": "evidence/manifest.json",
                "manifest_sha256": hashlib.sha256(content).hexdigest(),
                "bytes": total + len(content), "file_count": len(files) + 1,
                "member_count": members, "evidence_dir": "evidence/work/" + runs[0]}
    except HarborEvidenceError:
        raise
    except (OSError, ValueError, OverflowError, TypeError) as error:
        raise HarborEvidenceError("Harbor evidence export failed: " + str(error)) from error
    finally:
        if source_fd is not None:
            os.close(source_fd)
        if parent_fd is not None:
            os.close(parent_fd)
        if stage is not None:
            shutil.rmtree(stage)
