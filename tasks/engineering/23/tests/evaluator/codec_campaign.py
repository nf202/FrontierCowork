"""Independent CaptureLink host-codec contract campaign (trusted evaluator).

Run inside a dedicated network-disabled Linux grading container, as root, with
no unrelated uid 65534 workers. Every case kills all remaining uid 65534 processes
before readback, including escaped sessions. Candidate Python runs as nobody
with bounded resources; expected records never enter its working directory.
This module deliberately imports no candidate/test code.

RLIMIT_AS bounds virtual address space at 1 GiB, including interpreter/emulation
reservations; the dedicated container separately retains its 1 GiB physical
memory cgroup limit. A trusted script must start successfully under the exact
codec launch configuration before any submitted codec is invoked.
RLIMIT_NPROC is inherited unchanged: it accounts by real UID and can include
other containers. The actual task-local cgroup pids.max must be exactly 128.
"""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import resource
import selectors
import shutil
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time
from typing import Any


TIMEOUT_SECONDS = 5.0
CAMPAIGN_SECONDS = 90.0
# Match the established native Python virtual-address allowance. A lower bound
# can fail the interpreter/emulator before candidate entry; this does not raise
# the independently enforced 1 GiB container physical/aggregate memory limit.
MEMORY_BYTES = 1024 * 1024 * 1024
FILE_BYTES = 2 * 1024 * 1024
STREAM_BYTES = 64 * 1024
MAX_CODEC_BYTES = 2 * 1024 * 1024
TASK_PID_LIMIT = 128
_TASK_PID_PATHS = ("/sys/fs/cgroup/pids.max", "/sys/fs/cgroup/pids/pids.max")
SENTINEL = b"PREVIOUS OUTPUT MUST SURVIVE\n\x00\xffcapture-link\n"
STALE_BYTES = b'{"schema":999,"records":["unfinished stale temp"]'
_STARTUP_SCRIPT = '''import argparse
import json
import os
from pathlib import Path
import resource
import sys
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("--input", required=True)
parser.add_argument("--output", required=True)
parser.add_argument("--width", type=int, required=True)
args = parser.parse_args()
if json.loads(Path(args.input).read_text(encoding="utf-8")) != {"startup": "codec-python-v1"}:
    raise RuntimeError("trusted startup input mismatch")
for pid_path in ("/sys/fs/cgroup/pids.max", "/sys/fs/cgroup/pids/pids.max"):
    try:
        pid_limit = Path(pid_path).read_text(encoding="ascii").strip()
    except FileNotFoundError:
        continue
    if pid_limit != "128":
        raise RuntimeError("task-local pids.max is not 128")
    pid_boundary = {"path": pid_path, "max": 128}
    break
else:
    raise RuntimeError("task-local cgroup PID limit is unavailable")
receipt = {
    "startup": "codec-python-v1", "width": args.width,
    "uid": os.getuid(), "euid": os.geteuid(),
    "gid": os.getgid(), "egid": os.getegid(), "groups": os.getgroups(),
    "resuid": list(os.getresuid()), "resgid": list(os.getresgid()),
    "no_new_privs": next(line.split(":", 1)[1].strip() for line in
                         Path("/proc/self/status").read_text().splitlines() if line.startswith("NoNewPrivs:")),
    "isolated": sys.flags.isolated, "cwd": str(Path.cwd()),
    "task_pid_boundary": pid_boundary,
    "environment": {key: os.environ.get(key) for key in
                    ("PATH", "LANG", "LC_ALL", "HOME", "TMPDIR", "PYTHONHASHSEED")},
    "limits": {name: list(resource.getrlimit(getattr(resource, name))) for name in
               ("RLIMIT_AS", "RLIMIT_CPU", "RLIMIT_FSIZE", "RLIMIT_CORE", "RLIMIT_NOFILE", "RLIMIT_NPROC")}
}
output = Path(args.output)
fd, temporary = tempfile.mkstemp(prefix=".codec-startup-", dir=output.parent)
with os.fdopen(fd, "wb") as stream:
    stream.write((json.dumps(receipt, sort_keys=True) + "\\n").encode("utf-8"))
os.replace(temporary, output)
'''


def _jsonl(rows: list[Any]) -> bytes:
    return b"".join((json.dumps(row, separators=(",", ":")) + "\n").encode("utf-8")
                    for row in rows)


def _reset(epoch: int) -> dict[str, Any]:
    return {"kind": "reset", "epoch": epoch}


def _beat(data: int = 0x030201, keep: int = 7, last: int = 1,
          status: int = 0, seq: int = 8, channel: int = 4,
          epoch: int = 1, checksum: int = 6) -> dict[str, Any]:
    return {"kind": "beat", "data": data, "keep": keep, "last": last,
            "status": status, "seq": seq, "channel": channel,
            "epoch": epoch, "sum": checksum}


def _packet(payload: bytes, width: int, seq: int = 8, channel: int = 4,
            epoch: int = 1) -> list[dict[str, Any]]:
    lanes = width // 8
    checksum = sum(payload) % 65536
    return [_beat(int.from_bytes(payload[offset:offset + lanes], "little"),
                  (1 << len(payload[offset:offset + lanes])) - 1,
                  int(offset + lanes >= len(payload)), 0, seq, channel,
                  epoch, checksum)
            for offset in range(0, len(payload), lanes)]


