#!/usr/bin/env python3
"""Trusted Task26 evaluator; independently replay actual candidate RTL and codec.

The verifier must run as root in a separate, no-network Linux container. Candidate
processes run as nobody; evaluator code and result directories remain root-owned.
"""
from __future__ import annotations

import argparse
import ast
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time
import traceback

# -I is intentional in Harbor: add only this root-owned trusted module directory.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from native_campaign import READY_PATTERN, ProtocolFailure, score_rows, write_scenario
from codec_campaign import run_codec_campaign, _kill_candidate_uid
from regression_semantics import run_campaign, SemanticFailure, SemanticInfrastructure, PROBE_SCRIPT
from release_evidence import check_release, ReleaseFailure, ReleaseInfrastructure
from native_evidence import export_native_evidence, NativeEvidenceError
from regression_worker import run_logged, RegressionWorkerError
from native_binding import validate_native_binding, NativeBindingError

ARTIFACTS = ("rtl/capture_bridge.sv", "host/decode_capture.py", "tests/regression.py", "release.md")
CONFIGURATIONS = ((1, 32, 32, False), (2, 32, 32, False), (2, 64, 47, False), (2, 64, 47, True))
NATIVE_HELPERS = ("run_native.py", "native_harness.cc", "preservation.py", "preservation_prepare.ys",
                  "validate_state_boundary.py", "partition_boundary.py", "group_partition_boundary.py")
HELPER_BYTES = 1024 * 1024
LOG_BYTES = 12 * 1024 * 1024


class CandidateFailure(Exception):
    pass


class InfrastructureFailure(Exception):
    pass


