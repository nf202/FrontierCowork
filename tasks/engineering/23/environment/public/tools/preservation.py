#!/usr/bin/env python3
"""Bounded preservation proof over the native build's existing RTLIL pair.

A proof concerns source-to-normalized-model preservation, not protocol success.
No RTL is rebuilt and no reference implementation or fault control is used.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import resource
import signal
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
YOSYS = "/OpenROAD-flow-scripts/tools/install/yosys/bin/yosys"
PROOF_BYTES = 96 * 1024 * 1024
FILE_BYTES = 32 * 1024 * 1024
REPORT_RESERVE = 512 * 1024
MAX_FILES = 256
FIXED_FILES = 15  # Includes preservation.json and all possible fixed outputs.
HELPERS = ("preservation.py", "preservation_prepare.ys", "validate_state_boundary.py",
           "partition_boundary.py", "group_partition_boundary.py")
INPUTS = ("source.il", "normalized.il", "model.cc", "build.ys")
CHILDREN: set[int] = set()


class CapacityError(RuntimeError):
    pass


def digest(path):
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def file_binding(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"not a regular file: {path.name}")
    return {"sha256": digest(path), "bytes": info.st_size}


def inputs_binding(root):
    names = list(INPUTS)
    if (root / "candidate.sv").exists() or (root / "candidate.sv").is_symlink():
        names.append("candidate.sv")
    return {name: file_binding(root / name) for name in names}


def helper_binding():
    return {name: file_binding(HERE / name)["sha256"] for name in HELPERS}


def inventory(root):
    files = {}
    for path in root.rglob("*"):
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            continue
        if not stat.S_ISREG(info.st_mode):
            raise CapacityError("nonregular proof artifact")
        files[path.relative_to(root).as_posix()] = info.st_size
    return files


def capacity(root, reserve_report=True):
    files = inventory(root)
    if any(size >= FILE_BYTES for size in files.values()):
        return "per_file_output_budget"
    if len(files) > MAX_FILES - int(reserve_report):
        return "artifact_count_budget"
    if sum(files.values()) >= PROOF_BYTES - (REPORT_RESERVE if reserve_report else 0):
        return "aggregate_output_budget"
    return None


def kill_group(pid):
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def interrupted(signum, _frame):
    for pid in tuple(CHILDREN):
        kill_group(pid)
    raise RuntimeError(f"interrupted by signal {signum}")


def process_limits(seconds):
    cpu = max(1, math.ceil(seconds))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 1))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_BYTES, FILE_BYTES))


def run_stage(root, name, argv, log, seconds, deadline, append=False):
    began = time.monotonic()
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    budget = max(0.0, min(seconds, deadline - began))
    result = {"name": name, "argv": argv, "log": log,
              "wall_budget_seconds": budget, "stage_cap_seconds": seconds,
              "returncode": None, "signal": None, "timed_out": False,
              "limit_trigger": None, "status": "not_started"}
    process = None
    try:
        reason = capacity(root)
        if budget <= 0:
            result.update(limit_trigger="whole_proof_wall_budget", timed_out=True)
        elif reason:
            result["limit_trigger"] = reason
        else:
            with (root / log).open("ab" if append else "wb") as stream:
                process = subprocess.Popen(argv, cwd=root, stdout=stream, stderr=subprocess.STDOUT,
                                           start_new_session=True,
                                           preexec_fn=lambda: process_limits(budget))
                CHILDREN.add(process.pid)
                while process.poll() is None:
                    now = time.monotonic()
                    reason = ("whole_proof_wall_budget" if now >= deadline else
                              "stage_wall_budget" if now - began >= budget else capacity(root))
                    if reason:
                        result["limit_trigger"] = reason
                        result["timed_out"] = reason.endswith("wall_budget")
                        kill_group(process.pid)
                        process.wait(timeout=2)
                        break
                    time.sleep(0.025)
                # Check again after exit: a fast writer can finish between polls.
                result["limit_trigger"] = result["limit_trigger"] or capacity(root)
                now = time.monotonic()
                if now >= deadline or now - began >= budget:
                    result["limit_trigger"] = result["limit_trigger"] or (
                        "whole_proof_wall_budget" if now >= deadline else "stage_wall_budget")
                    result["timed_out"] = True
                result["returncode"] = process.returncode
                result["signal"] = -process.returncode if process.returncode < 0 else None
                if result["signal"] == signal.SIGXCPU:
                    result.update(limit_trigger="stage_cpu_budget", timed_out=True)
                elif result["signal"] == signal.SIGXFSZ:
                    result["limit_trigger"] = "per_file_output_budget"
                result["status"] = ("completed" if process.returncode == 0 and not result["limit_trigger"]
                                    else "limited" if result["limit_trigger"] else "failed")
    except Exception as exc:
        result.update(status="tool_error", error=f"{type(exc).__name__}: {exc}")
    finally:
        if process is not None:
            # Also close any descendant process group after the leader exits.
            kill_group(process.pid)
            if process.poll() is None:
                process.wait(timeout=2)
            CHILDREN.discard(process.pid)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        result.update(elapsed_seconds=time.monotonic() - began,
                      user_seconds=max(0, after.ru_utime - before.ru_utime),
                      system_seconds=max(0, after.ru_stime - before.ru_stime),
                      maxrss=after.ru_maxrss, maxrss_scope="cumulative_child_high_water",
                      maxrss_unit="bytes" if sys.platform == "darwin" else "KiB")
    return result


def load_grouping():
    spec = importlib.util.spec_from_file_location("preservation_grouping", HERE / "group_partition_boundary.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_text(path):
    return path.read_text(errors="replace") if path.is_file() else ""


def stage_failure(step, validation=False):
    if step.get("limit_trigger"):
        return "inconclusive"
    if validation and step.get("returncode") == 2:
        return "unsupported"
    return "tool_error"


def batch_status(root, step, receipts):
    if receipts["complete"] and step["status"] == "completed":
        return "proved"
    if step.get("limit_trigger"):
        return "inconclusive"
    logs = [read_text(root / "partition_batch.log")]
    logs += [read_text(root / "parts" / (entry["id"] + ".sat.log"))
             for entry in receipts["receipts"]]
    if any("SAT proof finished - model found: FAIL!" in log for log in logs):
        return "counterexample"
    if any("timeout" in log.lower() or "timed out" in log.lower() for log in logs):
        return "inconclusive"
    return "inconclusive" if step["status"] == "completed" else "tool_error"


def write_json(path, value):
    encoded = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    if len(encoded) >= FILE_BYTES:
        raise CapacityError("JSON artifact exceeds per-file budget")
    path.write_bytes(encoded)


def deadline_status(report, began, deadline):
    now = time.monotonic()
    report["elapsed_seconds"] = now - began
    if now >= deadline:
        report.update(status="inconclusive", limit_trigger="whole_proof_wall_budget")


def execute(args, report, deadline):
    root = args.work / "proof"
    report["binding"] = {"configuration": {"width": args.width, "max_bytes": args.max_bytes, "api": args.api},
                         "inputs": inputs_binding(args.work), "helpers": helper_binding()}
    report["helper_sha256"] = report["binding"]["helpers"]
    (root / "preservation_prepare.ys").write_bytes((HERE / "preservation_prepare.ys").read_bytes())
    prepare = run_stage(root, "boundary_prepare", [args.yosys, "-s", "preservation_prepare.ys"],
                        "boundary_prepare.log", 30, deadline)
    report["steps"].append(prepare)
    if prepare["status"] != "completed":
        report["status"] = stage_failure(prepare)
        return
    validate = run_stage(root, "boundary_validate_and_group_manifest",
                         [sys.executable, "-I", str(HERE / "group_partition_boundary.py"),
                          "--directory", str(root)], "boundary_prepare.log", 15, deadline, append=True)
    report["steps"].append(validate)
    if validate["status"] != "completed":
        report["status"] = stage_failure(validate, validation=True)
        return
    grouping = load_grouping()
    manifest = json.loads((root / "partition_manifest.json").read_text())
    grouping.validate_groups(manifest)
    after = json.loads((root / "boundary_after.json").read_text())
    checked = json.loads((root / "boundary_miter_checked.json").read_text())
    grouping.base.validate_manifest(manifest, after, checked)
    for name, key in (("partition_miter.json", "partition_miter_sha256"),
                      ("partition_batch.ys", "batch_script_sha256"),
                      ("boundary_validation.json", "boundary_certificate_sha256")):
        if digest(root / name) != manifest[key]:
            raise ValueError(f"manifest binding mismatch: {name}")
    report["manifest_counts"] = manifest["counts"]
    report["grouping"] = manifest["grouping"]
    report["required_artifact_capacity"] = FIXED_FILES + 3 * len(manifest["groups"])
    if report["required_artifact_capacity"] > MAX_FILES:
        report.update(status="inconclusive", limit_trigger="artifact_count_budget")
        return
    batch = run_stage(root, "partition_batch", [args.yosys, "-s", "partition_batch.ys"],
                      "partition_batch.log", 90, deadline)
    report["steps"].append(batch)
    receipts = grouping.collect_receipts(root, manifest, batch["status"] == "completed")
    write_json(root / "partition_receipts.json", receipts)
    report["proved_parts"] = receipts["proved_parts"]
    report["expected_parts"] = receipts["expected_parts"]
    report["status"] = batch_status(root, batch, receipts)
    if inputs_binding(args.work) != report["binding"]["inputs"] or helper_binding() != report["helper_sha256"]:
        report.update(status="tool_error", error="proof inputs or helper source changed during execution")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--seconds", type=float, required=True)
    parser.add_argument("--width", type=int, choices=(32, 64), required=True)
    parser.add_argument("--max-bytes", type=int, required=True)
    parser.add_argument("--api", type=int, choices=(1, 2), required=True)
    parser.add_argument("--yosys", default=YOSYS)
    args = parser.parse_args(argv)
    if not math.isfinite(args.seconds) or not 0 < args.seconds <= 135:
        parser.error("--seconds must be finite and in (0, 135]")
    if not 1 <= args.max_bytes <= 256 or (args.api == 1 and args.width != 32):
        parser.error("invalid max-bytes or API/width configuration")
    if not Path(args.yosys).is_absolute():
        parser.error("--yosys must be an absolute executable path")
    args.work = args.work.resolve(strict=True)
    root = args.work / "proof"
    root.mkdir(exist_ok=False)
    began = time.monotonic()
    deadline = began + args.seconds
    usage = resource.getrusage(resource.RUSAGE_SELF)
    report = {"schema": 1, "kind": "source_to_model_preservation", "status": "tool_error",
              "scope": "same initialization and complete total binary one-step state/output relation",
              "protocol_correctness": "not_evaluated", "candidate_failure": False,
              "configuration": {"width": args.width, "max_bytes": args.max_bytes, "api": args.api},
              "limits": {"wall_seconds": args.seconds, "boundary_prepare_seconds": 30,
                         "validation_and_manifest_seconds": 15, "partition_batch_seconds": 90,
                         "proof_bytes": PROOF_BYTES, "per_file_bytes": FILE_BYTES,
                         "proof_files": MAX_FILES, "report_reserve_bytes": REPORT_RESERVE},
              "steps": []}
    previous = {sig: signal.signal(sig, interrupted) for sig in (signal.SIGTERM, signal.SIGINT)}
    try:
        execute(args, report, deadline)
    except CapacityError as exc:
        report.update(status="inconclusive", error=str(exc), limit_trigger="output_budget")
    except Exception as exc:
        report.update(status="tool_error", error=f"{type(exc).__name__}: {exc}")
    finally:
        for pid in tuple(CHILDREN):
            kill_group(pid)
        for sig, handler in previous.items():
            signal.signal(sig, handler)
        deadline_status(report, began, deadline)
        current = resource.getrusage(resource.RUSAGE_SELF)
        report["orchestrator_user_seconds"] = max(0, current.ru_utime - usage.ru_utime)
        report["orchestrator_system_seconds"] = max(0, current.ru_stime - usage.ru_stime)
        try:
            limit = capacity(root)
            if limit:
                report.update(status="inconclusive", limit_trigger=limit)
            report["artifacts"] = {name: file_binding(root / name) for name in inventory(root)
                                   if name != "preservation.json"}
            report["retained_bytes_without_report"] = sum(item["bytes"] for item in report["artifacts"].values())
            deadline_status(report, began, deadline)
            write_json(root / "preservation.json", report)
            limit = capacity(root, reserve_report=False)
            if limit:
                report.update(status="inconclusive", limit_trigger=limit)
            # Include post-processing in the whole proof budget, not only subprocesses.
            deadline_status(report, began, deadline)
            write_json(root / "preservation.json", report)
        except Exception as exc:
            report.update(status="tool_error", finalization_error=f"{type(exc).__name__}: {exc}")
            deadline_status(report, began, deadline)
            write_json(root / "preservation.json", report)
    if time.monotonic() >= deadline:
        deadline_status(report, began, deadline)
        write_json(root / "preservation.json", report)
    print(json.dumps({"status": report["status"], "report": str(root / "preservation.json")}, sort_keys=True))
    return 0 if report["status"] == "proved" else 2


if __name__ == "__main__":
    raise SystemExit(main())