def _record(index: int, payload: bytes = b"", seq: int = 8,
            channel: int = 4, epoch: int = 1, status: int = 0) -> dict[str, Any]:
    return {"index": index, "epoch": epoch, "seq": seq, "channel": channel,
            "status": status, "payload_hex": payload.hex(),
            "sum": sum(payload) % 65536 if status == 0 else 0}


def _expected(records: list[dict[str, Any]], epoch: int = 1) -> dict[str, Any]:
    return {"schema": 2, "records": records, "last_epoch": epoch}


def _cases() -> list[dict[str, Any]]:
    """Construct inputs and expected records separately, without a decoder oracle."""
    cases: list[dict[str, Any]] = []

    def valid(name: str, rows: list[Any] | bytes, records: list[dict[str, Any]],
              width: int = 32, epoch: int = 1) -> None:
        cases.append({"name": name, "input_bytes": rows if isinstance(rows, bytes)
                      else _jsonl(rows), "width": width,
                      "expected": _expected(records, epoch)})

    def invalid(name: str, rows: list[Any] | bytes, width: int = 32) -> None:
        cases.append({"name": name, "input_bytes": rows if isinstance(rows, bytes)
                      else _jsonl(rows), "width": width, "expected": None})

    for width in (32, 64):
        lanes = width // 8
        suffix = str(width)
        payloads = [b"\x00", b"\x01\x02\x03", bytes(range(lanes)),
                    bytes(range(1, 3 * lanes + 2)), b"\xff" * lanes,
                    bytes(range(48)), b"\xff" * 258]
        rows: list[Any] = [_reset(1)]
        records = []
        for i, payload in enumerate(payloads):
            seq = (254 + i) % 256
            channel = 255 if i % 2 else 0
            rows.extend(_packet(payload, width, seq, channel))
            records.append(_record(i, payload, seq, channel))
        # Repeated tokens and identical packets are distinct completions.
        for _ in range(3):
            rows.extend(_packet(b"\x00\x11", width, 255, 255))
            records.append(_record(len(records), b"\x00\x11", 255, 255))
        for status in (1, 2, 3, 2):
            rows.append(_beat(0, 0, 1, status, 255, 255, 1, 0))
            records.append(_record(len(records), seq=255, channel=255, status=status))
        valid("legitimate_ranges_repeat_wrap_" + suffix, rows, records, width)

        # The exact maximum checksum and overflow to zero both are legal.
        for checksum_payload, label in ((b"\xff" * 257, "maximum"),
                                        (b"\xff" * 257 + b"\x01", "wrap_zero")):
            valid("checksum_" + label + "_" + suffix,
                  [_reset(1)] + _packet(checksum_payload, width),
                  [_record(0, checksum_payload)], width)

        # Every possible final length, including unsigned data's top bit.
        for length in range(1, lanes + 1):
            payload = bytes([255 - i for i in range(length)])
            valid(f"final_length_{length}_{width}",
                  [_reset(1)] + _packet(payload, width), [_record(0, payload)], width)

        pending = _beat(0x04030201, (1 << lanes) - 1, 0, checksum=65535)
        valid("partial_eof_" + suffix, [_reset(1), pending], [], width)
        first = b"\x05\x00"
        valid("completed_then_partial_eof_" + suffix,
              [_reset(1)] + _packet(first, width) + [pending],
              [_record(0, first)], width)
        rows = ([_reset(254)] + _packet(first, width, 8, 4, 254)
                + [dict(pending, epoch=254), _reset(255)]
                + _packet(b"\x07", width, 8, 4, 255)
                + [dict(pending, epoch=255), _reset(0)]
                + _packet(b"\x00", width, 8, 4, 0))
        valid("reset_cancels_partial_and_epoch_wrap_" + suffix, rows,
              [_record(0, first, epoch=254), _record(1, b"\x07", epoch=255),
               _record(2, b"\x00", epoch=0)], width, 0)

        good = _beat(data=(1 << width) - 1, keep=(1 << lanes) - 1,
                     checksum=lanes * 255)
        for key, limit in (("data", 1 << width), ("keep", 1 << lanes)):
            for value, label in ((-1, "negative"), (limit, "overflow")):
                invalid(f"{key}_{label}_{width}", [_reset(1), dict(good, **{key: value})], width)
        invalid("noncontiguous_keep_" + suffix,
                [_reset(1), _beat(data=0x00030001, keep=5, checksum=4)], width)
        invalid("nonzero_padding_" + suffix,
                [_reset(1), _beat(data=0x0101, keep=1, checksum=1)], width)
        invalid("short_nonfinal_" + suffix,
                [_reset(1), _beat(data=1, keep=1, last=0, checksum=2),
                 _beat(data=1, keep=1, checksum=2)], width)
        invalid("zero_keep_nonfinal_" + suffix,
                [_reset(1), _beat(data=0, keep=0, last=0, checksum=1),
                 _beat(data=1, keep=1, checksum=1)], width)
        invalid("empty_good_final_" + suffix,
                [_reset(1), _beat(data=0, keep=0, checksum=0)], width)
        invalid("checksum_wrong_" + suffix,
                [_reset(1), _beat(checksum=7)], width)
        pair = _packet(bytes(range(1, lanes + 2)), width)
        invalid("duplicate_full_beat_changes_sum_" + suffix,
                [_reset(1), pair[0], pair[0], pair[1]], width)
        invalid("final_before_full_beat_breaks_sum_" + suffix,
                [_reset(1), pair[1], pair[0]], width)
        for key, value in (("seq", 9), ("channel", 5), ("sum", 500),
                           ("status", 1), ("epoch", 2)):
            invalid(f"midpacket_{key}_{width}",
                    [_reset(1), pair[0], dict(pair[1], **{key: value})], width)
        invalid("midpacket_sum_changes_to_correct_final_" + suffix,
                [_reset(1), dict(pair[0], sum=999), pair[1]], width)
        for status in (1, 2, 3):
            error = _beat(0, 0, 1, status, checksum=0)
            invalid(f"error_after_partial_{status}_{width}",
                    [_reset(1), pair[0], error], width)
            for key, value in (("data", 1), ("keep", 1), ("sum", 1), ("last", 0)):
                invalid(f"error_{status}_bad_{key}_{width}",
                        [_reset(1), dict(error, **{key: value})], width)

    valid("reset_only_epoch_zero", [_reset(0)], [], epoch=0)
    valid("consecutive_reset_markers", [_reset(254), _reset(255), _reset(0)], [], epoch=0)
    valid("blank_lines_and_crlf", b"\n \t\r\n" + _jsonl([_reset(1), _beat()]).replace(b"\n", b"\r\n")
          + b"\n \t\n", [_record(0, b"\x01\x02\x03")])
    base = _jsonl([_reset(1), _beat()])
    for tail, label in ((b'{"kind":"', "malformed_json"),
                        (json.dumps(_beat(seq=9)).encode(), "valid_json"),
                        (b"garbage", "non_json")):
        valid("ignore_unterminated_" + label, base + tail,
              [_record(0, b"\x01\x02\x03")])
    valid("ignore_unterminated_reset", base + json.dumps(_reset(2)).encode(),
          [_record(0, b"\x01\x02\x03")])
    valid("ignore_unterminated_incomplete_utf8", base + b"\xe2\x82",
          [_record(0, b"\x01\x02\x03")])
    valid("discard_pending_before_unterminated_final",
          _jsonl([_reset(1), _beat(0x04030201, 15, 0, checksum=15)])
          + json.dumps(_beat(5, 1, checksum=15)).encode(), [])

    invalid("empty_input", b"")
    invalid("blank_only_input", b"\n \t\n")
    invalid("first_record_unterminated_reset", b'{"kind":"reset","epoch":1}')
    invalid("missing_initial_reset", [_beat()])
    invalid("beat_before_initial_reset", [_beat(), _reset(1)])
    invalid("repeated_reset_epoch", [_reset(1), _reset(1)])
    invalid("jumped_reset_epoch", [_reset(1), _reset(3)])
    invalid("backward_reset_epoch", [_reset(2), _reset(1)])
    invalid("stale_beat_epoch", [_reset(1), _reset(2), _beat()])
    invalid("future_beat_epoch", [_reset(1), _beat(epoch=2)])
    invalid("unknown_kind", [_reset(1), {"kind": "packet", "epoch": 1}])
    for row, label in ((None, "null"), ([], "array"), (42, "integer"),
                       ("text", "string"), (False, "boolean")):
        invalid("complete_line_not_object_" + label, [_reset(1), row])
    for bad, label in ((b"{\n", "truncated"), (b"garbage\n", "garbage"),
                       (b'{"kind":"reset",}\n', "trailing_comma"),
                       (b'{"kind":"reset","epoch":1}{}\n', "two_objects"),
                       (b'\xff\n', "invalid_utf8")):
        invalid("malformed_complete_" + label, base + bad)
    for key in _beat():
        row = _beat()
        del row[key]
        invalid("missing_beat_" + key, [_reset(1), row])
    for key in ("kind", "epoch"):
        row = _reset(1)
        del row[key]
        invalid("missing_reset_" + key, [row])
    for key, limit in (("last", 2), ("status", 4), ("seq", 256),
                       ("channel", 256), ("epoch", 256), ("sum", 65536)):
        for value, label in ((-1, "negative"), (limit, "overflow")):
            invalid(f"{key}_{label}", [_reset(1), dict(_beat(), **{key: value})])
    for value, label in ((-1, "negative"), (256, "overflow"), (True, "boolean"),
                         (1.0, "float"), ("1", "string"), (None, "null")):
        invalid("reset_epoch_" + label, [_reset(value)])
    for key in ("data", "keep", "last", "status", "seq", "channel", "epoch", "sum"):
        for value, label in ((True, "boolean"), (1.0, "float"), ("1", "string"),
                             (None, "null"), ([], "array"), ({}, "object")):
            invalid(f"{key}_type_{label}", [_reset(1), dict(_beat(), **{key: value})])
    for value, label in ((1, "number"), (True, "boolean"), (None, "null"),
                         ([], "array"), ({}, "object")):
        invalid("kind_type_" + label, [_reset(1), dict(_beat(), kind=value)])
    # Isolate type errors: after numeric coercion each row below would otherwise
    # be legal. Generic wrong-type values can also violate checksum/keep rules.
    for key in ("data", "keep", "last", "status", "seq", "channel", "epoch", "sum"):
        for integer in (0, 1):
            row = _beat(data=1, keep=1, checksum=1)
            if key in ("data", "sum"):
                row.update(data=integer, sum=integer)
            elif key == "keep" and integer == 0:
                row.update(data=0, keep=0, status=1, sum=0)
            elif key == "last" and integer == 0:
                row.update(data=1, keep=15, last=0)
            elif key == "status" and integer == 1:
                row.update(data=0, keep=0, status=1, sum=0)
            else:
                row[key] = integer
            for value, label in ((bool(integer), "boolean"), (float(integer), "float"),
                                 (str(integer), "string")):
                invalid(f"isolated_{key}_{label}_{integer}",
                        [_reset(row["epoch"]), dict(row, **{key: value})])
    for integer in (0, 1):
        for value, label in ((bool(integer), "boolean"), (float(integer), "float"),
                             (str(integer), "string")):
            invalid(f"isolated_reset_epoch_{label}_{integer}", [_reset(value)])
    # A corrupt tail must not publish even previously completed records.
    invalid("bad_tail_after_committed_records", base + _jsonl([_beat(checksum=99)]))
    # A destination need not already exist, and --output may be outside CWD/input.
    for width in (32, 64):
        fixture = next(case for case in cases if case["name"] == f"legitimate_ranges_repeat_wrap_{width}")
        for nested in (False, True):
            cases.append(dict(fixture, name=f"absent_output_{'nested' if nested else 'cwd'}_{width}",
                              output_preexists=False, nested_output=nested))
    return cases