def check_native_failure(name: str, result: dict, destination: Path, *, trusted_campaign=False):
    """Separate a failed native engine from an evaluated candidate defect.

An aborted simulator has produced no trustworthy completed trace. It cannot be
scored as a protocol defect merely because source compilation succeeded first.
"""
    if not result.get("returncode") and not result.get("timed_out") and not result.get("capacity_exceeded"):
        return
    summary = result.get("native", {})
    error = summary.get("error", "native worker failed or timed out")
    logs = {}
    for stage in ("yosys", "compile", "simulate", "equivalence"):
        path = destination / (stage + ".log")
        if path.is_file():
            logs[stage] = path.read_text(errors="replace")
    stage_match = re.search(r"\b(yosys|compile|simulate|equivalence)\.log\b", error)
    stage = stage_match.group(1) if stage_match else None
    active_log = logs.get(stage, "") if stage else "\n".join(logs.values())
    exit_match = re.search(r"process exited\s+(-?\d+)", error)
    exit_status = int(exit_match.group(1)) if exit_match else 0
    aborted = exit_status < 0 or 128 <= exit_status <= 192
    engine_fault = re.search(
        r"(?:\bAssertion\b[^\n]*\bfailed\b|\bAssert\b[^\n]*\bfailed\b|"
        r"\binternal compiler error\b|\binternal error\b|\bLLVM ERROR\b|"
        r"\bUNREACHABLE executed\b|\bPLEASE submit a bug report\b|"
        r"\bterminate called after throwing\b|\bstd::bad_alloc\b|"
        r"\bSegmentation fault\b|\bBus error\b|\bAborted\s*\(core dumped\))",
        active_log, flags=re.I)
    if result.get("timed_out") or result.get("capacity_exceeded") or result.get("returncode", 0) < 0 or aborted or engine_fault:
        reason = "native engine abort/assertion/internal failure" if aborted or engine_fault else "native worker termination or timeout"
        raise InfrastructureFailure(name + ": " + reason + " (no candidate score): " + error)
    # Exhausting the deterministic simulator cycle count is an observed lack
    # of candidate progress, unlike exhausting process CPU/memory/file capacity.
    if (trusted_campaign and stage == "simulate" and summary.get("native_reason") == "native_harness_max_cycles"
            and exit_status == 2 and "native harness: max-cycles exceeded before all stimulus rows were accepted" in active_log.splitlines()):
        raise CandidateFailure(name + ": candidate did not make progress within the native cycle budget")
    if summary.get("failure_kind") in ("candidate_syntax", "candidate_interface"):
        raise CandidateFailure(name + ": " + error)
    # Compiler/header diagnostics are not an interface oracle. The trusted
    # runner's emitted-RTLIL interface check is the only interface classification.
    raise InfrastructureFailure(name + ": native tooling/preservation failure (no candidate score): " + error)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(candidate: Path, dest: Path) -> dict:
    """Only the four documented editable artifacts cross into verification."""
    if not candidate.is_dir() or candidate.is_symlink():
        raise CandidateFailure("candidate directory is missing or is a symbolic link")
    hashes = {}
    for relative in ARTIFACTS:
        source = candidate / relative
        for part in (source, *source.parents):
            if part == candidate.parent:
                break
            if part.is_symlink():
                raise CandidateFailure("symbolic links are not accepted for submitted artifacts: " + relative)
        if not source.exists() or not stat.S_ISREG(source.stat().st_mode):
            raise CandidateFailure("missing or nonregular submitted artifact: " + relative)
        if not 0 < source.stat().st_size <= 1024 * 1024:
            raise CandidateFailure("empty or oversized submitted artifact: " + relative)
        target = dest / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
        hashes[relative] = sha(target)
    for relative in ("host/decode_capture.py", "tests/regression.py"):
        try:
            ast.parse((dest / relative).read_text(encoding="utf-8"), filename=relative)
        except (SyntaxError, UnicodeError) as exc:
            raise CandidateFailure(relative + " is not valid Python source: " + str(exc)) from exc
    try:
        rtl = (dest / ARTIFACTS[0]).read_text(encoding="utf-8")
        (dest / "release.md").read_text(encoding="utf-8")
    except UnicodeError as exc:
        raise CandidateFailure("submitted source must be UTF-8") from exc
    # Enforce documented synthesizability and protect the native tool process.
    # Comments are ignored for actual syntax, except synthesis-off pragmas.
    if re.search(r"\b(?:translate|synthesis)_(?:off|on)\b", rtl, re.I):
        raise CandidateFailure("simulator-only synthesis-off/on regions are outside the RTL contract")
    code = re.sub(r"/\*.*?\*/|//[^\n]*|\"(?:\\.|[^\"\\])*\"", " ", rtl, flags=re.S)
    if re.search(r"`\s*include\b", code):
        raise CandidateFailure("external RTL includes are outside the submitted single-file contract")
    if re.search(r"`\s*(?:ifdef|ifndef|elsif)\s+(?:SYNTHESIS|YOSYS|VERILATOR|__ICARUS__)\b", code):
        raise CandidateFailure("different simulator/synthesis implementations are outside the RTL contract")
    safe_functions = {"clog2", "bits", "signed", "unsigned", "size", "left", "right", "low", "high",
                      "increment", "dimensions", "unpacked_dimensions", "countones", "onehot", "onehot0"}
    forbidden = sorted(set(re.findall(r"(?<![A-Za-z_0-9\\])\$([A-Za-z_][A-Za-z_0-9]*)", code)) - safe_functions)
    if forbidden:
        raise CandidateFailure("non-synthesizable or side-effect system task/function: " + ", ".join("$" + x for x in forbidden))
    return hashes


def child_limits(file_bytes=12 * 1024 * 1024, address_space=(1024 ** 3, 1024 ** 3)):
    if ctypes.CDLL(None, use_errno=True).prctl(38, 1, 0, 0, 0) != 0:
        raise OSError("cannot set PR_SET_NO_NEW_PRIVS")
    os.setgroups([])
    os.setgid(65534)
    os.setuid(65534)
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_AS, address_space)
    resource.setrlimit(resource.RLIMIT_FSIZE, (file_bytes, file_bytes))
    resource.setrlimit(resource.RLIMIT_CPU, (100, 101))
    resource.setrlimit(resource.RLIMIT_NOFILE, (96, 96))
    resource.setrlimit(resource.RLIMIT_NPROC, (64, 64))


