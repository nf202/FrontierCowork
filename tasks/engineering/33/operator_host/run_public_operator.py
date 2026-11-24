#!/usr/bin/env python3
"""Dedicated Task33 R4 launcher; P1 shared runner remains unchanged/history-only33."""
import argparse
import datetime
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "PUBLIC_RUNTIME_FREEZE_P1.json").is_file())
TASK = ROOT / "tasks/33"
COMMON = ROOT / "repair_extensions/remaining_adapters"
MODULE = TASK / "operator_host/public_operator"
sys.path[:0] = [str(ROOT), str(COMMON), str(MODULE)]
from harbor.models.task.task import Task
from harbor_run import runtime_inputs, resolve_task_images, actual_trial_images, launch_snapshot_intact
from qualification import assess_image_bindings, assess_result, strict_json

PROVIDER = "provider:Task33ReviewEnvironment"
ENTRY = {"oracle": ("author_reference:PublicCallbackReference", "task33-public-callback-author-witness"),
         "dummy": ("dummy_agent:PublicCallbackDummy", "task33-ordinary-no-answer-callback-dummy"),
         "nop": ("nop", "nop")}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def author_payload():
    """Bind real author-only bytes, not merely their historical hash declaration.

    This is called only by the operator's oracle launcher. Model handlers and
    normal solvers do not read or upload any reference source.
    """
    manifest = strict_json((TASK / "operator_host/reference_closure.json").read_text())
    root = ROOT / "operator_reference33"
    expected = manifest["files"]
    actual = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise RuntimeError("Author payload cannot contain links")
        if path.is_file():
            actual[path.relative_to(root).as_posix()] = sha(path)
    if actual != expected:
        raise RuntimeError("Actual author payload differs from its preserved source closure")
    return {"operator_reference33/" + name: digest for name, digest in actual.items()}


def closure(mode):
    record = {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(TASK.rglob("*")) if p.is_file()}
    record[Path(__file__).resolve().relative_to(ROOT).as_posix()] = sha(Path(__file__).resolve())
    record.update(runtime_inputs())
    record["PUBLIC_RUNTIME_FREEZE_P1.json"] = sha(ROOT / "PUBLIC_RUNTIME_FREEZE_P1.json")
    # The prior author closure remains unchanged as historical provenance.
    record["tasks/33/operator_host/reference_closure.json"] = sha(TASK / "operator_host/reference_closure.json")
    if mode == "oracle":
        record.update(author_payload())
    return record