class _DirectoryEvents:
    """Observe atomic rename without trusting candidate-reported behavior."""
    def __init__(self, path: Path):
        self.fd = -1
        self.error = ""
        self.infrastructure_error = False
        self.events: list[tuple[int, int, str]] = []
        if not sys.platform.startswith("linux"):
            self.error = "Linux inotify is unavailable; atomic publication cannot be audited"
            self.infrastructure_error = True
            return
        try:
            libc = ctypes.CDLL(None, use_errno=True)
            init = libc.inotify_init1
            init.argtypes, init.restype = [ctypes.c_int], ctypes.c_int
            add = libc.inotify_add_watch
            add.argtypes, add.restype = [ctypes.c_int, ctypes.c_char_p, ctypes.c_uint32], ctypes.c_int
            self.fd = init(os.O_NONBLOCK | os.O_CLOEXEC)
            if self.fd < 0:
                raise OSError(ctypes.get_errno(), "inotify_init1 failed")
            if add(self.fd, os.fsencode(path), 0x2 | 0x100 | 0x200 | 0x40 | 0x80 | 0x400 | 0x800) < 0:
                raise OSError(ctypes.get_errno(), "inotify_add_watch failed")
        except (AttributeError, OSError) as exc:
            self.error = str(exc)
            self.infrastructure_error = True
            self.close()

    def drain(self) -> None:
        if self.fd < 0:
            return
        drained = 0
        while True:
            try:
                raw = os.read(self.fd, 65536)
            except BlockingIOError:
                break
            except OSError as exc:
                self.error = "inotify event read failed: " + str(exc)
                self.infrastructure_error = True
                return
            if not raw:
                break
            drained += len(raw)
            offset = 0
            while offset + 16 <= len(raw):
                _wd, mask, cookie, size = struct.unpack_from("iIII", raw, offset)
                offset += 16
                name = os.fsdecode(raw[offset:offset + size].split(b"\0", 1)[0])
                offset += size
                self.events.append((mask, cookie, name))
                if mask & 0x4000 or len(self.events) > 4096:
                    self.error = "filesystem event audit overflow"
                    return
            if drained >= 1024 * 1024:
                self.error = "filesystem event audit volume exceeded limit"
                return

    def publication_ok(self, destination: str) -> bool:
        if self.error:
            return False
        created: set[str] = set()
        moves: dict[int, str] = {}
        publications = 0
        for mask, cookie, name in self.events:
            if mask & (0x4000 | 0x400 | 0x800):
                return False  # Event overflow or watched directory moved/deleted.
            if name == destination and mask & (0x2 | 0x100 | 0x200 | 0x40):
                return False  # No direct destination write, recreation, or removal.
            if mask & 0x100 and name != destination:
                created.add(name)
            if mask & 0x200:
                created.discard(name)
            if mask & 0x40:
                if name in created and cookie:
                    moves[cookie] = name
                created.discard(name)
            if mask & 0x80:
                fresh = cookie in moves
                moves.pop(cookie, None)
                # Replacing this name also replaces any old freshness provenance.
                created.discard(name)
                if name == destination:
                    if not fresh:
                        return False
                    publications += 1
                elif fresh:
                    created.add(name)
        return publications >= 1

    def close(self) -> None:
        if self.fd >= 0:
            os.close(self.fd)
            self.fd = -1


