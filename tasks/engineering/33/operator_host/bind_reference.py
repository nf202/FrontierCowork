"""Run only task33 through the shared runner with extra external-payload evidence.

This task-local wrapper never changes shared runtime bytes or historical scores.
Its receipt is an additional necessary condition, not a replacement for the
shared runner's image, runtime, fresh-trial and scientific acceptance checks.
"""
from __future__ import annotations
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MANIFEST = HERE / "reference_closure.json"
RUNTIME = ("harbor_run.py", "offline_docker.py", "qualification.py")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def strict_json(value):
    def pairs(items):
        result = {}
        for key, item in items:
            if key in result:
                raise ValueError("duplicate JSON key: " + key)
            result[key] = item
        return result
    return json.loads(value, object_pairs_hook=pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def snapshot(root=ROOT, manifest_path=MANIFEST):
    root, manifest_path = Path(root).resolve(), Path(manifest_path)
    if manifest_path.is_symlink() or not manifest_path.is_file():
        raise ValueError("external closure manifest absent or not regular")
    manifest = strict_json(manifest_path.read_text())
    if manifest.get("schema") != "task33-external-reference-closure/v1":
        raise ValueError("external closure manifest schema differs")
    if manifest.get("root_payload") != "operator_reference33":
        raise ValueError("external closure root authority differs")
    payload = root / "operator_reference33"
    if payload.is_symlink() or not payload.is_dir():
        raise ValueError("external reference payload absent or linked")
    actual = {}
    for path in sorted(payload.rglob("*")):
        if path.is_symlink():
            raise ValueError("linked external reference payload")
        if path.is_dir():
            continue
        if not path.is_file() or path.stat().st_size > 2 * 1024**2:
            raise ValueError("nonregular or oversized external payload")
        actual[path.relative_to(payload).as_posix()] = sha(path)
    if actual != manifest.get("files"):
        raise ValueError("external reference inventory or bytes differ from task manifest")
    return {"schema": "task33-external-reference-snapshot/v1",
            "captured_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "manifest_sha256": sha(manifest_path), "files": actual,
            "agent_entrypoint": manifest["agent_entrypoint"], "agent_name": manifest["agent_name"],
            "callback": manifest["callback"]}


def assess_trial(result_path, binding):
    """Record actual Harbor config/identity and actual trusted callback log."""
    result_path = Path(result_path)
    raw = strict_json(result_path.read_text())
    config = raw["config"]["agent"]
    info = raw["agent_info"]
    name, imported = config.get("name"), config.get("import_path")
    trial_log = result_path.parent / "trial.log"
    text = trial_log.read_text() if trial_log.is_file() else ""
    events = []
    for line in text.splitlines():
        marker = "DECLARED_CHECKPOINT_EVENT "
        if marker in line:
            events.append(strict_json(line.split(marker, 1)[1]))
    # Harbor0.24 accepts the custom module:class through --agent; that CLI
    # stores it in config.agent.name. --agent-import-path stores it separately.
    # In either case the actual loaded agent must identify itself correctly.
    is_reference = ((imported == binding["agent_entrypoint"] and name is None)
                    or (imported is None and name == binding["agent_entrypoint"]))
    is_nop = name == "nop" and imported is None
    identity_ok = ((is_reference and info.get("name") == binding["agent_name"])
                   or (is_nop and info.get("name") == "nop"))
    callback_ok = ((is_reference and len(events) == 1
                    and events[0].get("scores_inspected") is False
                    and isinstance(events[0].get("attempt_id"), str)
                    and events[0]["attempt_id"].startswith("repair-")
                    and events[0].get("trigger") == "declared paused checkpoint; existence/native completion only"
                    and events[0].get("source_event_sha256") == binding["files"]["private/event.json"]
                    and "REFERENCE_COMMAND " in text)
                   or (is_nop and not events))
    return {"result_path": str(result_path), "result_sha256": sha(result_path),
            "started_at": raw.get("started_at"), "finished_at": raw.get("finished_at"),
            "actual_agent_config": config, "actual_agent_info": info,
            "is_reference": is_reference, "is_nop": is_nop,
            "identity_qualified": identity_ok, "callback_qualified": callback_ok,
            "checkpoint_event": events[0] if len(events) == 1 else None,
            "trial_log_sha256": sha(trial_log) if trial_log.is_file() else None,
            "task_checksum": raw.get("task_checksum")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs-root", type=Path, required=True,
                        help="New task-external directory; existing directories are refused")
    parser.add_argument("--check-only", action="store_true", help="Only static closure check; no Harbor/Docker run")
    parser.add_argument("--timeout", type=int, default=10800)
    args = parser.parse_args()
    jobs = args.jobs_root.resolve()
    if not jobs.is_relative_to(ROOT) or jobs.is_relative_to(ROOT / "tasks") or jobs.exists():
        raise SystemExit("Use a new result directory inside delivery root but outside tasks")
    before = snapshot()
    jobs.mkdir(parents=True)
    if args.check_only:
        (jobs / "static-closure.json").write_text(json.dumps(before, indent=2) + "\n")
        print(jobs / "static-closure.json")
        return 0
    from harbor.models.task.task import Task
    task_before = Task(ROOT / "tasks/33").checksum
    runtime_before = {name: sha(ROOT / name) for name in RUNTIME}
    helper_before = sha(Path(__file__))
    command = [sys.executable, str(ROOT / "harbor_run.py"), "33", "--agent", "both",
               "--concurrency", "1", "--jobs-root", str(jobs), "--timeout", str(args.timeout)]
    before.update(actual_runner_command=command, task_checksum=task_before,
                  runtime_bindings=runtime_before, closure_helper_sha256=helper_before)
    before_path = jobs / "extra-closure-before.json"
    before_path.write_text(json.dumps(before, indent=2) + "\n")
    receipt = {"schema": "task33-extra-bound-reference-pair/v1", "model_results": "待定",
               "scope": "Author reference/nop only, not Luna/Astra blind testing",
               "before_path": str(before_path), "before_sha256": sha(before_path),
               "actual_runner_command": command, "qualified": False}
    returncode = 125
    try:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        with (jobs / "extra-closure-runner.log").open("w") as stream:
            completed = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
        receipt["runner_returncode"] = completed.returncode
        after = snapshot()
        after["task_checksum"] = Task(ROOT / "tasks/33").checksum
        after["runtime_bindings"] = {name: sha(ROOT / name) for name in RUNTIME}
        after["closure_helper_sha256"] = sha(Path(__file__))
        after_path = jobs / "extra-closure-after.json"
        after_path.write_text(json.dumps(after, indent=2) + "\n")
        receipt.update(after_path=str(after_path), after_sha256=sha(after_path))
        receipt["closure_qualified"] = all(before[key] == after[key] for key in
            ("manifest_sha256", "files", "agent_entrypoint", "agent_name", "callback", "task_checksum", "runtime_bindings", "closure_helper_sha256"))
        results = sorted(jobs.glob("check-33-*/*/result.json"))
        trials = [assess_trial(path, before) for path in results]
        receipt["trials"] = trials
        receipt["actual_entrypoints_qualified"] = (len(trials) == 2
            and sum(row["is_reference"] for row in trials) == 1 and sum(row["is_nop"] for row in trials) == 1
            and all(row["identity_qualified"] and row["callback_qualified"] and row["task_checksum"] == task_before for row in trials))
        launch = datetime.datetime.fromisoformat(before["captured_at_utc"])
        receipt["prelaunch_evidence_qualified"] = all(
            datetime.datetime.fromisoformat(row["started_at"].replace("Z", "+00:00")) >= launch for row in trials)
        summaries = list(jobs.glob("summary-*.json"))
        if len(summaries) != 1:
            raise ValueError("exactly one fresh shared-runner summary is required")
        summary = strict_json(summaries[0].read_text())
        receipt["shared_summary"] = {"path": str(summaries[0]), "sha256": sha(summaries[0])}
        rows = summary["rows"]
        receipt["shared_baselines_qualified"] = (len(rows) == 2 and all(row.get("baseline_check_passed") is True for row in rows))
        receipt["qualified"] = (completed.returncode == 0 and all(receipt[key] is True for key in
            ("closure_qualified", "actual_entrypoints_qualified", "prelaunch_evidence_qualified", "shared_baselines_qualified")))
        returncode = 0 if receipt["qualified"] else 125
    except Exception as error:
        receipt["error"] = type(error).__name__ + ": " + str(error)
    finally:
        output = jobs / "extra-bound-qualification.json"
        output.write_text(json.dumps(receipt, indent=2) + "\n")
        print(output)
    return returncode


if __name__ == "__main__":
    raise SystemExit(main())