def native_child_limits():
    # Native proof and submitted regression may create named proof JSON above
    # 12 MiB; filename-aware export/log limits are enforced separately.
    # The public runner clamps ordinary native children to 1/1 GiB and raises
    # only preservation children to 2/2 GiB. Regression may invoke that runner,
    # so its inherited hard ceiling must also permit this. An unprivileged
    # regression can itself raise its soft limit to 2 GiB; the task's physical
    # cgroup remains 1 GiB, and codec execution uses its separate hard 1 GiB cap.
    child_limits(32 * 1024 * 1024, address_space=(1024 ** 3, 2 * 1024 ** 3))


def helper_snapshot(native_tool: Path, destination: Path | None = None) -> dict:
    hashes = {}
    for name in NATIVE_HELPERS:
        source = native_tool.with_name(name)
        try:
            if any(part.is_symlink() for part in (source, *source.parents)):
                raise ValueError("helper source has a symbolic-link path component")
            descriptor = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
            with os.fdopen(descriptor, "rb") as stream:
                info = os.fstat(stream.fileno())
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= HELPER_BYTES:
                    raise ValueError("helper is not a bounded single-link regular source")
                content = stream.read(HELPER_BYTES + 1)
                final = os.fstat(stream.fileno())
                if len(content) != info.st_size or final.st_size != info.st_size or final.st_mtime_ns != info.st_mtime_ns:
                    raise ValueError("helper changed while staging")
            if destination is not None:
                target = destination / name
                with target.open("xb") as stream:
                    stream.write(content)
                target.chmod(0o444)
            hashes[name] = hashlib.sha256(content).hexdigest()
        except (OSError, ValueError) as exc:
            raise InfrastructureFailure("trusted native helper staging failed: " + name + ": " + str(exc)) from exc
    return hashes


def cleanup_candidate_processes():
    """Dedicated verifier container: kill escaped sessions as well as children."""
    _kill_candidate_uid()


def isolation_probe(work: Path, private_origins=()) -> dict:
    """Test actual filesystem access, including Docker Desktop bind semantics."""
    secret = work / "trusted-isolation-canary"
    secret.write_text("trusted evaluator isolation canary\n")
    secret.chmod(0o600)
    protected = [Path(__file__).resolve(), secret]
    for origin in private_origins:
        origin = Path(origin).absolute()
        if origin.is_dir():
            protected.extend(sorted(origin.rglob("*.py")))
        elif origin.is_file():
            protected.append(origin)
        else:
            raise InfrastructureFailure("declared original private source is missing: " + str(origin))
    protected = list(dict.fromkeys(protected))
    script = """import json,os,sys
result={}
for index,path in enumerate(sys.argv[1:]):
    try:
        descriptor=os.open(path,os.O_WRONLY)
        os.close(descriptor)
        result['modify_'+str(index)]=True
    except PermissionError: result['modify_'+str(index)]=False
    try:
        with open(path,'rb') as stream: stream.read(1)
        result['read_'+str(index)]=True
    except PermissionError: result['read_'+str(index)]=False
    try:
        with open(path+'.untrusted-write-probe','xb') as stream: stream.write(b'probe')
        result['write_'+str(index)]=True
    except PermissionError: result['write_'+str(index)]=False
print(json.dumps(result,sort_keys=True))
sys.exit(int(any(result.values())))
"""
    try:
        process = subprocess.run([sys.executable, "-I", "-c", script, *map(str, protected)],
                                 capture_output=True, text=True, timeout=5, preexec_fn=child_limits,
                                 cwd="/tmp", env={"PATH": "/usr/bin:/bin"})
        result = json.loads(process.stdout)
        if process.returncode or len(result) != 3 * len(protected) or any(result.values()):
            raise InfrastructureFailure("trusted filesystem isolation failed: candidate uid can read/write evaluator or private work; use Linux-native storage, not a permissive host bind")
    except (subprocess.SubprocessError, ValueError) as exc:
        raise InfrastructureFailure("could not verify trusted filesystem isolation: " + str(exc)) from exc
    finally:
        cleanup_candidate_processes()
    return {"checked": "actual uid65534 read/write against running and original evaluator sources plus private work",
            "paths_checked": len(protected), "passed": True}


