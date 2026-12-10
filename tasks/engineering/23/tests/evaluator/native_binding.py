"""Validate copied native receipts against trusted invocation inputs.

Call only after candidate UID cleanup and the bounded, private evidence copy.
These checks establish receipt provenance and completeness. They do not repeat
SAT reasoning, import candidate code, or establish protocol correctness.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import stat


HELPERS = frozenset({
    "run_native.py", "native_harness.cc", "preservation.py", "preservation_prepare.ys",
    "validate_state_boundary.py", "partition_boundary.py", "group_partition_boundary.py",
})
PROOF_HELPERS = HELPERS - {"run_native.py", "native_harness.cc"}
INPUT_FILES = ("source.il", "normalized.il", "model.cc", "build.ys")
CONFIG_FIELDS = frozenset({"width", "max_bytes", "api"})
FILE_BYTES = 32 * 1024 * 1024
PROOF_BYTES = 96 * 1024 * 1024
MAX_PROOF_FILES = 256
CHUNK_BYTES = 64 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


class NativeBindingError(RuntimeError):
    """Missing, stale or incomplete trusted evidence: infrastructure failure."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise NativeBindingError(message)


def _same_json(actual, expected) -> bool:
    """JSON equality that does not equate booleans with integer counts."""
    if type(actual) is not type(expected):
        return False
    if isinstance(actual, dict):
        return (actual.keys() == expected.keys() and
                all(_same_json(actual[key], expected[key]) for key in actual))
    if isinstance(actual, list):
        return len(actual) == len(expected) and all(_same_json(a, b) for a, b in zip(actual, expected))
    return actual == expected


def _directory(path: Path) -> None:
    _require(stat.S_ISDIR(path.lstat().st_mode), "native binding directory is missing or linked: " + str(path))


def _identity(info) -> tuple:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns)


def _file(path: Path, *, json_bytes: bool = False):
    """Hash a bounded regular file in chunks; retain bytes only to parse JSON."""
    before = path.lstat()
    _require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= FILE_BYTES,
             "native binding file is nonregular or exceeds capacity: " + str(path))
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        opened = os.fstat(descriptor)
        _require(_identity(opened) == _identity(before), "native binding file changed before read: " + str(path))
        digest, count = hashlib.sha256(), 0
        content = bytearray() if json_bytes else None
        while True:
            chunk = os.read(descriptor, min(CHUNK_BYTES, FILE_BYTES - count + 1))
            if not chunk:
                break
            count += len(chunk)
            _require(count <= FILE_BYTES and count <= before.st_size,
                     "native binding file grew beyond its declared size: " + str(path))
            digest.update(chunk)
            if content is not None:
                content.extend(chunk)
        _require(count == before.st_size and _identity(before) == _identity(os.fstat(descriptor))
                 and _identity(before) == _identity(path.lstat()),
                 "native binding file changed during read: " + str(path))
        return {"sha256": digest.hexdigest(), "bytes": count}, content
    finally:
        os.close(descriptor)


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON key in native binding receipt: " + key)
        result[key] = value
    return result


def _invalid_constant(value):
    raise NativeBindingError("nonfinite JSON value in native binding receipt: " + value)


def _json(path: Path):
    binding, content = _file(path, json_bytes=True)
    document = json.loads(content.decode("utf-8"), object_pairs_hook=_unique_object,
                          parse_constant=_invalid_constant)
    return document, binding


def _hash(value) -> bool:
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def _binding(value) -> bool:
    return (isinstance(value, dict) and set(value) == {"sha256", "bytes"} and
            _hash(value["sha256"]) and type(value["bytes"]) is int and value["bytes"] >= 0)


def _proof_inventory(root: Path) -> dict:
    _directory(root)
    pending, directories, count, total = [root], 0, 0, 0
    artifacts = {}
    while pending:
        directory = pending.pop()
        directories += 1
        _require(directories <= MAX_PROOF_FILES, "native proof directory capacity exceeded")
        with os.scandir(directory) as entries:
            for entry in entries:
                info = entry.stat(follow_symlinks=False)
                path = Path(entry.path)
                if stat.S_ISDIR(info.st_mode):
                    _require(len(pending) + directories < MAX_PROOF_FILES,
                             "native proof directory capacity exceeded")
                    pending.append(path)
                    continue
                count += 1
                _require(count <= MAX_PROOF_FILES, "native proof file capacity exceeded")
                binding, _ = _file(path)
                total += binding["bytes"]
                _require(total <= PROOF_BYTES, "native proof aggregate capacity exceeded")
                relative = path.relative_to(root).as_posix()
                if relative != "preservation.json":
                    artifacts[relative] = binding
    return artifacts