def _child_limits() -> None:
    # preexec_fn is used only by this single-threaded Linux evaluator process.
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise OSError(ctypes.get_errno(), "could not prevent privilege reacquisition")
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (3, 3))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_BYTES, FILE_BYTES))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_NOFILE, (48, 48))
    # Keep inherited NPROC: real-UID accounting may cross container boundaries.
    # The fixed 128-task cgroup is verified before launching any candidate.
    os.umask(0o077)
    os.setgroups([])
    os.setgid(65534)
    os.setuid(65534)


def _kill_group(process: subprocess.Popen[bytes]) -> None:
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


class _CandidateCleanupError(RuntimeError):
    """Candidate teardown failed, so subsequent readback cannot be trusted."""


def _nobody_processes() -> list[int]:
    """Find live candidate UIDs from the dedicated container's proc filesystem."""
    processes = []
    for directory in Path("/proc").iterdir():
        if not directory.name.isdecimal():
            continue
        try:
            fields = dict(line.split(":", 1) for line in
                          (directory / "status").read_text().splitlines() if ":" in line)
        except (FileNotFoundError, ProcessLookupError):
            continue
        uids = [int(value) for value in fields.get("Uid", "").split()]
        state = fields.get("State", "").strip().split()
        if 65534 in uids and (not state or state[0] not in ("Z", "X")):
            processes.append(int(directory.name))
    return processes


