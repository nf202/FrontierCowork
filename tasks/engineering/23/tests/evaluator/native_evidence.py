"""Bounded export of native evidence after the caller proves UID quiescence.

The caller owns the output root's parent and a private destination. This module
does not run or terminate processes, interpret proof outcomes, or require a
complete proof tree: failed stages may leave a safe partial diagnostic tree.
Only a fully successful copy returns a completed export manifest.
"""
from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path
import re
import secrets
import stat
import time


ROOT_FILES = frozenset({
    "build.ys", "source.il", "normalized.il", "model.cc", "normalized.v",
    "yosys.log", "compile.log", "simulate.log", "proof.log", "native.json",
    "stage_metrics.json", "rows.jsonl", "capture.jsonl",
})
PROOF_FILES = frozenset({
    "preservation.json", "preservation_prepare.ys", "boundary_prepare.log",
    "boundary_before.json", "boundary_after.json", "boundary.il",
    "boundary_miter.json", "boundary_miter_checked.json", "boundary_validation.json",
    "partition_manifest.json", "partition_miter.json", "partition_receipts.json",
    "partition_batch.ys", "partition_batch.log", "active_partition_cone.json",
})
GROUP_FILE = re.compile(r"task26_group_[0-9]{4}\.(?:sat\.log|stat\.log|counterexample\.json)\Z")
ORDINARY_BYTES = 8 * 1024 * 1024
PROOF_BYTES = 96 * 1024 * 1024
PROOF_FILE_BYTES = 32 * 1024 * 1024
WORKER_LOG_BYTES = 12 * 1024 * 1024
TOTAL_BYTES = 128 * 1024 * 1024
MAX_PROOF_FILES = 256
CHUNK_BYTES = 64 * 1024


class NativeEvidenceError(RuntimeError):
    """Unsafe, incomplete or over-capacity readback: never a candidate score."""


def _check_deadline(deadline: float) -> None:
    if time.monotonic() >= deadline:
        raise NativeEvidenceError("native evidence export deadline exceeded")


def _identity(info: os.stat_result) -> tuple:
    # atime may legitimately change during our own reads. ctime catches mode,
    # link and in-place data changes even when the source resets its mtime.
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_uid,
            info.st_gid, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _directory(path, *, parent_fd=None, device=None) -> int:
    descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                         dir_fd=parent_fd)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISDIR(info.st_mode) or (device is not None and info.st_dev != device):
            raise NativeEvidenceError("native evidence directory type/device changed")
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def _names(descriptor: int, maximum: int, deadline: float) -> list[str]:
    names = []
    # Do not build an unbounded list before enforcing the enumeration limit.
    with os.scandir(descriptor) as entries:
        for entry in entries:
            _check_deadline(deadline)
            if len(names) >= maximum:
                raise NativeEvidenceError("native evidence directory member capacity exceeded")
            names.append(entry.name)
    return sorted(names)