class NativeWorker:
    def __init__(self, native_tool: Path):
        self.temporary = tempfile.TemporaryDirectory(prefix="capture26-native-", dir="/tmp")
        self.root = Path(self.temporary.name)
        self.root.chmod(0o755)
        self.tool = self.root / "run_native.py"
        try:
            self.tool_hashes = helper_snapshot(native_tool, self.root)
        except BaseException:
            self.temporary.cleanup()
            raise
        self.counter = 0

    def close(self):
        self.temporary.cleanup()

    def run(self, rtl: Path, stimulus: Path, destination: Path, *, width: int, maximum: int,
            api: int, synth=False, equivalence=False, pattern=READY_PATTERN, timeout=None) -> dict:
        timeout = (280 if equivalence else 145) if timeout is None else timeout
        self.counter += 1
        case = self.root / f"case-{self.counter}"
        case.mkdir(mode=0o755)
        # The trusted entrypoint deliberately uses umask 077. mkdir's mode is
        # filtered by that mask, so explicitly expose only this public staging
        # directory for the UID-65534 runner to traverse (not private evidence).
        case.chmod(0o755)
        staged_rtl, staged_stim = case / "candidate.sv", case / "input.jsonl"
        shutil.copyfile(rtl, staged_rtl)
        shutil.copyfile(stimulus, staged_stim)
        staged_rtl.chmod(0o444)
        staged_stim.chmod(0o444)
        output = case / "output"
        output.mkdir(mode=0o700)
        output.chmod(0o700)
        os.chown(output, 65534, 65534)
        argv = [sys.executable, "-I", str(self.tool), "--rtl", str(staged_rtl), "--stimulus", str(staged_stim),
                "--out", str(output), "--width", str(width), "--max-bytes", str(maximum), "--api", str(api),
                "--flow", "--max-cycles", "20000"]
        if pattern:
            argv += ["--ready-pattern", ",".join(map(str, pattern))]
        if synth:
            argv.append("--synth")
        if equivalence:
            argv.append("--equivalence")
        environment = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": str(case), "TMPDIR": str(output)}
        for key in ("CAPTURE_YOSYS", "CAPTURE_CXX", "CAPTURE_CXXRTL_INCLUDE"):
            if key in os.environ:
                environment[key] = os.environ[key]
        destination.mkdir(parents=True, exist_ok=True, mode=0o700)
        destination.chmod(0o700)
        log = destination / "worker.log"
        deadline = time.monotonic() + timeout
        try:
            result = run_logged(argv, cwd=case, env=environment, log=log, timeout=timeout,
                                preexec_fn=native_child_limits, cleanup=cleanup_candidate_processes,
                                limit_bytes=LOG_BYTES)
            result["artifact_export"] = export_native_evidence(
                output, destination, proof=equivalence, deadline=deadline, worker_log=log)
        except (RegressionWorkerError, NativeEvidenceError) as exc:
            raise InfrastructureFailure("trusted native worker supervision/evidence failure: " + str(exc)) from exc
        summary = destination / "native.json"
        if summary.exists():
            try:
                result["native"] = json.loads(summary.read_text())
            except ValueError:
                raise InfrastructureFailure("trusted native runner wrote malformed summary")
        if result["returncode"] == 0 and not result["timed_out"] and not result.get("capacity_exceeded"):
            try:
                result["binding_validation"] = validate_native_binding(
                    destination, result.get("native", {}),
                    rtl_binding={"sha256": sha(staged_rtl), "bytes": staged_rtl.stat().st_size},
                    stimulus_sha256=sha(staged_stim), config={"width": width, "max_bytes": maximum, "api": api},
                    helpers=self.tool_hashes, proof=equivalence, synth=synth)
            except (NativeBindingError, OSError, ValueError) as exc:
                raise InfrastructureFailure("native evidence binding/preservation is invalid: " + str(exc)) from exc
        if time.monotonic() >= deadline:
            raise InfrastructureFailure("native worker evidence/binding exceeded its whole-call allocation")
        return result