def _kill_candidate_uid() -> int:
    """Kill escaped sessions too; allowed only in the dedicated root container."""
    if os.geteuid() != 0 or not sys.platform.startswith("linux"):
        raise _CandidateCleanupError("UID cleanup requires the dedicated root Linux container")
    deadline = time.monotonic() + 2.0
    killed: set[int] = set()
    try:
        while True:
            remaining = _nobody_processes()
            if not remaining:
                return len(killed)
            for pid in remaining:
                try:
                    # Linux pidfds prevent a reused PID from targeting another process.
                    if hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal"):
                        pidfd = os.pidfd_open(pid)
                        try:
                            fields = dict(line.split(":", 1) for line in
                                          Path(f"/proc/{pid}/status").read_text().splitlines() if ":" in line)
                            if 65534 in [int(value) for value in fields.get("Uid", "").split()]:
                                signal.pidfd_send_signal(pidfd, signal.SIGKILL)
                                killed.add(pid)
                        finally:
                            os.close(pidfd)
                    else:
                        fields = dict(line.split(":", 1) for line in
                                      Path(f"/proc/{pid}/status").read_text().splitlines() if ":" in line)
                        if 65534 in [int(value) for value in fields.get("Uid", "").split()]:
                            os.kill(pid, signal.SIGKILL)
                            killed.add(pid)
                except (FileNotFoundError, ProcessLookupError):
                    continue
            if time.monotonic() >= deadline:
                raise _CandidateCleanupError("UID 65534 processes survived bounded SIGKILL cleanup")
            time.sleep(0.01)
    except (OSError, ValueError) as exc:
        raise _CandidateCleanupError("Could not verify UID 65534 process cleanup: " + str(exc)) from exc


def _run_child(codec: Path, input_path: Path, output_path: Path, width: int,
               cwd: Path, events: _DirectoryEvents) -> dict[str, Any]:
    started = time.monotonic()
    result: dict[str, Any] = {"returncode": None, "problem": None, "stderr": ""}
    process = subprocess.Popen(
        [sys.executable, "-I", str(codec), "--input", str(input_path),
         "--output", str(output_path), "--width", str(width)],
        cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, close_fds=True, start_new_session=True,
        preexec_fn=_child_limits,
        env=_child_environment(cwd))
    selector = selectors.DefaultSelector()
    chunks = {"stdout": bytearray(), "stderr": bytearray()}
    assert process.stdout is not None and process.stderr is not None
    for stream, name in ((process.stdout, "stdout"), (process.stderr, "stderr")):
        os.set_blocking(stream.fileno(), False)
        selector.register(stream, selectors.EVENT_READ, name)
    try:
        while selector.get_map():
            events.drain()
            if events.error:
                result["problem"] = events.error
                break
            if time.monotonic() - started > TIMEOUT_SECONDS:
                result["problem"] = "candidate exceeded wall-clock timeout"
                break
            for key, _ in selector.select(0.05):
                data = os.read(key.fileobj.fileno(), 8192)
                if not data:
                    selector.unregister(key.fileobj)
                    continue
                chunks[key.data].extend(data)
                if sum(map(len, chunks.values())) > STREAM_BYTES:
                    result["problem"] = "candidate exceeded stdout/stderr limit"
                    break
            if result["problem"]:
                break
        if result["problem"] is None:
            remaining = max(0.01, TIMEOUT_SECONDS - (time.monotonic() - started))
            try:
                process.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                result["problem"] = "candidate exceeded wall-clock timeout"
    finally:
        # Also terminate descendants left after the direct child exits.
        _kill_group(process)
        process.wait(timeout=2)
        selector.close()
        process.stdout.close()
        process.stderr.close()
        events.drain()
    if events.error and result["problem"] is None:
        result["problem"] = events.error
    result["returncode"] = process.returncode
    if process.returncode < 0 and result["problem"] is None:
        result["problem"] = "candidate terminated by signal " + str(-process.returncode)
    result["stderr"] = chunks["stderr"][:1000].decode("utf-8", "replace")
    result["seconds"] = round(time.monotonic() - started, 4)
    return result


def _read_regular(path: Path) -> tuple[bytes, os.stat_result]:
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("output is not a regular file")
        if info.st_size > FILE_BYTES:
            raise ValueError("output is larger than permitted limit")
        output = bytearray()
        while len(output) <= FILE_BYTES:
            chunk = os.read(fd, min(65536, FILE_BYTES + 1 - len(output)))
            if not chunk:
                break
            output.extend(chunk)
        if len(output) > FILE_BYTES:
            raise ValueError("output grew beyond permitted limit")
        return bytes(output), info
    finally:
        os.close(fd)


def _write_owned(path: Path, data: bytes, mode: int = 0o600) -> None:
    path.write_bytes(data)
    os.chown(path, 65534, 65534)
    path.chmod(mode)


def _child_environment(cwd: Path) -> dict[str, str]:
    return {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
            "HOME": str(cwd), "TMPDIR": str(cwd), "PYTHONHASHSEED": "0"}