def export_native_evidence(output: Path, destination: Path, *, proof: bool,
                           deadline: float, worker_log: Path) -> dict:
    """Copy the exact permitted tree and hash bytes from stable open handles.

    UID-wide cleanup MUST have completed before calling this function. Existing
    destination files are never overwritten. Safe copied diagnostics may remain
    on error, but the function returns no manifest until the whole tree succeeds.
    The existing supervisor log must be destination/worker.log; it is validated
    and hashed in place and counts toward the full-call retention envelope.
    """
    source_fd = destination_fd = None
    result = {"status": "completed", "files": {}, "bytes": 0, "file_count": 0,
              "ordinary_bytes": 0, "proof_bytes": 0, "proof_file_count": 0,
              "worker_log_bytes": 0}

    def account(size: int, category: str) -> None:
        bucket = {"ordinary": ("ordinary_bytes", ORDINARY_BYTES),
                  "proof": ("proof_bytes", PROOF_BYTES),
                  "worker": ("worker_log_bytes", WORKER_LOG_BYTES)}[category]
        key, limit = bucket
        if result[key] + size > limit or result["bytes"] + size > TOTAL_BYTES:
            raise NativeEvidenceError("native evidence copied-evidence capacity exceeded: " + category)
        result[key] += size
        result["bytes"] += size

    def copy_leaf(parent: int, name: str, target_parent: int, relative: str,
                  category: str, *, copy=True) -> None:
        _check_deadline(deadline)
        if category == "proof":
            if result["proof_file_count"] >= MAX_PROOF_FILES:
                raise NativeEvidenceError("native evidence proof file capacity exceeded")
            result["proof_file_count"] += 1
        cap = {"ordinary": ORDINARY_BYTES, "proof": PROOF_FILE_BYTES,
               "worker": WORKER_LOG_BYTES}[category]
        descriptor = target = None
        temporary_name = None
        try:
            declared = os.stat(name, dir_fd=parent, follow_symlinks=False)
            expected_device = destination_device if category == "worker" else source_device
            if (not stat.S_ISREG(declared.st_mode) or declared.st_nlink != 1 or
                    declared.st_dev != expected_device):
                raise NativeEvidenceError("native evidence is not a single-link regular file: " + relative)
            # NONBLOCK prevents a file-to-FIFO substitution from hanging before
            # fstat can reject it. Never follow even a final-component symlink.
            descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK,
                                 dir_fd=parent)
            before = os.fstat(descriptor)
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or
                    before.st_dev != expected_device or _identity(declared) != _identity(before) or
                    (category == "worker" and before.st_uid != os.geteuid())):
                raise NativeEvidenceError("native evidence is not a stable single-link regular file: " + relative)
            if before.st_size < 0 or before.st_size > cap:
                raise NativeEvidenceError("native evidence leaf capacity exceeded: " + relative)
            # Preflight declared size, without counting it twice. Actual streamed
            # bytes are charged below, so dishonest/stale stat sizes do not help.
            bucket = result[{"ordinary": "ordinary_bytes", "proof": "proof_bytes",
                             "worker": "worker_log_bytes"}[category]]
            bucket_cap = {"ordinary": ORDINARY_BYTES, "proof": PROOF_BYTES,
                          "worker": WORKER_LOG_BYTES}[category]
            if bucket + before.st_size > bucket_cap or result["bytes"] + before.st_size > TOTAL_BYTES:
                raise NativeEvidenceError("native evidence copied-evidence capacity exceeded: " + category)
            if copy:
                # An exclusive private suffix file is never a published leaf.
                # link+unlink later publishes without overwriting an existing
                # destination, unlike rename/replace's overwrite semantics.
                temporary_name = ".native-copy-" + secrets.token_hex(12)
                target = os.open(temporary_name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                                 0o600, dir_fd=target_parent)
                os.fchmod(target, 0o600)
            digest, copied = hashlib.sha256(), 0
            while True:
                _check_deadline(deadline)
                chunk = os.read(descriptor, min(CHUNK_BYTES, cap - copied + 1))
                if not chunk:
                    break
                copied += len(chunk)
                if copied > cap or copied > before.st_size:
                    raise NativeEvidenceError("native evidence grew during copy: " + relative)
                account(len(chunk), category)
                digest.update(chunk)
                if copy:
                    pending = memoryview(chunk)
                    while pending:
                        _check_deadline(deadline)
                        written = os.write(target, pending)
                        if written <= 0:
                            raise NativeEvidenceError("native evidence short write: " + relative)
                        pending = pending[written:]
            _check_deadline(deadline)
            after = os.fstat(descriptor)
            named = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if (copied != before.st_size or _identity(before) != _identity(after) or
                    _identity(after) != _identity(named)):
                raise NativeEvidenceError("native evidence changed during copy: " + relative)
            if copy:
                os.link(temporary_name, name, src_dir_fd=target_parent,
                        dst_dir_fd=target_parent, follow_symlinks=False)
                os.unlink(temporary_name, dir_fd=target_parent)
                temporary_name = None
            result["files"][relative] = {"sha256": digest.hexdigest(), "bytes": copied}
            result["file_count"] += 1
        finally:
            if descriptor is not None:
                os.close(descriptor)
            if target is not None:
                os.close(target)
            if temporary_name is not None and target is not None:
                os.unlink(temporary_name, dir_fd=target_parent)

    def copy_directory(parent: int, name: str, target_parent: int, level: str) -> None:
        child = target = None
        try:
            _check_deadline(deadline)
            child = _directory(name, parent_fd=parent, device=source_device)
            before = os.fstat(child)
            os.mkdir(name, 0o700, dir_fd=target_parent)
            target = _directory(name, parent_fd=target_parent, device=destination_device)
            os.fchmod(target, 0o700)
            maximum = len(PROOF_FILES) + 1 if level == "proof" else MAX_PROOF_FILES
            for leaf in _names(child, maximum, deadline):
                if level == "proof" and leaf == "parts":
                    copy_directory(child, leaf, target, "parts")
                elif ((level == "proof" and leaf in PROOF_FILES) or
                      (level == "parts" and GROUP_FILE.fullmatch(leaf))):
                    relative = "proof/" + ("parts/" if level == "parts" else "") + leaf
                    copy_leaf(child, leaf, target, relative, "proof")
                else:
                    raise NativeEvidenceError("unknown native proof evidence entry: " + leaf)
            if (_identity(before) != _identity(os.fstat(child)) or
                    _identity(before) != _identity(os.stat(name, dir_fd=parent, follow_symlinks=False))):
                raise NativeEvidenceError("native evidence directory changed during copy")
        finally:
            if child is not None:
                os.close(child)
            if target is not None:
                os.close(target)

    try:
        if type(proof) is not bool:
            raise NativeEvidenceError("native evidence proof mode must be boolean")
        if isinstance(deadline, bool) or not math.isfinite(deadline):
            raise NativeEvidenceError("native evidence export requires a finite deadline")
        _check_deadline(deadline)
        if os.path.abspath(worker_log) != os.path.join(os.path.abspath(destination), "worker.log"):
            raise NativeEvidenceError("worker log is not destination/worker.log")
        source_fd = _directory(output)
        destination_fd = _directory(destination)
        source_info, destination_info = os.fstat(source_fd), os.fstat(destination_fd)
        source_device, destination_device = source_info.st_dev, destination_info.st_dev
        if ((source_device, source_info.st_ino) == (destination_device, destination_info.st_ino) or
                destination_info.st_uid != os.geteuid() or stat.S_IMODE(destination_info.st_mode) & 0o077):
            raise NativeEvidenceError("native evidence destination is not a private owned directory")
        copy_leaf(destination_fd, "worker.log", destination_fd, "worker.log", "worker", copy=False)
        for name in _names(source_fd, len(ROOT_FILES) + 1, deadline):
            if name in ROOT_FILES:
                copy_leaf(source_fd, name, destination_fd, name, "ordinary")
            elif name == "proof" and proof:
                copy_directory(source_fd, name, destination_fd, "proof")
            else:
                raise NativeEvidenceError("unknown native evidence entry: " + name)
        if (_identity(source_info) != _identity(os.fstat(source_fd)) or
                _identity(source_info) != _identity(os.stat(output, follow_symlinks=False))):
            raise NativeEvidenceError("native evidence root changed during copy")
        _check_deadline(deadline)
        return result
    except NativeEvidenceError:
        raise
    except (OSError, ValueError, OverflowError, TypeError) as exc:
        raise NativeEvidenceError("native evidence export failed: " + str(exc)) from exc
    finally:
        if source_fd is not None:
            os.close(source_fd)
        if destination_fd is not None:
            os.close(destination_fd)