def run(mode, args, env):
    if shutil.disk_usage(ROOT).free < 2 * 1024**3 + 512 * 1024**2:
        raise RuntimeError("Keep2GiB host reserve plus small-launch headroom")
    actual_agent, expected_name = ENTRY[mode] if mode != "model" else (args.model_agent, None)
    if mode in ("oracle", "model") and not args.allow_native_science:
        raise ValueError("Complete scientific replay requires explicit --allow-native-science after resource approval")
    job = "task33-r4-" + mode + "-" + uuid.uuid4().hex[:8]
    task = Task(TASK)
    before = closure(mode)
    freeze = strict_json((ROOT / "PUBLIC_RUNTIME_FREEZE_P1.json").read_text())
    if any(sha(ROOT / name) != digest for name, digest in freeze["runtime_bindings"].items()):
        raise RuntimeError("P1 eight-component freeze mismatch")
    images = resolve_task_images(task, env)
    if set(images) != {"agent", "verifier"} or any(not row.get("resolved_id") for row in images.values()):
        raise RuntimeError("Explicit current agent/verifier images must exist before launch")
    captured = datetime.datetime.now(datetime.timezone.utc).isoformat()
    launch = args.jobs_root / (job + ".launch.json")
    launch_body = dict(schema="harbor-role-image-launch-snapshot/v1", captured_at_utc=captured, roles=images,
        task_checksum=task.checksum, own_source_closure=before, provider=PROVIDER, requested_mode=mode,
        actual_agent_import=actual_agent, model_name=args.model_name if mode == "model" else None,
        no_answer_upload_by_handler=True, model_results="Luna/Astra待定")
    launch.write_text(json.dumps(launch_body, indent=2) + "\n")
    command = [sys.executable, "-c", "from harbor.cli.main import app; app()", "run", "--path", str(TASK),
               "--agent", actual_agent, "--env", PROVIDER, "--jobs-dir", str(args.jobs_root), "--job-name", job,
               "--n-concurrent", "1", "--max-retries", "0"]
    if mode == "model":
        if not args.model_agent or not args.model_name:
            raise ValueError("Model mode needs --model-agent and --model-name")
        command += ["--model", args.model_name]
    log = args.jobs_root / (job + ".console.log")
    with log.open("w") as output:
        process = subprocess.run(command, cwd=ROOT, env=env, stdout=output, stderr=subprocess.STDOUT, timeout=args.timeout)
    results = list((args.jobs_root / job).glob("*/result.json"))
    if len(results) != 1:
        return dict(task_id="33", agent=mode, job=job, status="no_trial_result", process_returncode=process.returncode, console_log=str(log))
    raw = strict_json(results[0].read_text())
    trial = results[0].parent
    after = closure(mode)
    current_images = resolve_task_images(Task(TASK), env)
    actual_images = actual_trial_images(trial)
    lock = dict(schema="harbor-role-image-lock/v1", before=images, after=current_images, actual=actual_images,
                launch_snapshot=dict(path=str(launch), sha256=sha(launch), captured_at_utc=captured))
    image_review = assess_image_bindings(lock, current_images, actual_images)
    image_review["launch_snapshot_intact"] = launch_snapshot_intact(lock, raw.get("started_at"))
    configured = raw.get("config", {}).get("agent", {})
    identity = raw.get("agent_info", {})
    agent_match = (configured.get("name") == actual_agent or configured.get("import_path") == actual_agent)
    if expected_name is not None:
        agent_match = agent_match and identity.get("name") == expected_name
    authority = trial / ".trusted-operator"
    checkpoint = authority / "checkpoint-authority.json"
    event_evidence = None
    if checkpoint.is_file():
        receipt = strict_json(checkpoint.read_text())
        binding = strict_json((authority / "binding.json").read_text())
        event_evidence = dict(receipt_sha256=sha(checkpoint), scores_inspected=receipt.get("scores_inspected"),
            nonce=receipt["binding"]["nonce"], container_id=receipt["binding"]["container_id"],
            same_actual_CID=any(row["role"] == "agent" and row["container_id"] == receipt["binding"]["container_id"] for row in actual_images),
            matches_private_binding=all(receipt["binding"].get(key) == binding.get(key) for key in ("session_id", "nonce", "container_id", "image_id")),
            public_files=dict(receipt["public_files"]))
    expected = 1.0 if mode == "oracle" else 0.0 if mode in ("nop", "dummy") else None
    assessment = assess_result(raw, trial / "verifier", expected=expected, current_checksum=Task(TASK).checksum)
    row = dict(task_id="33", agent=mode, job=job, **assessment, result=str(results[0]), result_sha256=sha(results[0]),
        console_log=str(log), runtime_bindings=runtime_inputs(), runtime_changed_during_trial=before != after,
        launch_image_bindings=lock, image_identity=image_review,
        own_closure=dict(before=before, after=after, intact=before == after, launch_file=str(launch), launch_sha256=sha(launch)),
        actual_agent_config=configured, actual_agent_info=identity, actual_agent_identity_verified=agent_match,
        ordinary_callback_evidence=event_evidence,
        scientific_native_runs=int((authority / "scientific-replay/native-terminal-state.json").is_file()),
        model_blind_trial=(mode == "model"), model_score_claim=(mode == "model" and assessment.get("status") == "scored"))
    qualified = (before == after and image_review.get("qualified") is True
                 and image_review["launch_snapshot_intact"] and agent_match)
    if mode in ("oracle", "dummy"):
        qualified = qualified and event_evidence is not None and event_evidence["same_actual_CID"] and event_evidence["matches_private_binding"] and event_evidence["scores_inspected"] is False
    if mode == "oracle":
        qualified = qualified and row["scientific_native_runs"] == 1
    if not qualified:
        row.update(status="task33_extra_closure_identity_or_callback_unqualified", reward=None, baseline_check_passed=False)
    row["task33_extra_closure_qualified"] = bool(qualified)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent", choices=("oracle", "nop", "both", "dummy", "model"), default="dummy")
    parser.add_argument("--jobs-root", type=Path, required=True)
    parser.add_argument("--timeout", type=int, default=9000)
    parser.add_argument("--allow-native-science", action="store_true")
    parser.add_argument("--model-agent")
    parser.add_argument("--model-name")
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 12) or importlib.metadata.version("harbor") != "0.24.0":
        raise SystemExit("Use pinned Python3.12 / Harbor0.24.0 runtime")
    args.jobs_root = args.jobs_root.resolve()
    if TASK == args.jobs_root or TASK in args.jobs_root.parents:
        raise SystemExit("Jobs must not mutate the frozen Task33 tree")
    args.jobs_root.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", DOCKER_DEFAULT_PLATFORM="linux/amd64")
    env["PYTHONPATH"] = os.pathsep.join((str(MODULE), str(COMMON), str(ROOT)))
    context = subprocess.run(["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"], capture_output=True, text=True, check=True)
    env["DOCKER_HOST"] = env.get("DOCKER_HOST") or context.stdout.strip()
    config = args.jobs_root / "docker-client"
    config.mkdir(exist_ok=True)
    plugin = Path("/Applications/Docker.app/Contents/Resources/cli-plugins")
    (config / "config.json").write_text(json.dumps(dict(auths={}, cliPluginsExtraDirs=[str(plugin)] if plugin.is_dir() else [])))
    env["DOCKER_CONFIG"] = str(config)
    modes = ("oracle", "nop") if args.agent == "both" else (args.agent,)
    rows = []
    for mode in modes:
        try:
            rows.append(run(mode, args, env))
        except Exception as error:
            rows.append(dict(task_id="33", agent=mode, status="runner_error", error=type(error).__name__ + ": " + str(error), reward=None, baseline_check_passed=False))
    summary = dict(schema="harbor-reference-nop-checks/v2", checked_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
        harbor_version="0.24.0", rows=rows, all_requested_baselines_passed=all(r.get("baseline_check_passed") is True for r in rows),
        task33_launcher_revision="public-operator-R4", own_closure_required=True,
        scope="Task33 dedicated operator route; dummy is no-answer callback accessibility only, never science/model performance", model_results="Luna/Astra待定")
    output = args.jobs_root / ("summary-" + uuid.uuid4().hex[:8] + ".json")
    output.write_text(json.dumps(summary, indent=2) + "\n")
    print(str(output))
    return 0 if summary["all_requested_baselines_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