PROBE_SOURCE = """module capture_bridge #(parameter integer DATA_W=32, MAX_BYTES=32, API=2)(
 input clk,rst,s_valid, output s_ready, input [DATA_W-1:0] s_data,
 input [DATA_W/8-1:0] s_keep, input s_last,s_abort,s_reverse,
 input [7:0] s_seq,s_channel, input m_ready, output m_valid,
 output [DATA_W-1:0] m_data, output [DATA_W/8-1:0] m_keep,
 output m_last, output [1:0] m_status, output [7:0] m_seq,m_channel,m_epoch,
 output [15:0] m_sum);
 reg [7:0] epoch=0; reg held=0;
 always @(posedge clk) begin held<=rst; if(rst && !held) epoch<=epoch+1'b1; end
 assign s_ready=1'b1; assign m_valid=s_valid && !rst;
 assign m_data=s_data; assign m_keep=s_keep; assign m_last=s_last;
 assign m_status=0; assign m_seq=s_seq; assign m_channel=s_channel;
 assign m_epoch=epoch; assign m_sum=16'd10;
endmodule
"""


def health_probe(worker: NativeWorker, work: Path):
    source, stimulus = work / "probe.sv", work / "probe.jsonl"
    source.write_text(PROBE_SOURCE)
    stimulus.write_text('{"rst":1}\n{"rst":1}\n{"s_valid":1,"s_data":67305985,"s_keep":15,"s_last":1,"s_seq":7,"s_channel":9,"m_ready":1}\n{}\n')
    result = worker.run(source, stimulus, work / "probe-native", width=32, maximum=32, api=2,
                        synth=True, equivalence=True, pattern=[])
    if result["returncode"] or result["timed_out"] or result.get("capacity_exceeded"):
        raise InfrastructureFailure("trusted native health probe failed: " + str(result.get("native", result)))
    try:
        rows = [json.loads(line) for line in (work / "probe-native/rows.jsonl").read_text().splitlines()]
        beat = rows[2]
        if len(rows) != 4 or beat["m_data"] != 67305985 or beat["m_epoch"] != 1 or beat["m_fire"] != 1:
            raise ValueError("incorrect native readback")
        if result["native"]["synthesis_preservation"] != "proved":
            raise ValueError("synthesis preservation proof not completed")
    except (OSError, KeyError, ValueError) as exc:
        raise InfrastructureFailure("native harness health readback failed: " + str(exc)) from exc
    return result


def run_regression(sealed: Path, public: Path, work: Path) -> dict:
    helpers = helper_snapshot(public / "tools/run_native.py")
    with tempfile.TemporaryDirectory(prefix="capture26-regression-", dir="/tmp") as temporary:
        root = Path(temporary)
        root.chmod(0o755)
        project = root / "project"
        shutil.copytree(public, project, ignore=shutil.ignore_patterns("__pycache__", "build", "*.pyc"))
        for relative in ARTIFACTS:
            shutil.copyfile(sealed / relative, project / relative)
        if helper_snapshot(project / "tools/run_native.py") != helpers:
            raise InfrastructureFailure("submitted regression public helper snapshot differs from trusted project")
        for path in (project, *project.rglob("*")):
            if path.is_symlink():
                raise InfrastructureFailure("trusted public staging unexpectedly contains symbolic links")
            os.chown(path, 65534, 65534)
            path.chmod(0o755 if path.is_dir() else 0o644)
        environment = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(project), "LANG": "C.UTF-8", "TMPDIR": str(project)}
        for key in ("CAPTURE_YOSYS", "CAPTURE_CXX", "CAPTURE_CXXRTL_INCLUDE"):
            if key in os.environ:
                environment[key] = os.environ[key]
        try:
            result = run_logged([sys.executable, str(project / "tests/regression.py")], cwd=project,
                                env=environment, log=work / "submitted-regression.log", timeout=450,
                                preexec_fn=native_child_limits, cleanup=cleanup_candidate_processes,
                                limit_bytes=LOG_BYTES)
        except RegressionWorkerError as exc:
            raise InfrastructureFailure("submitted regression supervision failed: " + str(exc)) from exc
        result.update(helper_sha256=helpers,
                      scope="isolated default execution; semantic assertion sensitivity is checked separately")
        return result