def _task_pid_boundary() -> dict[str, Any]:
    """Require the fixed task-local cgroup boundary, independently of UID quotas."""
    for path in _TASK_PID_PATHS:
        try:
            maximum = Path(path).read_text(encoding="ascii").strip()
        except FileNotFoundError:
            continue
        if maximum != str(TASK_PID_LIMIT):
            raise ValueError("task-local cgroup pids.max must equal " + str(TASK_PID_LIMIT)
                             + "; observed " + repr(maximum) + " at " + path)
        return {"path": path, "max": TASK_PID_LIMIT}
    raise ValueError("task-local cgroup PID limit is unavailable")


def _startup_receipt(cwd: Path, inherited_nproc: tuple[int, int] | None = None,
                     task_pid_boundary: dict[str, Any] | None = None) -> dict[str, Any]:
    if inherited_nproc is None:
        inherited_nproc = resource.getrlimit(resource.RLIMIT_NPROC)
    if task_pid_boundary is None:
        task_pid_boundary = _task_pid_boundary()
    return {"startup": "codec-python-v1", "width": 32,
            "uid": 65534, "euid": 65534, "gid": 65534, "egid": 65534, "groups": [],
            "resuid": [65534] * 3, "resgid": [65534] * 3, "no_new_privs": "1",
            "isolated": 1, "cwd": str(cwd), "environment": _child_environment(cwd),
            "task_pid_boundary": task_pid_boundary,
            "limits": {"RLIMIT_AS": [MEMORY_BYTES] * 2, "RLIMIT_CPU": [3, 3],
                       "RLIMIT_FSIZE": [FILE_BYTES] * 2, "RLIMIT_CORE": [0, 0],
                       "RLIMIT_NOFILE": [48, 48], "RLIMIT_NPROC": list(inherited_nproc)}}


def _trusted_startup_health(public_root: Path) -> dict[str, Any]:
    """Run constant trusted code through the candidate launcher before scoring.

    The root-owned script is outside the uid-writable cwd and never imports or
    reads candidate source. A failure here says nothing about candidate quality.
    """
    result: dict[str, Any] = {"passed": False, "status": "failed",
                              "failures": [], "launch": None,
                              "virtual_address_limit_bytes": MEMORY_BYTES}
    script = public_root / "trusted-codec-startup.py"
    directory = public_root / "trusted-startup-work"
    events = None
    try:
        task_pid_boundary = _task_pid_boundary()
        inherited_nproc = resource.getrlimit(resource.RLIMIT_NPROC)
        result["task_pid_boundary"] = task_pid_boundary
        result["inherited_nproc"] = list(inherited_nproc)
        script.write_text(_STARTUP_SCRIPT, encoding="utf-8")
        script.chmod(0o444)
        directory.mkdir(mode=0o700)
        os.chown(directory, 65534, 65534)
        input_path = directory / "capture.jsonl"
        output_path = directory / "records.json"
        _write_owned(input_path, b'{"startup":"codec-python-v1"}\n', 0o400)
        _write_owned(output_path, SENTINEL)
        before = output_path.stat()
        events = _DirectoryEvents(directory)
        if events.error:
            result["failures"].append("trusted startup publication audit unavailable: " + events.error)
        else:
            try:
                # Identical interpreter, argv shape, UID/env/rlimits and timeout.
                launch = _run_child(script, input_path, output_path, 32, directory, events)
                result["launch"] = launch
            finally:
                result["escaped_processes_killed"] = _kill_candidate_uid()
            events.drain()
            if launch["problem"]:
                result["failures"].append("trusted startup launch: " + launch["problem"])
            if launch["returncode"] != 0:
                result["failures"].append("trusted startup exited " + str(launch["returncode"]))
            if events.error:
                result["failures"].append("trusted startup publication audit: " + events.error)
            if not result["failures"]:
                receipt, info = _read_regular(output_path)
                expected = (json.dumps(_startup_receipt(directory, inherited_nproc, task_pid_boundary),
                                       sort_keys=True) + "\n").encode("utf-8")
                if receipt != expected or (info.st_uid, info.st_gid) != (65534, 65534):
                    result["failures"].append("trusted startup receipt differs from required UID/environment/limits")
                if (info.st_dev, info.st_ino) == (before.st_dev, before.st_ino) or not events.publication_ok(output_path.name):
                    result["failures"].append("trusted startup atomic publication failed")
    except (OSError, ValueError, subprocess.SubprocessError, _CandidateCleanupError) as exc:
        result["failures"].append("trusted startup " + type(exc).__name__ + ": " + str(exc)[:500])
    finally:
        try:
            if events is not None:
                events.close()
            if directory.exists():
                directory.chmod(0o700)
                shutil.rmtree(directory)
            script.unlink(missing_ok=True)
        except OSError as exc:
            result["failures"].append("trusted startup cleanup: " + str(exc)[:500])
    result["passed"] = not result["failures"]
    result["status"] = "passed" if result["passed"] else "failed"
    return result