def validate_native_binding(destination: Path, summary: dict, *, rtl_binding: dict,
                            stimulus_sha256: str, config: dict, helpers: dict,
                            proof: bool, synth: bool) -> dict:
    """Check copied receipts and exact input/helper bindings for one invocation."""
    try:
        destination = Path(destination)
        _directory(destination)
        _require(type(proof) is bool and type(synth) is bool, "native invocation flags must be booleans")
        _require(isinstance(config, dict) and set(config) == CONFIG_FIELDS and
                 all(type(value) is int and value > 0 for value in config.values()),
                 "native invocation configuration is invalid")
        _require(_binding(rtl_binding) and rtl_binding["bytes"] > 0, "native RTL binding is invalid")
        _require(_hash(stimulus_sha256), "native stimulus binding is invalid")
        _require(isinstance(helpers, dict) and set(helpers) == HELPERS and all(_hash(value) for value in helpers.values()),
                 "native helper binding must identify exactly seven trusted helpers")
        actual_summary, _ = _json(destination / "native.json")
        _require(isinstance(summary, dict) and _same_json(actual_summary, summary),
                 "copied native summary differs from the supplied receipt")
        _require(summary.get("status") == "completed", "native summary does not report completion")
        _require(all(type(summary.get(key)) is int and summary[key] == value for key, value in config.items()),
                 "native summary configuration mismatch")
        _require(summary.get("rtl_sha256") == rtl_binding["sha256"] and
                 summary.get("stimulus_sha256") == stimulus_sha256,
                 "native summary RTL or stimulus binding mismatch")
        _require(_same_json(summary.get("helper_sha256"), helpers), "native summary helper binding mismatch")
        variant = "coarse-synthesized" if synth else "source-lowered"
        _require(summary.get("variant") == variant, "native summary execution variant mismatch")
        result = {"status": "validated", "configuration": dict(config), "variant": variant,
                  "rtl_binding": dict(rtl_binding), "stimulus_sha256": stimulus_sha256,
                  "helper_sha256": dict(helpers), "synthesis_preservation": summary.get("synthesis_preservation")}
        if not proof:
            _require(summary.get("synthesis_preservation") == "not_requested" and
                     "preservation_receipt" not in summary,
                     "native summary claims an unrequested preservation result")
            return result
        _require(summary.get("synthesis_preservation") == "proved" and
                 summary.get("preservation_receipt") == "proof/preservation.json",
                 "native summary lacks the required preservation receipt")
        proof_root = destination / "proof"
        _directory(proof_root)
        report, receipt_file = _json(proof_root / "preservation.json")
        _require(isinstance(report, dict) and type(report.get("schema")) is int and report["schema"] == 1 and
                 report.get("kind") == "source_to_model_preservation" and report.get("status") == "proved" and
                 report.get("candidate_failure") is False and _same_json(report.get("configuration"), config),
                 "preservation receipt identity or configuration mismatch")
        inputs = {name: _file(destination / name)[0] for name in INPUT_FILES}
        inputs["candidate.sv"] = dict(rtl_binding)
        proof_helpers = {name: value for name, value in helpers.items() if name in PROOF_HELPERS}
        expected_binding = {"configuration": config, "inputs": inputs, "helpers": proof_helpers}
        _require(_same_json(report.get("binding"), expected_binding) and
                 _same_json(report.get("helper_sha256"), proof_helpers),
                 "preservation receipt input or helper binding mismatch")
        actual_artifacts = _proof_inventory(proof_root)
        _require(_same_json(report.get("artifacts"), actual_artifacts), "preservation artifact binding mismatch")
        receipts, _ = _json(proof_root / "partition_receipts.json")
        _require(isinstance(receipts, dict), "preservation partition receipt must be an object")
        expected = receipts.get("expected_parts")
        _require(type(expected) is int and expected > 0 and receipts.get("complete") is True and
                 type(receipts.get("proved_parts")) is int and receipts["proved_parts"] == expected and
                 type(report.get("proved_parts")) is int and report["proved_parts"] == expected and
                 type(report.get("expected_parts")) is int and report["expected_parts"] == expected,
                 "preservation partition receipt is incomplete")
        result.update(preservation_receipt="proof/preservation.json", receipt_file=receipt_file,
                      proved_parts=expected, proof_artifact_count=len(actual_artifacts))
        return result
    except NativeBindingError:
        raise
    except (OSError, ValueError, TypeError, OverflowError, RecursionError) as exc:
        raise NativeBindingError("native binding validation failed: " + str(exc)) from exc
