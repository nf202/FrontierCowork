"""Bounded private log capture for trusted launches of candidate processes."""
from __future__ import annotations

import math
import os
from pathlib import Path
import selectors
import signal
import stat
import subprocess
import time


class RegressionWorkerError(RuntimeError):
    """The launch, log capture, or process cleanup could not be trusted."""


def _write_all(descriptor: int, data: bytes) -> None:
    pending = memoryview(data)
    while pending:
        written = os.write(descriptor, pending)
        if written <= 0:
            raise OSError("private log write made no progress")
        pending = pending[written:]


def run_logged(argv, *, cwd, env, log: Path, timeout: float, preexec_fn,
               cleanup, limit_bytes: int = 12 * 1024 * 1024) -> dict:
    """Capture combined binary output without exposing an unbounded log file.

    The caller provides privilege dropping and UID-wide cleanup. This helper
    owns the process group and always attempts its cleanup before returning.
    Timeout and output capacity are reported separately from a completed exit.
    """
    started = time.monotonic()
    process = None
    selector = None
    descriptor = None
    timed_out = False
    capacity_exceeded = False
    failures = []
    try:
        if not isinstance(timeout, (int, float)) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be a positive finite number")
        if not isinstance(limit_bytes, int) or isinstance(limit_bytes, bool) or limit_bytes < 0:
            raise ValueError("limit_bytes must be a nonnegative integer")
        deadline = started + timeout
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NONBLOCK
        flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        descriptor = os.open(log, flags, 0o600)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise OSError("private log must be a regular file")
        os.fchmod(descriptor, 0o600)
        process = subprocess.Popen(
            argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0,
            start_new_session=True, preexec_fn=preexec_fn,
        )
        os.set_blocking(process.stdout.fileno(), False)
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        pipe_open = True
        total = 0
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                timed_out = True
                break
            exited = process.poll() is not None
            if not pipe_open and exited:
                break
            events = selector.select(0 if exited else min(0.1, remaining))
            # A descendant can retain the pipe after the main process exits.
            # Drain immediately available output, then clean up the group.
            if exited and not events:
                break
            for key, _ in events:
                try:
                    chunk = os.read(key.fd, 64 * 1024)
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    pipe_open = False
                    continue
                available = limit_bytes - total
                if len(chunk) > available:
                    capacity_exceeded = True
                    chunk = chunk[:available]
                if chunk:
                    _write_all(descriptor, chunk)
                    total += len(chunk)
                if capacity_exceeded:
                    break
            if capacity_exceeded:
                break
    except BaseException as exc:
        failures.append(("capture", exc))
    finally:
        if process is not None:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            except BaseException as exc:
                failures.append(("process group cleanup", exc))
            try:
                process.wait(timeout=2)
            except BaseException as exc:
                failures.append(("process wait", exc))
        try:
            cleanup()
        except BaseException as exc:
            failures.append(("UID cleanup", exc))
        if selector is not None:
            try:
                selector.close()
            except BaseException as exc:
                failures.append(("selector close", exc))
        if process is not None and process.stdout is not None:
            try:
                process.stdout.close()
            except BaseException as exc:
                failures.append(("pipe close", exc))
        if descriptor is not None:
            try:
                os.close(descriptor)
            except BaseException as exc:
                failures.append(("private log close", exc))
    if failures:
        # An interrupt must not skip later cleanup, but retains its normal
        # control-flow meaning once all teardown stages have been attempted.
        for _, exc in failures:
            if not isinstance(exc, Exception):
                raise exc
        message = "; ".join(f"{phase}: {exc}" for phase, exc in failures)
        raise RegressionWorkerError(message) from failures[0][1]
    return {
        "returncode": process.returncode,
        "timed_out": timed_out,
        "capacity_exceeded": capacity_exceeded,
        "seconds": round(time.monotonic() - started, 3),
    }