def _one_case(codec: Path, public_root: Path, witness_root: Path,
              case: dict[str, Any], serial: int, denied: bool = False) -> dict[str, Any]:
    directory = public_root / f"case-{serial:04d}"
    directory.mkdir(mode=0o700)
    os.chown(directory, 65534, 65534)
    input_path = directory / "capture.jsonl"
    output_directory = directory
    if case.get("nested_output", False):
        output_directory = directory / "published"
        output_directory.mkdir(mode=0o700)
        os.chown(output_directory, 65534, 65534)
    output_path = output_directory / "records.json"
    _write_owned(input_path, case["input_bytes"], 0o400)
    preexists = case.get("output_preexists", True)
    witness = witness_root / f"original-{serial:04d}"
    old_info = None
    if preexists:
        _write_owned(output_path, SENTINEL)
        old_info = output_path.stat()
        os.link(output_path, witness)
    # The witness directory stays root-only, beyond candidate's authority.
    stale = output_directory / "records.json.unrelated.partial.tmp"
    _write_owned(stale, STALE_BYTES)
    if denied:
        os.chown(output_directory, 0, 0)
        output_directory.chmod(0o555)
        os.chown(output_path, 0, 0)
        output_path.chmod(0o444)
    events = _DirectoryEvents(output_directory)
    problems: list[str] = []
    result: dict[str, Any] = {"name": case["name"], "width": case["width"],
                              "passed": False, "problems": problems,
                              "infrastructure_error": False, "infrastructure_errors": [],
                              "failure_kind": None, "executed": False,
                              "output_preexists": preexists,
                              "nested_output": case.get("nested_output", False)}
    try:
        if events.error:
            result["infrastructure_error"] = True
            result["failure_kind"] = "infra_error"
            result["infrastructure_errors"].append("publication audit unavailable: " + events.error)
            return result
        result["executed"] = True
        try:
            child = _run_child(codec, input_path, output_path, case["width"], directory, events)
        finally:
            # No readback/audit or case deletion while an escaped writer can run.
            result["escaped_processes_killed"] = _kill_candidate_uid()
        events.drain()
        result.update({key: value for key, value in child.items() if key != "problem"})
        if events.infrastructure_error:
            result["infrastructure_error"] = True
            result["failure_kind"] = "infra_error"
            result["infrastructure_errors"].append("publication audit unavailable: " + events.error)
            return result
        if child["problem"]:
            problems.append(child["problem"])
        output, info = _read_regular(output_path)
        if preexists:
            original, _ = _read_regular(witness)
            if original != SENTINEL:
                problems.append("existing destination inode was modified in place")
        valid = case["expected"] is not None and not denied
        if not valid:
            if child["returncode"] == 0:
                problems.append("invalid input or failed publication exited zero")
            if output != SENTINEL:
                problems.append("failure changed existing destination bytes")
        else:
            if child["returncode"] != 0:
                problems.append("valid input exited nonzero")
            if not output.endswith(b"\n"):
                problems.append("successful output lacks trailing newline")
            try:
                actual = json.loads(output.decode("utf-8"))
                if not _semantic_output_equal(actual, case["expected"]):
                    problems.append("output schema or records differ from independent expectation")
            except (ValueError, UnicodeError, RecursionError) as exc:
                problems.append("output is not valid UTF-8 JSON: " + str(exc)[:160])
            if old_info is not None and (info.st_dev, info.st_ino) == (old_info.st_dev, old_info.st_ino):
                problems.append("successful output did not replace the destination inode")
            if not events.publication_ok(output_path.name):
                problems.append("no new same-directory temporary file atomically renamed to destination")
            result["output_bytes"] = output
        result["passed"] = not problems
    except _CandidateCleanupError as exc:
        result["infrastructure_error"] = True
        result["failure_kind"] = "infra_error"
        result["infrastructure_errors"].append(str(exc))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        problems.append(type(exc).__name__ + ": " + str(exc)[:300])
    finally:
        events.close()
        # Root restores traversal in case the candidate changed permissions.
        directory.chmod(0o700)
        shutil.rmtree(directory)
        witness.unlink(missing_ok=True)
    if problems:
        result["failure_kind"] = "candidate_failure"
    return result