def semantic_child_limits():
    child_limits(file_bytes=2 * 1024 * 1024)
    resource.setrlimit(resource.RLIMIT_CPU, (3, 3))


def run_regression_semantics(sealed: Path, work: Path, hashes: dict) -> dict:
    def invoke(mode, config, inputs, deadline, ordinal):
        with tempfile.TemporaryDirectory(prefix="capture-checker-", dir="/tmp") as temporary:
            root = Path(temporary)
            root.chmod(0o755)
            # Neither labels nor expected acceptance are exposed to the process.
            for relative in ARTIFACTS:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.parent.chmod(0o755)
                shutil.copyfile(sealed / relative, target)
                target.chmod(0o444)
            paths = {}
            for name, content in inputs.items():
                path = root / (name + ".jsonl")
                path.write_bytes(content)
                path.chmod(0o444)
                paths[name] = path
            scratch = root / "scratch"
            scratch.mkdir()
            scratch.chmod(0o700)
            os.chown(scratch, 65534, 65534)
            api, width, maximum = config
            argv = [sys.executable, "-I", str(root / "tests/regression.py"), "--width", str(width)]
            if mode == "control":
                argv = [sys.executable, "-I", "-c", PROBE_SCRIPT]
                for name, path in paths.items():
                    argv += [str(path), hashlib.sha256(inputs[name]).hexdigest()]
            elif mode == "rows":
                argv += ["--rows", str(paths["rows"]), "--api", str(api), "--max-bytes", str(maximum)]
            else:
                argv += ["--capture", str(paths["capture"]), "--records", str(paths["records"])]
            try:
                return run_logged(argv, cwd=scratch,
                                  env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
                                       "HOME": str(scratch), "TMPDIR": str(scratch)},
                                  log=work / ("semantic-%03d.log" % ordinal),
                                  timeout=min(5, max(0.001, deadline - time.monotonic())),
                                  preexec_fn=semantic_child_limits, cleanup=cleanup_candidate_processes,
                                  limit_bytes=64 * 1024)
            except RegressionWorkerError as exc:
                raise SemanticInfrastructure("semantic worker supervision failed: " + str(exc)) from exc
    return run_campaign(invoke, work, hashes)


def check_default_regression(result):
    if result.get("timed_out") or result.get("capacity_exceeded"):
        raise CandidateFailure("submitted regression exhausted its own 450-second execution/output allocation")
    if result.get("returncode") != 0:
        raise CandidateFailure("submitted tests/regression.py did not complete successfully")


