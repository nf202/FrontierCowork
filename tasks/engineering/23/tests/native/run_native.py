#!/usr/bin/env python3
"""Compile actual submitted RTL with Yosys, then clock its CXXRTL model.

The compiler has a 60s CPU/wall budget. --equivalence checks the complete
supported state-boundary relation of the same source/coarse-normalized IL pair.
It is not a protocol oracle. Each invocation requires a fresh output directory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

LIMIT_BYTES = 8 * 1024 * 1024
PROCESS_SECONDS = 30
COMPILER_SECONDS = 60
FILE_BYTES = 32 * 1024 * 1024
NATIVE_ADDRESS_SPACE_BYTES = 1024 * 1024 * 1024
PROOF_ADDRESS_SPACE_BYTES = 2 * 1024 * 1024 * 1024
PROOF_BYTES = 96 * 1024 * 1024
PROOF_FILES = 256
DEADLINE = float("inf")
ACTIVE_STAGE = "validation"
ROOT_ARTIFACTS = ("build.ys", "source.il", "normalized.il", "model.cc",
                  "normalized.v", "yosys.log", "compile.log", "simulate.log",
                  "proof.log", "rows.jsonl", "capture.jsonl")
HELPERS = ("run_native.py", "native_harness.cc", "preservation.py",
           "preservation_prepare.ys", "validate_state_boundary.py",
           "partition_boundary.py", "group_partition_boundary.py")
STAGE_RESULTS: list[dict[str, object]] = []
YOSYS_ROOT = Path("/OpenROAD-flow-scripts/tools/install/yosys")
FIELDS = ("rst", "s_valid", "s_data", "s_keep", "s_last", "s_abort", "s_reverse", "s_seq", "s_channel", "m_ready")
TRACE_FIELDS = ("cycle", "stimulus_index") + FIELDS + ("s_ready", "m_valid", "m_data", "m_keep", "m_last", "m_status", "m_seq", "m_channel", "m_epoch", "m_sum")
OWNED_CHILD_GROUPS: set[int] = set()
COOPERATIVE_CHILDREN: set[int] = set()


class NativeError(RuntimeError):
    def __init__(self, message: str, kind: str = "infrastructure_tool", stage: str | None = None,
                 native_reason: str | None = None):
        super().__init__(message)
        self.kind = kind
        self.stage = stage or ACTIVE_STAGE
        self.native_reason = native_reason


def remaining() -> float:
    seconds = DEADLINE - time.monotonic()
    if seconds <= 0:
        raise NativeError("whole invocation deadline exhausted")
    return seconds


def source_size(root: Path) -> int:
    return sum(p.stat().st_size for p in root.iterdir() if p.is_file())


def check_capacity(work: Path) -> None:
    if source_size(work) >= LIMIT_BYTES - 65536:
        raise NativeError("source work reached the 8 MiB budget", "infrastructure_capacity")
    proof = work / "proof"
    if proof.exists():
        files = [p for p in proof.rglob("*") if p.is_file()]
        if (len(files) > PROOF_FILES or sum(p.stat().st_size for p in files) > PROOF_BYTES
                or any(p.stat().st_size > FILE_BYTES for p in files)):
            raise NativeError("proof work reached its file/96 MiB budget", "infrastructure_capacity")


def export_proof(proof: Path, destination: Path) -> tuple[int, list[dict]]:
    """Retain complete proof evidence only when it fits; receipt every omission."""
    destination.mkdir()
    retained = count = 0
    omitted = []
    files = sorted((p for p in proof.rglob("*") if p.is_symlink() or not p.is_dir()),
                   key=lambda p: (p.name != "preservation.json", p.relative_to(proof).as_posix()))
    for src in files:
        relative = src.relative_to(proof)
        size = src.lstat().st_size
        reason = ("nonregular" if src.is_symlink() or not src.is_file() else
                  "per_file" if size > FILE_BYTES else "file_count" if count >= PROOF_FILES else
                  "aggregate" if retained + size > PROOF_BYTES else None)
        if reason:
            omitted.append({"name": relative.as_posix(), "bytes": size, "reason": reason})
            continue
        dst = destination / relative
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.replace(src, dst)
        retained += size
        count += 1
    return retained, omitted


def failure_kind(log_name: str, returncode: int, text: str) -> str:
    # Unknown tool/compiler/header/proof errors remain infrastructure failures.
    if log_name == "yosys.log" and returncode == 1:
        if re.search(r"(?m)^candidate\.sv:[0-9]+: ERROR: syntax error\b", text):
            return "candidate_syntax"
        if re.search(r"(?m)^ERROR: Module .capture_bridge. not found!$", text):
            return "candidate_interface"
    return "infrastructure_tool"


def stop_child_group(pid: int) -> None:
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def interrupted(signum: int, _frame: object) -> None:
    # Compiler/simulator subprocesses own sessions so a deadline can include
    # their grandchildren. An outer verifier may terminate this runner instead.
    for pid in tuple(OWNED_CHILD_GROUPS):
        if pid in COOPERATIVE_CHILDREN:
            try:
                os.killpg(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        else:
            stop_child_group(pid)
    raise NativeError(f"native runner interrupted by signal {signum}")


def child_limits(seconds: int, hard_seconds: int, address_space: int = NATIVE_ADDRESS_SPACE_BYTES) -> None:
    resource.setrlimit(resource.RLIMIT_AS, (address_space, address_space))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_BYTES, FILE_BYTES))
    resource.setrlimit(resource.RLIMIT_CPU, (seconds, hard_seconds))


def run_process(argv: list[str], work: Path, log_name: str, *, wall: float | None = None,
                cpu: int | None = None, hard_cpu: int | None = None) -> None:
    global ACTIVE_STAGE
    ACTIVE_STAGE = log_name.removesuffix(".log")
    standard = COMPILER_SECONDS if log_name == "compile.log" else PROCESS_SECONDS
    seconds = min(float(wall if wall is not None else standard), remaining())
    soft = cpu if cpu is not None else standard
    hard = hard_cpu if hard_cpu is not None else (soft if log_name == "compile.log" else soft + 1)
    address_space = PROOF_ADDRESS_SPACE_BYTES if log_name == "proof.log" else NATIVE_ADDRESS_SPACE_BYTES
    metric: dict[str, object] = {
        "log": log_name, "argv": argv, "wall_limit_seconds": seconds,
        "cpu_soft_limit_seconds": soft, "cpu_hard_limit_seconds": hard,
        "address_space_soft_limit_bytes": address_space, "address_space_hard_limit_bytes": address_space,
        "address_space_limit_scope": "requested child per-process virtual RLIMIT_AS, not physical memory",
        "returncode": None, "signal": None, "timed_out": False,
        "timeout_kind": None, "output_limit": False,
        "compile_flags": argv[1:argv.index("harness.cc")] if log_name == "compile.log" else None,
        "cpu_measurement": "RUSAGE_CHILDREN delta after wait; reaped children, not guaranteed full descendant-tree accounting",
        "cpu_limit_scope": "inherited per-process RLIMIT_CPU, not aggregate process-tree CPU",
    }
    STAGE_RESULTS.append(metric)
    started = time.monotonic()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    process = None
    try:
        with (work / log_name).open("wb") as stream:
            stream.write(("argv: " + json.dumps(argv) + "\n").encode())
            stream.flush()
            inherited_as = resource.getrlimit(resource.RLIMIT_AS)
            metric["parent_address_space_limits_bytes"] = list(inherited_as)
            if inherited_as[1] != resource.RLIM_INFINITY and inherited_as[1] < address_space:
                raise NativeError(f"{log_name}: inherited RLIMIT_AS hard limit {inherited_as[1]} "
                                  f"cannot provide the required {address_space} virtual-address bytes")
            process = subprocess.Popen(argv, cwd=work, stdout=stream, stderr=subprocess.STDOUT,
                                       shell=False, start_new_session=True,
                                       preexec_fn=lambda: child_limits(soft, hard, address_space))
            OWNED_CHILD_GROUPS.add(process.pid)
            if log_name == "proof.log":
                COOPERATIVE_CHILDREN.add(process.pid)
            while process.poll() is None:
                if time.monotonic() - started >= seconds:
                    metric.update(timed_out=True, timeout_kind="wall")
                    raise NativeError(f"{log_name}: process exceeded {seconds:.3f}s")
                try:
                    check_capacity(work)
                except NativeError:
                    metric["output_limit"] = True
                    raise
                time.sleep(0.05)
            if time.monotonic() - started >= seconds:
                metric.update(timed_out=True, timeout_kind="wall")
                raise NativeError(f"{log_name}: process exceeded {seconds:.3f}s")
            if process.returncode:
                text = (work / log_name).read_text(encoding="utf-8", errors="replace")
                reason = ("native_harness_max_cycles" if log_name == "simulate.log" and process.returncode == 2
                          and "native harness: max-cycles exceeded before all stimulus rows were accepted" in text.splitlines() else None)
                metric["native_reason"] = reason
                raise NativeError(f"{log_name}: process exited {process.returncode}; inspect its native log",
                                  failure_kind(log_name, process.returncode, text), native_reason=reason)
            check_capacity(work)
    except subprocess.SubprocessError as exc:
        metric["error"] = f"{type(exc).__name__}: {exc}"
        raise NativeError(f"{log_name}: subprocess setup failed: {exc}") from exc
    except BaseException as exc:
        metric["error"] = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        if process is not None:
            if log_name == "proof.log" and process.poll() is None:
                # The proof orchestrator owns further native sessions. Give its
                # signal handler a bounded chance to terminate those first.
                try:
                    os.killpg(process.pid, signal.SIGTERM)
                    process.wait(timeout=2)
                except (ProcessLookupError, subprocess.TimeoutExpired):
                    pass
            # Also terminate descendants after direct-child completion.
            stop_child_group(process.pid)
            process.wait()
            OWNED_CHILD_GROUPS.discard(process.pid)
            COOPERATIVE_CHILDREN.discard(process.pid)
            metric["returncode"] = process.returncode
            metric["signal"] = -process.returncode if process.returncode < 0 else None
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        user, system = after.ru_utime - before.ru_utime, after.ru_stime - before.ru_stime
        metric.update(wall_seconds=time.monotonic() - started,
                      child_user_cpu_seconds=user, child_system_cpu_seconds=system,
                      child_cpu_seconds=user + system)
        if metric["signal"] == signal.SIGXCPU:
            metric.update(timed_out=True, timeout_kind="cpu")
        elif (metric["signal"] == signal.SIGKILL and not metric["timed_out"]
                and not metric["output_limit"] and user + system >= hard - 0.25):
            metric["cpu_limit_suspected"] = True
        with (work / log_name).open("ab") as stream:
            stream.write(("stage_metrics: " + json.dumps(metric, sort_keys=True) + "\n").encode())


def expected_ports(width: int) -> dict[str, tuple[str, int]]:
    result = {name: ("input", bits) for name, bits in {
        "clk": 1, "rst": 1, "s_valid": 1, "s_data": width, "s_keep": width // 8,
        "s_last": 1, "s_abort": 1, "s_reverse": 1, "s_seq": 8, "s_channel": 8, "m_ready": 1}.items()}
    result.update({name: ("output", bits) for name, bits in {
        "s_ready": 1, "m_valid": 1, "m_data": width, "m_keep": width // 8,
        "m_last": 1, "m_status": 2, "m_seq": 8, "m_channel": 8, "m_epoch": 8, "m_sum": 16}.items()})
    return result


def validate_interface(work: Path, width: int) -> None:
    """Check emitted RTLIL declarations, never infer from compiler errors."""
    actual = {}
    found_module = False
    active = False
    for line in (work / "source.il").read_text(encoding="utf-8").splitlines():
        if line.startswith("module "):
            active = line == "module \\capture_bridge"
            found_module |= active
        elif line == "end":
            active = False
        if active and line.strip().startswith("wire "):
            fields = line.split()
            directions = [x for x in ("input", "output") if x in fields]
            if directions:
                if len(directions) != 1 or not fields[-1].startswith("\\"):
                    raise NativeError("unsupported RTLIL port declaration")
                bits = int(fields[fields.index("width") + 1]) if "width" in fields else 1
                actual[fields[-1][1:]] = (directions[0], bits)
    if not found_module:
        raise NativeError("source RTLIL is missing its expected top module")
    if actual != expected_ports(width):
        raise NativeError("capture_bridge ports differ from documented names/directions/widths: "
                          + json.dumps({"expected": expected_ports(width), "actual": actual}, sort_keys=True),
                          "candidate_interface", "interface")


def file_binding(path: Path) -> dict[str, object]:
    return {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "bytes": path.stat().st_size}


def validate_preservation_receipt(work: Path, args: argparse.Namespace, helpers: dict[str, str]) -> dict:
    """Validate result provenance and completeness, without repeating proof math."""
    proof = work / "proof"
    report = json.loads((proof / "preservation.json").read_text(encoding="utf-8"))
    config = {"width": args.width, "max_bytes": args.max_bytes, "api": args.api}
    inputs = {name: file_binding(work / name) for name in
              ("source.il", "normalized.il", "model.cc", "build.ys", "candidate.sv")}
    proof_helpers = {name: value for name, value in helpers.items()
                     if name not in ("run_native.py", "native_harness.cc")}
    expected_binding = {"configuration": config, "inputs": inputs, "helpers": proof_helpers}
    if (not isinstance(report, dict) or type(report.get("schema")) is not int or report.get("schema") != 1
            or report.get("kind") != "source_to_model_preservation" or report.get("status") != "proved"
            or report.get("candidate_failure") is not False or report.get("configuration") != config
            or report.get("binding") != expected_binding or report.get("helper_sha256") != proof_helpers):
        raise NativeError("preservation receipt identity or binding mismatch",
                          "infrastructure_unsupported_proof", "preservation")
    actual = {}
    for path in proof.rglob("*"):
        if path.is_symlink() or (not path.is_dir() and not path.is_file()):
            raise NativeError("nonregular preservation evidence", "infrastructure_unsupported_proof", "preservation")
        if path.is_file() and path.name != "preservation.json":
            actual[path.relative_to(proof).as_posix()] = file_binding(path)
    if report.get("artifacts") != actual:
        raise NativeError("preservation artifact binding mismatch", "infrastructure_unsupported_proof", "preservation")
    receipts = json.loads((proof / "partition_receipts.json").read_text(encoding="utf-8"))
    expected = receipts.get("expected_parts") if isinstance(receipts, dict) else None
    if (type(expected) is not int or expected <= 0 or receipts.get("complete") is not True
            or type(receipts.get("proved_parts")) is not int or type(report.get("proved_parts")) is not int
            or type(report.get("expected_parts")) is not int
            or receipts.get("proved_parts") != expected or report.get("proved_parts") != expected
            or report.get("expected_parts") != expected):
        raise NativeError("preservation partition receipt is incomplete", "infrastructure_unsupported_proof", "preservation")
    check_capacity(work)
    remaining()
    return report


def load_stimulus(path: Path, width: int) -> list[dict[str, int]]:
    if path.stat().st_size > 2 * 1024 * 1024:
        raise NativeError("stimulus exceeds 2 MiB")
    limits = {key: 1 for key in FIELDS}
    limits.update(s_data=(1 << width) - 1, s_keep=(1 << (width // 8)) - 1,
                  s_seq=255, s_channel=255)
    rows = []
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError as exc:
                raise NativeError(f"stimulus line {number}: invalid JSON") from exc
            if not isinstance(row, dict) or set(row) - set(FIELDS):
                raise NativeError(f"stimulus line {number}: expected an object with only documented input fields")
            actual = {key: row.get(key, 0) for key in FIELDS}
            for key, value in actual.items():
                if type(value) is not int or not 0 <= value <= limits[key]:
                    raise NativeError(f"stimulus line {number}: {key} out of range or not an integer")
            rows.append(actual)
    if not rows:
        raise NativeError("stimulus has no cycle rows")
    return rows


def write_text(path: Path, value: str) -> None:
    path.write_text(value, encoding="utf-8")


def make_scripts(work: Path, args: argparse.Namespace) -> None:
    # Fixed filenames keep candidate-controlled paths outside the Yosys command language.
    lower = ("read_verilog -sv candidate.sv\n"
             f"hierarchy -check -top capture_bridge -chparam DATA_W {args.width} "
             f"-chparam MAX_BYTES {args.max_bytes} -chparam API {args.api}\n"
             "proc\nflatten\nopt\nmemory -nomap\nopt\ncheck -assert\n"
             "select -assert-none t:$dlatch t:$adlatch t:$dlatchsr\n"
             "write_rtlil source.il\n")
    if args.synth or args.equivalence:
        lower += ("synth -top capture_bridge -noalumacc -run coarse:coarse\n"
                  "check -assert\nwrite_rtlil normalized.il\nwrite_verilog -noattr normalized.v\n")
    lower += "write_cxxrtl model.cc\n" if args.synth else "design -reset\nread_rtlil source.il\nwrite_cxxrtl model.cc\n"
    write_text(work / "build.ys", lower)

def translate_trace(work: Path, args: argparse.Namespace) -> tuple[int, int, int]:
    epoch = 0
    reset_held = False
    cycles = inputs = outputs = 0
    stimulus = load_stimulus(args.stimulus, args.width)
    position = 0
    pattern = args.ready_pattern.replace(",", "")
    output_limits = {name: (1 << bits) - 1 for name, (direction, bits)
                     in expected_ports(args.width).items() if direction == "output"}
    with (work / "rows.txt").open() as source, (work / "rows.jsonl").open("w", encoding="utf-8") as rows, (work / "capture.jsonl").open("w", encoding="utf-8") as capture:
        for line in source:
            values = [int(token) for token in line.split()]
            if len(values) != len(TRACE_FIELDS):
                raise NativeError("native trace has an invalid column count")
            row = dict(zip(TRACE_FIELDS, values))
            if (cycles >= args.max_cycles or position >= len(stimulus)
                    or row["cycle"] != cycles or row["stimulus_index"] != position):
                raise NativeError("native trace has inconsistent cycle or stimulus indices")
            offered = dict(stimulus[position])
            if pattern:
                offered["m_ready"] = int(pattern[cycles % len(pattern)])
            if any(row[key] != offered[key] for key in FIELDS):
                raise NativeError("native trace inputs differ from the supplied stimulus")
            if any(not 0 <= row[key] <= limit for key, limit in output_limits.items()):
                raise NativeError("native trace output value exceeds a declared port width")
            if row["rst"] and not reset_held:
                epoch = (epoch + 1) % 256
                capture.write(json.dumps({"kind": "reset", "epoch": epoch}, separators=(",", ":")) + "\n")
            reset_held = bool(row["rst"])
            row["epoch"] = epoch
            row["s_fire"] = int(not row["rst"] and row["s_valid"] and row["s_ready"])
            row["m_fire"] = int(not row["rst"] and row["m_valid"] and row["m_ready"])
            if row["m_fire"]:
                beat = {"kind": "beat"}
                beat.update({key: row["m_" + key] for key in ("data", "keep", "last", "status", "seq", "channel", "epoch", "sum")})
                capture.write(json.dumps(beat, separators=(",", ":")) + "\n")
            rows.write(json.dumps(row, separators=(",", ":")) + "\n")
            cycles += 1
            inputs += row["s_fire"]
            outputs += row["m_fire"]
            if not args.flow or row["rst"] or not row["s_valid"] or row["s_ready"]:
                position += 1
            if cycles % 128 == 0:
                rows.flush()
                capture.flush()
                remaining()
                check_capacity(work)
    if cycles == 0 or position != len(stimulus):
        raise NativeError("native trace is empty or ended before all stimulus rows were consumed")
    return cycles, inputs, outputs


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--rtl", type=Path, required=True)
    result.add_argument("--stimulus", type=Path, required=True)
    result.add_argument("--out", type=Path, required=True)
    result.add_argument("--width", type=int, choices=(32, 64), default=32)
    result.add_argument("--max-bytes", type=int, default=32)
    result.add_argument("--api", type=int, choices=(1, 2), default=2)
    result.add_argument("--flow", action="store_true", help="hold each valid offer until an actual input handshake")
    result.add_argument("--ready-pattern", default="", help="comma-separated 0/1 pattern, repeated by actual cycle")
    result.add_argument("--max-cycles", type=int, default=20000)
    result.add_argument("--synth", action="store_true", help="simulate the netlist after Yosys coarse synthesis normalization")
    result.add_argument("--equivalence", action="store_true", help="prove complete supported state-boundary synthesis preservation, not protocol correctness")
    return result


def validate_arguments(args: argparse.Namespace) -> list[str]:
    if not 1 <= args.max_bytes <= 256 or not 1 <= args.max_cycles <= 20000:
        raise NativeError("max-bytes must be 1..256 and max-cycles 1..20000", "invalid_invocation")
    if args.api == 1 and args.width != 32:
        raise NativeError("API1 requires width 32", "invalid_invocation")
    pieces = args.ready_pattern.split(",") if args.ready_pattern else []
    if any(value not in ("0", "1") for value in pieces):
        raise NativeError("ready-pattern must contain only comma-separated 0 and 1", "invalid_invocation")
    if len(pieces) > 20000:
        raise NativeError("ready-pattern exceeds the maximum cycle count", "invalid_invocation")
    return pieces


def execute(args: argparse.Namespace) -> int:
    global ACTIVE_STAGE
    pieces = validate_arguments(args)
    if args.rtl.stat().st_size > 1024 * 1024:
        raise NativeError("RTL exceeds 1 MiB", "invalid_invocation")
    stimulus = load_stimulus(args.stimulus, args.width)
    if len(stimulus) > args.max_cycles:
        raise NativeError("stimulus row count exceeds max-cycles before any RTL stall", "invalid_invocation")
    yosys = os.environ.get("CAPTURE_YOSYS", str(YOSYS_ROOT / "bin/yosys"))
    if not Path(yosys).is_absolute():
        resolved_yosys = shutil.which(yosys)
        if resolved_yosys is None:
            raise NativeError("CAPTURE_YOSYS executable was not found")
        yosys = str(Path(resolved_yosys).resolve())
    cxx = os.environ.get("CAPTURE_CXX", "/usr/bin/clang++")
    include = os.environ.get("CAPTURE_CXXRTL_INCLUDE", str(YOSYS_ROOT / "share/yosys/include/backends/cxxrtl/runtime"))
    helpers = Path(__file__).resolve().parent
    summary = {"engine": "Yosys CXXRTL", "variant": "coarse-synthesized" if args.synth else "source-lowered",
               "source_lowering": "proc; flatten; opt; memory -nomap; opt",
               "normalization": "synth -top capture_bridge -noalumacc -run coarse:coarse" if args.synth or args.equivalence else "not_requested",
               "width": args.width, "max_bytes": args.max_bytes, "api": args.api,
               "flow": args.flow, "ready_pattern": args.ready_pattern, "max_cycles": args.max_cycles,
               "rtl_sha256": hashlib.sha256(args.rtl.read_bytes()).hexdigest(),
               "stimulus_sha256": hashlib.sha256(args.stimulus.read_bytes()).hexdigest(),
               "helper_sha256": {n: hashlib.sha256((helpers / n).read_bytes()).hexdigest() for n in HELPERS},
               "synthesis_preservation": "not_requested", "protocol_correctness": "not_checked",
               "compiler_cpu_wall_seconds": COMPILER_SECONDS, "whole_wall_seconds": 270 if args.equivalence else 135,
               "other_stage_cpu_soft_wall_seconds": PROCESS_SECONDS,
               "native_address_space_soft_hard_bytes": NATIVE_ADDRESS_SPACE_BYTES,
               "proof_address_space_soft_hard_bytes": PROOF_ADDRESS_SPACE_BYTES,
               "source_budget_bytes": LIMIT_BYTES, "proof_budget_bytes": PROOF_BYTES, "proof_file_limit": PROOF_FILES,
               "other_stage_cpu_hard_seconds": PROCESS_SECONDS + 1}
    if args.equivalence:
        summary["preservation_method"] = "complete source-derived state-boundary grouped SAT"
        summary["preservation_scope"] = "all supported state, initialization, clock, definedness, and output obligations; no protocol claim"
    started = time.monotonic()
    caught = None
    with tempfile.TemporaryDirectory(prefix=".native-", dir=args.out) as temporary:
        work = Path(temporary)
        try:
            shutil.copyfile(args.rtl, work / "candidate.sv")
            shutil.copyfile(helpers / "native_harness.cc", work / "harness.cc")
            write_text(work / "stimulus.txt", "".join(" ".join(str(row[key]) for key in FIELDS) + "\n" for row in stimulus))
            make_scripts(work, args)
            run_process([yosys, "-s", "build.ys"], work, "yosys.log")
            validate_interface(work, args.width)
            if args.equivalence:
                summary["synthesis_preservation"] = "inconclusive"
                # Translate RTL once and reserve compiler/simulator/export time.
                proof_seconds = min(135.0, remaining() - 95.0)
                if proof_seconds <= 0:
                    raise NativeError("insufficient whole-invocation budget for proof and native stages")
                try:
                    run_process([sys.executable, "-I", str(helpers / "preservation.py"),
                                 "--work", str(work.resolve()), "--seconds", str(proof_seconds),
                                 "--width", str(args.width), "--max-bytes", str(args.max_bytes),
                                 "--api", str(args.api), "--yosys", yosys], work, "proof.log",
                                wall=proof_seconds + 2, cpu=100, hard_cpu=101)
                except NativeError as exc:
                    kind = exc.kind if exc.kind == "infrastructure_capacity" else "infrastructure_unsupported_proof"
                    raise NativeError(str(exc), kind, "preservation") from exc
                validate_preservation_receipt(work, args, summary["helper_sha256"])
                summary["synthesis_preservation"] = "proved"
                summary["preservation_receipt"] = "proof/preservation.json"
            run_process([cxx, "-std=c++14", "-O0", "-DCXXRTL_NDEBUG", "-I" + include,
                         "-I" + str(YOSYS_ROOT / "share/yosys/include"), "harness.cc", "-o", "native_sim"],
                        work, "compile.log")
            run_process([str(work.resolve() / "native_sim"), "stimulus.txt", "rows.txt",
                         str(int(args.flow)), str(args.max_cycles), "".join(pieces), str(args.width)],
                        work, "simulate.log")
            (work / "native_sim").unlink()
            ACTIVE_STAGE = "trace"
            cycles, inputs, outputs = translate_trace(work, args)
            (work / "rows.txt").unlink()
            remaining()
            check_capacity(work)
            summary.update(status="completed", cycles=cycles, input_handshakes=inputs, output_handshakes=outputs)
        except (NativeError, OSError, ValueError) as exc:
            caught = exc
            summary.update(status="failed", error=str(exc),
                           failure_kind=exc.kind if isinstance(exc, NativeError) else "infrastructure_tool",
                           native_reason=exc.native_reason if isinstance(exc, NativeError) else None,
                           failed_stage=exc.stage if isinstance(exc, NativeError) else ACTIVE_STAGE)
        finally:
            ACTIVE_STAGE = "export"
            summary.update(stage_metrics=STAGE_RESULTS, elapsed_seconds=time.monotonic() - started)
            metrics_text = json.dumps(STAGE_RESULTS, sort_keys=True, indent=2) + "\n"
            # Account for metadata itself, including a long but valid ready
            # pattern, before admitting complete artifact files.
            metadata_reserve = len(metrics_text.encode()) + len(json.dumps(summary, sort_keys=True, indent=2).encode()) + 65536
            omitted = []
            retained = 0
            for name in ROOT_ARTIFACTS:
                src = work / name
                if not src.exists() or (name in ("rows.jsonl", "capture.jsonl") and summary.get("status") != "completed"):
                    continue
                size = src.stat().st_size
                if retained + size > LIMIT_BYTES - metadata_reserve:
                    omitted.append({"name": name, "bytes": size})
                    continue
                os.replace(src, args.out / name)
                retained += size
            proof = work / "proof"
            if proof.exists():
                proof_bytes, proof_omitted = export_proof(proof, args.out / "proof")
                summary["retained_proof_bytes"] = proof_bytes
                if proof_omitted:
                    summary.update(status="failed", failure_kind="infrastructure_capacity", failed_stage="export",
                                   synthesis_preservation="inconclusive", error="proof evidence exceeded retained capacity",
                                   omitted_proof_artifacts=proof_omitted)
                    caught = NativeError(summary["error"], "infrastructure_capacity")
            if omitted:
                summary.update(status="failed", failure_kind="infrastructure_capacity", failed_stage="export",
                               error="complete root artifacts did not fit source budget", omitted_artifacts=omitted)
                caught = NativeError(summary["error"], "infrastructure_capacity")
            if time.monotonic() >= DEADLINE:
                summary.update(status="failed", failure_kind="infrastructure_tool", failed_stage="export",
                               error="whole invocation deadline exhausted during export")
                caught = NativeError(summary["error"])
            if summary.get("status") != "completed":
                for name in ("rows.jsonl", "capture.jsonl"):
                    (args.out / name).unlink(missing_ok=True)
            write_text(args.out / "stage_metrics.json", metrics_text)
            write_text(args.out / "native.json", json.dumps(summary, sort_keys=True, indent=2) + "\n")
            summary["retained_source_bytes"] = source_size(args.out)
            summary["elapsed_seconds"] = time.monotonic() - started
            if time.monotonic() >= DEADLINE or source_size(args.out) >= LIMIT_BYTES:
                over_bytes = source_size(args.out) >= LIMIT_BYTES
                summary.update(status="failed", failure_kind="infrastructure_capacity" if over_bytes else "infrastructure_tool",
                               failed_stage="export", error="final evidence budget exhausted")
                caught = NativeError(summary["error"], summary["failure_kind"])
                for name in ("rows.jsonl", "capture.jsonl"):
                    (args.out / name).unlink(missing_ok=True)
            # Final byte count includes this receipt's own serialized length.
            for _ in range(4):
                encoded = json.dumps(summary, sort_keys=True, indent=2) + "\n"
                total = source_size(args.out) - (args.out / "native.json").stat().st_size + len(encoded.encode())
                if summary.get("retained_source_bytes") == total:
                    break
                summary["retained_source_bytes"] = total
            write_text(args.out / "native.json", json.dumps(summary, sort_keys=True, indent=2) + "\n")
    print(json.dumps(summary, sort_keys=True))
    if caught is not None:
        raise caught
    return 0


def main() -> int:
    global DEADLINE, ACTIVE_STAGE
    args = parser().parse_args()
    DEADLINE = time.monotonic() + (270 if args.equivalence else 135)
    ACTIVE_STAGE = "validation"
    STAGE_RESULTS.clear()
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    args.out.mkdir(parents=True, exist_ok=True)
    if any(args.out.iterdir()):
        raise NativeError("output directory must be fresh and empty; previous evidence was preserved",
                          "invalid_invocation")
    try:
        return execute(args)
    except (NativeError, OSError, ValueError) as exc:
        if not (args.out / "native.json").exists():
            write_text(args.out / "native.json", json.dumps({
                "engine": "Yosys CXXRTL", "status": "failed", "error": str(exc),
                "failure_kind": exc.kind if isinstance(exc, NativeError) else "infrastructure_tool",
                "failed_stage": exc.stage if isinstance(exc, NativeError) else ACTIVE_STAGE,
                "protocol_correctness": "not_checked", "stage_metrics": STAGE_RESULTS},
                sort_keys=True, indent=2) + "\n")
        raise


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (NativeError, OSError, ValueError) as error:
        print(f"run_native: {error}", file=sys.stderr)
        raise SystemExit(2)
