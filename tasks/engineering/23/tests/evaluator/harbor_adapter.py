#!/usr/bin/env python3
"""Harbor adapter: write reward only when the independent evaluator scored.

Installed Harbor artifact_handler.py re-materializes artifacts at their original
source paths. This task exports only the root collector's /capture26-seal. Its
receipt distinguishes missing candidate artifacts from failed transport.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def publish(path: Path, text: str):
    """Replace a final log without following a candidate-created symlink."""
    descriptor, temporary = tempfile.mkstemp(prefix=".capture26-export-", dir=path.parent)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        stream.write(text)
    os.replace(temporary, path)


def clear_rewards(logs: Path):
    errors = []
    for name in ("reward.txt", "reward.json"):
        path = logs / name
        try:
            if path.is_symlink() or path.is_file():
                path.unlink()
            elif path.exists():
                path.rmdir()
        except OSError as exc:
            errors.append(str(exc))
    if errors:
        raise RuntimeError("could not clear reward destinations: " + "; ".join(errors))


def validate_result(report, status):
    if not isinstance(report, dict) or report.get("evaluation_status") not in ("scored", "invalid"):
        raise RuntimeError("unsupported evaluator result: only scored or invalid is permitted")
    if report["evaluation_status"] == "scored":
        score = report.get("score")
        if (type(score) is not float or score not in (0.0, 1.0)
                or report.get("strict_pass") is not bool(score)
                or status != (0 if score == 1.0 else 1)):
            raise RuntimeError("inconsistent automatic score/strict-pass/process status")
    elif report.get("score") is not None or status != 125:
        raise RuntimeError("invalid evaluation must have null score and exit125")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    root = Path(__file__).resolve().parent
    logs = Path("/logs/verifier")
    logs.mkdir(parents=True, exist_ok=True)
    os.chown(logs, 0, 0)
    logs.chmod(0o700)
    # Harbor initializes this directory per verification. Removing only these
    # exact stale reward files prevents an infrastructure error retaining a score.
    clear_rewards(logs)
    # /logs/verifier may be a Docker Desktop host bind where chmod is not a
    # Linux security boundary. Keep every live result and expectation in native
    # /tmp storage, then export only after every candidate process is dead.
    scratch = Path(tempfile.mkdtemp(prefix="capture26-harbor-", dir="/tmp"))
    scratch.chmod(0o700)
    report_path = scratch / "evaluation.json"
    report = None
    workers_quiescent = True
    reward_canary = None
    try:
        staged = scratch / "evaluator"
        shutil.copytree(root, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copytree("/tests/public", scratch / "public", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copytree("/tests/native", scratch / "native", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        # Harbor parses reward files even when a test script exits nonzero. A
        # candidate-writable reward mount is therefore forbidden before any
        # submitted code is executed, regardless of private report staging.
        descriptor, canary_name = tempfile.mkstemp(prefix=".capture26-reward-canary-", dir=logs)
        reward_canary = Path(canary_name)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write("trusted reward-directory isolation canary\n")
        reward_canary.chmod(0o600)
        sys.path.insert(0, str(staged))
        from evaluate import isolation_probe
        from codec_campaign import _kill_candidate_uid
        from collection_receipt import validate_receipt
        from harbor_evidence import export_harbor_evidence
        seal = Path("/capture26-seal")
        receipt = validate_receipt(seal)
        # Harbor's upload preparation may chmod the imported directory to 0777.
        # Validation already rejected links; restore its enclosing authority
        # before the actual UID access canary and any candidate execution.
        os.chown(seal, 0, 0)
        seal.chmod(0o700)
        isolation_probe(scratch, (root, reward_canary, seal / "receipt.json"))
        # Check both locations: hiding a copy must not excuse exposed originals.
        command = [sys.executable, "-I", str(staged / "evaluate.py"), "--candidate", str(seal / "candidate"),
                   "--output", str(report_path), "--work", str(scratch / "work"),
                   "--native-tool", str(scratch / "native/run_native.py"),
                   "--public", str(scratch / "public"), "--private-origin", str(root),
                   "--private-origin", str(reward_canary), "--private-origin", str(seal / "receipt.json")]
        # The independently run evaluator also cleans up each worker; repeat the
        # trusted UID scan before copying anything into externally mounted logs.
        workers_quiescent = False
        try:
            result = subprocess.run(command, check=False)
        finally:
            _kill_candidate_uid()
            workers_quiescent = True
            # Candidate processes may have forged rewards in a permissive log mount.
            clear_rewards(logs)
        report = json.loads(report_path.read_text())
        validate_result(report, result.returncode)
        report["collection_receipt"] = receipt
        # Retain only the evaluator's known work tree, never a path supplied by
        # a report. A completed evidence manifest is required before publication.
        exported = export_harbor_evidence(scratch / "work", logs / "evidence")
        report["native_evidence_export"] = exported
        if exported["status"] == "completed":
            report["evidence_dir"] = exported["evidence_dir"]
        elif report.get("evaluation_status") != "invalid":
            raise RuntimeError("non-invalid evaluation has no retained evidence")
        else:
            report["evidence_dir"] = None
        publish(logs / "evaluation.json", json.dumps(report, sort_keys=True, indent=2) + "\n")
        if report.get("evaluation_status") == "scored" and report.get("score") in (0.0, 1.0):
            publish(logs / "reward.txt", str(float(report["score"])) + "\n")
            return 0
        error = {"run_status": "invalid", "score": None, "evaluator_returncode": result.returncode,
                 "failure": report.get("failure", "evaluator did not produce a scored result")}
    except Exception as exc:
        error = {"run_status": "invalid", "score": None, "failure": str(exc)}
    finally:
        # Clear both formats on every non-scored path, even if process cleanup
        # failed. The prerequisite access canary forbids candidates from racing
        # these reward paths in all runtimes where execution was permitted.
        if not (report and report.get("evaluation_status") == "scored"):
            clear_rewards(logs)
        if reward_canary is not None:
            reward_canary.unlink(missing_ok=True)
    if workers_quiescent:
        clear_rewards(logs)
        publish(logs / "infra_error.json", json.dumps(error, indent=2) + "\n")
    else:
        # Do not export into a potentially hostile mount if cleanup itself failed.
        print(json.dumps(error), file=sys.stderr)
    return 125


if __name__ == "__main__":
    raise SystemExit(main())