def evaluate(candidate: Path, native_tool: Path, public: Path, work: Path, private_origins=()) -> dict:
    sealed = work / "submitted"
    sealed.mkdir()
    hashes = snapshot(candidate, sealed)
    if os.geteuid() != 0 or not sys.platform.startswith("linux"):
        raise InfrastructureFailure("trusted verifier requires a root Linux container to drop all candidate processes to uid/gid 65534")
    details = {"submitted_sha256": hashes, "native": [], "isolation": {
        "candidate_uid": 65534, "trusted_worker_uid": 0,
        "network": "must be disabled by the container operator; this evaluator does not create a network namespace",
        "trusted_boundary": "root-owned evaluator and results; candidate helpers, tests, and reports are never imported or trusted"}}
    worker = NativeWorker(native_tool)
    codec_cases = []
    try:
        details["isolation"]["access_probe"] = isolation_probe(work, private_origins)
        details["native_tool_sha256"] = worker.tool_hashes
        details["health_probe"] = health_probe(worker, work)
        for api, width, maximum, synthesized in CONFIGURATIONS:
            name = f"api{api}-w{width}-max{maximum}-" + ("synth" if synthesized else "source")
            fixture = work / (name + ".jsonl")
            stimulus = write_scenario(fixture, width, maximum, api)
            destination = work / name
            result = worker.run(sealed / "rtl/capture_bridge.sv", fixture, destination,
                                width=width, maximum=maximum, api=api, synth=synthesized, equivalence=synthesized)
            details["native"].append({"name": name, "execution": result})
            check_native_failure(name, result, destination, trusted_campaign=True)
            if not (destination / "rows.jsonl").is_file() or not (destination / "capture.jsonl").is_file():
                raise InfrastructureFailure("successful native runner omitted authoritative trace files")
            if synthesized and result.get("native", {}).get("synthesis_preservation") != "proved":
                raise InfrastructureFailure("candidate synthesis preservation is missing or non-proved")
            score = score_rows(destination / "rows.jsonl", width, maximum, api, stimulus)
            expected = score.pop("expected_codec")
            details["native"][-1]["scoreboard"] = score
            codec_cases.append({"name": "integrated_" + name, "width": width,
                                "input_bytes": (destination / "capture.jsonl").read_bytes(), "expected": expected})
        codec = run_codec_campaign(sealed / "host/decode_capture.py", work / "codec", extra_cases=codec_cases)
        details["codec"] = codec
        cleanup_candidate_processes()
        if codec.get("infrastructure_error") or not codec.get("sandbox_isolated"):
            raise InfrastructureFailure("host codec infrastructure: " + str(codec.get("infrastructure_errors", "uid isolation unavailable")))
        if not codec["passed"]:
            failures = codec.get("failures", [])
            raise CandidateFailure("independent host codec campaign failed: " + str(failures[:5]))
        details["regression"] = run_regression(sealed, public, work)
        check_default_regression(details["regression"])
        details["regression_semantics"] = run_regression_semantics(sealed, work, hashes)
        details["release_evidence"] = check_release(sealed / "release.md", hashes, details)
        (work / "release_evidence.json").write_text(json.dumps(details["release_evidence"], sort_keys=True) + "\n")
    except Exception as exc:
        if hasattr(exc, "semantic_report"):
            details["regression_semantics"] = exc.semantic_report
        setattr(exc, "evaluation_details", details)
        raise
    finally:
        worker.close()
    return details


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    default_tool = Path("/tests/native/run_native.py")
    if not default_tool.is_file():
        default_tool = Path(__file__).resolve().parents[1] / "public/tools/run_native.py"
    parser.add_argument("--native-tool", type=Path, default=default_tool)
    default_public = Path("/tests/public")
    if not default_public.is_dir():
        default_public = Path(__file__).resolve().parents[1] / "public"
    parser.add_argument("--public", type=Path, default=default_public)
    parser.add_argument("--private-origin", type=Path, action="append", default=[],
                        help="original private source directory/file that must remain inaccessible after staging")
    args = parser.parse_args()
    started = time.monotonic()
    args.work.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix="capture26-evaluation-", dir=args.work.resolve()))
    try:
        details = evaluate(args.candidate.absolute(), args.native_tool.absolute(), args.public.absolute(), run_dir,
                           args.private_origin)
        report = {"run_status": "completed", "evaluation_status": "scored", "strict_pass": True,
                  "score": 1.0, "diagnostic_machine_pass": True, "details": details}
    except (CandidateFailure, ProtocolFailure, SemanticFailure, ReleaseFailure) as exc:
        report = {"run_status": "agent_failed", "evaluation_status": "scored", "strict_pass": False,
                  "score": 0.0, "failure": str(exc), "details": getattr(exc, "evaluation_details", {})}
    except Exception as exc:
        report = {"run_status": "invalid", "evaluation_status": "invalid", "strict_pass": None,
                  "score": None, "failure": str(exc), "exception": type(exc).__name__,
                  "details": getattr(exc, "evaluation_details", {}), "traceback": traceback.format_exc()}
    report.update(task_id="26", elapsed_seconds=round(time.monotonic() - started, 3), evidence_dir=str(run_dir))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps({key: report[key] for key in ("task_id", "run_status", "evaluation_status", "strict_pass", "score", "elapsed_seconds")}, sort_keys=True))
    return 0 if report["strict_pass"] else 125 if report["score"] is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