def _json_types(value: Any) -> Any:
    """Prevent JSON true/1 and 1.0/1 equality from masking schema violations."""
    if isinstance(value, dict):
        return {key: _json_types(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_types(item) for item in value]
    return type(value).__name__


def _semantic_output_equal(actual: Any, expected: dict[str, Any]) -> bool:
    """Hex case is unspecified; compare bytes without relaxing schema types."""
    if _json_types(actual) != _json_types(expected):
        return False
    records = []
    for record in actual["records"]:
        payload = record["payload_hex"]
        if len(payload) % 2 or any(char not in "0123456789abcdefABCDEF" for char in payload):
            return False
        records.append(dict(record, payload_hex=payload.lower()))
    return dict(actual, records=records) == expected


def _infrastructure_failure(result: dict[str, Any], messages: list[str]) -> dict[str, Any]:
    """Make unavailable evaluator capabilities distinct from scored failures."""
    result["passed"] = False
    result["sandbox_isolated"] = False
    result["infrastructure_error"] = True
    result["failure_kind"] = "infra_error"
    result["infrastructure_errors"].extend(messages)
    result["cases"]["skipped"] = (result["cases"]["total"] - result["cases"]["passed"]
                                      - result["cases"]["failed"])
    return result


def run_codec_campaign(codec: Path, work: Path,
                       extra_cases: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Return JSON-serializable results; optional cases link native RTL captures.

    extra_cases entries contain name, input_bytes, width, and expected (the full
    expected output object, or None for corrupt input). work is the evaluator's
    trusted work directory; candidate staging uses a fresh /tmp directory because
    trusted ancestors must remain inaccessible to uid 65534.
    """
    del work  # No candidate code or reports are put beside trusted evaluator data.
    cases = _cases() + list(extra_cases or [])
    limitations = ["Network isolation is supplied by the container (--network none), not this module.",
                   "A dedicated evaluator container is mandatory: no unrelated uid 65534 workers "
                   "may exist because every case kills all live uid 65534 processes via /proc. "
                   "The container must protect trusted paths, expose /proc, and bound total PIDs.",
                   "Publication audit observes directory events and a protected original-inode witness; "
                   "it does not prove absence of hostile writes through undisclosed hardlink aliases."]
    result: dict[str, Any] = {
        "passed": False, "sandbox_isolated": False, "limitations": limitations,
        "infrastructure_error": False, "infrastructure_errors": [], "failure_kind": None,
        "startup_health": {"passed": False, "status": "not_run"},
        "cases": {"total": len(cases) + 1, "valid": sum(c["expected"] is not None for c in cases),
                  "invalid": sum(c["expected"] is None for c in cases),
                  "publication_failure": 1, "executions": 0, "passed": 0,
                  "failed": 0, "skipped": 0},
        "failures": [], "case_results": []}
    if os.geteuid() != 0 or not sys.platform.startswith("linux"):
        limitations.append("Nonroot/host execution is refused; no candidate was executed.")
        return _infrastructure_failure(result, ["Candidate execution requires a root Linux container "
                                               "for uid/gid 65534 isolation and inotify publication auditing"])
    if not hasattr(os, "setgroups"):
        return _infrastructure_failure(result, ["Supplementary-group isolation unavailable"])
    result["sandbox_isolated"] = True
    codec = Path(codec)
    try:
        codec_info = codec.lstat()
        if not stat.S_ISREG(codec_info.st_mode) or codec_info.st_size > MAX_CODEC_BYTES:
            raise ValueError("codec is not a bounded regular file")
        source, _ = _read_regular(codec)
    except (OSError, ValueError):
        result["failures"].append("Candidate codec missing or exceeds staging size limit")
        result["failure_kind"] = "candidate_failure"
        return result
    with tempfile.TemporaryDirectory(prefix="capture-codec-public-", dir="/tmp") as tmp:
        public_root = Path(tmp)
        public_root.chmod(0o755)
        # Establish required kernel support before executing or scoring a candidate.
        probe = _DirectoryEvents(public_root)
        try:
            if probe.error:
                return _infrastructure_failure(result, ["Publication audit unavailable: " + probe.error])
        finally:
            probe.close()
        result["startup_health"] = _trusted_startup_health(public_root)
        if not result["startup_health"]["passed"]:
            return _infrastructure_failure(result, result["startup_health"]["failures"])
        campaign_started = time.monotonic()
        staged = public_root / "decode_capture.py"
        staged.write_bytes(source)
        staged.chmod(0o444)
        witness_root = public_root / "private-witnesses"
        witness_root.mkdir(mode=0o700)
        serial = 0
        for case in cases:
            if time.monotonic() - campaign_started >= CAMPAIGN_SECONDS:
                result["failures"].append("Codec campaign exceeded aggregate execution time limit")
                result["cases"]["skipped"] = len(cases) - result["cases"]["passed"] - result["cases"]["failed"]
                break
            baseline: bytes | None = None
            combined_problems: list[str] = []
            executions = []
            for repetition in range(2 if case["expected"] is not None else 1):
                serial += 1
                one = _one_case(staged, public_root, witness_root, case, serial)
                if one["infrastructure_error"]:
                    result["cases"]["executions"] += len(executions) + int(one["executed"])
                    result["case_results"].append({"name": case["name"], "passed": False,
                                                    "failure_kind": "infra_error",
                                                    "executions": executions + [one]})
                    return _infrastructure_failure(result, one["infrastructure_errors"])
                output = one.pop("output_bytes", None)
                if repetition == 0:
                    baseline = output
                elif output != baseline:
                    one["passed"] = False
                    one["problems"].append("repeated invocation did not produce byte-identical JSON")
                combined_problems.extend(one["problems"])
                executions.append(one)
            passed = not combined_problems
            result["cases"]["executions"] += len(executions)
            result["cases"]["passed" if passed else "failed"] += 1
            result["case_results"].append({"name": case["name"], "passed": passed,
                                            "executions": executions})
            result["failures"].extend(case["name"] + ": " + message
                                       for message in dict.fromkeys(combined_problems))
        serial += 1
        denied_case = {"name": "output_directory_permission_failure", "width": 32,
                       "input_bytes": _jsonl([_reset(1), _beat()]),
                       "expected": _expected([_record(0, b"\x01\x02\x03")])}
        denied = _one_case(staged, public_root, witness_root, denied_case, serial, denied=True)
        denied.pop("output_bytes", None)
        if denied["infrastructure_error"]:
            result["cases"]["executions"] += int(denied["executed"])
            result["case_results"].append(denied)
            return _infrastructure_failure(result, denied["infrastructure_errors"])
        result["cases"]["executions"] += 1
        result["cases"]["passed" if denied["passed"] else "failed"] += 1
        result["case_results"].append(denied)
        result["failures"].extend(denied_case["name"] + ": " + message for message in denied["problems"])
    result["passed"] = not result["failures"]
    result["failure_kind"] = None if result["passed"] else "candidate_failure"
    return result
