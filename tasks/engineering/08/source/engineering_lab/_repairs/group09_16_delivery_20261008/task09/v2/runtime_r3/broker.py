#!/usr/bin/env python3
"""Successor runtime r3: charged task09 actions with same-UID process cleanup.

Participant operations require an operator-fixed session. Lifecycle, private
ledger, Docker, final grading and host filesystem access are not participant
operations. The unchanged v1 core supplies bounded container execution only.
"""
import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import uuid

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
GROUP = PACKAGE.parents[1]
CORE = GROUP / "runtime/broker.py"
WORKER = PACKAGE / "runtime/native_worker.py"
CLEANUP = GROUP / "runtime/same_uid_cleanup.py"
SPEC = importlib.util.spec_from_file_location("task09_v2_scoped_core", CORE)
core = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(core)
engine = core.engine
IMAGE = "sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8"
TASK = "09R2"
MAX_BYTES = 64 * 1024 * 1024
engine.HERE = HERE
engine.TASKS = {TASK: {"image": IMAGE, "prompt": "task.md"}}
CLEANUP_SPEC = importlib.util.spec_from_file_location("task09_r3_same_uid_cleanup", CLEANUP)
cleanup = importlib.util.module_from_spec(CLEANUP_SPEC)
CLEANUP_SPEC.loader.exec_module(cleanup)
core._clear_background = lambda record: cleanup.clean(engine, record)
core.bounded_execute = lambda session, script, timeout=60: cleanup.execute(engine, session, script, timeout)
engine.execute = core.bounded_execute


def code_binding():
    return [{"path": str(p), "sha256": engine.sha(p)}
            for p in (core.BASE, CORE, WORKER, GROUP / "runtime/native_mount_guard.py", CLEANUP, Path(__file__).resolve())]


def evaluator_binding(task=TASK):
    if task != TASK:
        raise ValueError("wrong delivery version")
    paths = [PACKAGE / "operator" / name for name in
             ("evaluate.py", "geometry_goal.py", "resource_ledger.py")]
    if any(not p.is_file() or p.is_symlink() for p in paths):
        raise ValueError("missing ordinary operator code")
    return [{"path": str(p), "sha256": engine.sha(p)} for p in paths]


core.code_binding = code_binding
core.evaluator_binding = evaluator_binding


def freeze():
    source = PACKAGE / "public"
    if not (source / "task.md").is_file():
        raise ValueError("public prompt missing")
    inventory = engine.inventory(source)
    digest = engine.digest(inventory)
    target = HERE / "freezes" / (TASK + "-" + digest + "-runtime-" + engine.digest(code_binding())[:16])
    if not target.exists():
        target.mkdir(parents=True)
        shutil.copytree(source, target / "public")
        if engine.inventory(source) != inventory or engine.inventory(target / "public") != inventory:
            raise ValueError("public changed during freeze")
        engine.write(target / "inventory.json", inventory)
        engine.write(target / "freeze.json", {
            "task": TASK, "delivery_version": "delivery-20261008-r2",
            "public_digest": digest, "source": str(source), "image_id": IMAGE,
            "broker_code": code_binding(), "evaluator": evaluator_binding(),
            "model_scored": False, "hard_model_tool_confinement": False,
        })
    record = json.loads((target / "freeze.json").read_text())
    core.require_code_binding(record)
    if record["evaluator"] != evaluator_binding() or engine.inventory(target / "public") != inventory:
        raise ValueError("freeze or evaluator changed")
    return target


def _checked_session(session_id):
    root, session = engine.load_session(session_id)
    if (root / "operator/cleanup-blocked.json").exists():
        raise ValueError("terminal cleanup HOLD; this session cannot be reused")
    frozen = json.loads((Path(session["public_root"]).parent / "freeze.json").read_text())
    core.require_code_binding(frozen)
    if session["task"] != TASK or frozen["evaluator"] != evaluator_binding():
        raise ValueError("task/evaluator binding mismatch")
    engine.inspect_session(session)
    if engine.digest(engine.inventory(session["public_root"])) != session["public_digest"]:
        raise ValueError("public bytes changed")
    return root, session, frozen


def _ledger(root, session, create=False):
    module_path = PACKAGE / "operator/resource_ledger.py"
    spec = importlib.util.spec_from_file_location("task09_v2_private_ledger", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    authority = root / "operator/authority"
    authority.mkdir(mode=0o700, exist_ok=True)
    authority.chmod(0o700)
    binding = module.binding_for(Path(session["public_root"]), session["session"],
                                 session["image_id"], engine.digest(code_binding()))
    return module.Ledger(authority, binding, create=create)


def create(frozen):
    # Preserve the inherited launch implementation while closing its window
    # between Docker run and session.json. This synchronous operator-only wrapper
    # records the exact generated identity before allowing the run call.
    delegated_checked = engine.checked
    pending = {}

    def tracked_checked(argv, timeout=30):
        if argv and argv[0] == "run":
            name = argv[argv.index("--name") + 1]
            if not re.fullmatch(r"delivery-[0-9a-f]{32}", name):
                raise ValueError("unexpected participant launch identity")
            session_id = name.removeprefix("delivery-")
            if argv[argv.index("--label") + 1] != "delivery-broker=" + session_id:
                raise ValueError("participant launch label mismatch")
            root = HERE / "sessions" / session_id
            if not (root / "operator").is_dir():
                raise ValueError("missing owned prelaunch directory")
            pending.update(container=name, session=session_id, root=root)
            engine.write(root / "operator/prelaunch.json", {
                "schema": "task09-v2-prelaunch-identity/v1", "session": session_id,
                "container": name, "argv": ["docker", *argv],
                "recorded_before_launch": True, "broker_code": code_binding(),
            })
        return delegated_checked(argv, timeout)

    engine.checked = tracked_checked
    try:
        record = core.create(TASK, frozen)
        root, session, _ = _checked_session(record["session"])
        _ledger(root, session, create=True)
        return record
    except Exception as exc:
        if pending:
            cleanup = {"container": pending["container"], "container_absent": False,
                       "original_error": type(exc).__name__ + ": " + str(exc)}
            try:
                inspected = engine.docker(["inspect", pending["container"]], timeout=10)
                absent = inspected.returncode != 0 and any(marker in inspected.stderr.lower()
                                                           for marker in ("no such object", "no such container"))
                if not absent:
                    if inspected.returncode:
                        raise RuntimeError("cannot establish owned launch state: " + inspected.stderr[-2000:])
                    value = json.loads(inspected.stdout)[0]
                    if value["Config"].get("Labels", {}).get("delivery-broker") != pending["session"]:
                        raise ValueError("will not remove a container with an unowned label")
                    removed = engine.docker(["rm", "--force", pending["container"]], timeout=15)
                    cleanup["remove_exit_code"] = removed.returncode
                    verified = engine.docker(["inspect", pending["container"]], timeout=5)
                    absent = verified.returncode != 0 and any(marker in verified.stderr.lower()
                                                               for marker in ("no such object", "no such container"))
                cleanup["container_absent"] = absent
            except Exception as cleanup_error:
                cleanup["cleanup_error"] = type(cleanup_error).__name__ + ": " + str(cleanup_error)
            evidence = pending["root"] / "operator/create-wrapper-failed.json"
            engine.write(evidence, cleanup)
            raise RuntimeError("participant creation failed; exact owned closure evidence: " + str(evidence)) from exc
        raise
    finally:
        engine.checked = delegated_checked


def execute(session_id, script, timeout=60):
    # Computation is deliberately not a manufacturing-action quota. Artifacts
    # from this channel cannot replace successful charged action receipts.
    _checked_session(session_id)
    return core.execute(session_id, script, timeout)


def _snapshot(source, target):
    inventory = engine.inventory(source)
    if sum((source / row["path"]).stat().st_size for row in inventory["files"]) > MAX_BYTES:
        raise ValueError("candidate exceeds the declared 64 MiB limit")
    shutil.copytree(source, target)
    if engine.inventory(source) != inventory or engine.inventory(target) != inventory:
        raise ValueError("candidate changed during operator snapshot")
    return inventory


def _publish_native(worker_out, revision, files, attempt):
    if not isinstance(files, dict) or "result.json" not in files:
        raise ValueError("successful path omitted its public artifact inventory")
    public = attempt / "public-native"
    public.mkdir()
    total = 0
    for name, digest in files.items():
        relative = PurePosixPath(name)
        if relative.is_absolute() or ".." in relative.parts or not relative.parts:
            raise ValueError("unsafe public native artifact path")
        source = worker_out / name
        if not source.is_file() or source.is_symlink() or source.stat().st_nlink != 1:
            raise ValueError("nonordinary native artifact")
        if not source.resolve().is_relative_to(worker_out.resolve()) or engine.sha(source) != digest:
            raise ValueError("native artifact escaped or changed")
        total += source.stat().st_size
        if total > MAX_BYTES:
            raise ValueError("native artifact publication exceeds limit")
        destination = public / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    destination = revision / "native"
    if destination.exists():
        engine.inventory(destination)
        # Preserve drafts rather than deleting user-authored artifacts.
        destination.rename(attempt / "draft-native-backup")
    public.rename(destination)
    for path in destination.rglob("*"):
        path.chmod(0o777 if path.is_dir() else 0o666)
    destination.chmod(0o777)


def allocate_blank(session_id, stage):
    if stage not in ("r0", "r1"):
        raise ValueError("stage must be r0 or r1")
    root, session, _ = _checked_session(session_id)
    with (root / "operator/broker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _ledger(root, session).allocate_blank(stage)


def _native_action(session_id, stage, blank_id, kind):
    if stage not in ("r0", "r1") or kind not in ("path", "export"):
        raise ValueError("invalid physical action")
    if type(blank_id) is not str or not 1 <= len(blank_id) <= 128:
        raise ValueError("invalid blank identity")
    root, session, frozen = _checked_session(session_id)
    with (root / "operator/broker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        core._clear_background(session)
        engine.checked(["pause", session["container"]])
        try:
            attempt = root / "operator" / (kind + "-" + uuid.uuid4().hex)
            attempt.mkdir()
            revision = Path(session["submission_root"]) / "output" / stage
            snapshot = attempt / "revision"
            before = _snapshot(revision, snapshot)
            ledger = _ledger(root, session)
            # Native execution cannot precede this append-only charged commit.
            begin = getattr(ledger, "begin_" + kind)(stage, blank_id, snapshot)
            engine.write(attempt / "charged_receipt.json", begin)
            attempt_id = begin["payload"]["attempt_id"]
            out = attempt / "native"
            out.mkdir()
            bulletin = root / "operator/authority/bulletin.json"
            argv = [sys.executable, str(WORKER), "--public", session["public_root"],
                    "--revision", str(snapshot), "--out", str(out), "--stage", stage,
                    "--goal-script", str(PACKAGE / "operator/geometry_goal.py"),
                    "--bulletin", str(bulletin) if stage == "r1" else ""]
            infra = None
            try:
                result = subprocess.run(argv, capture_output=True, text=True, timeout=380)
                engine.write(attempt / "worker_receipt.json", {
                    "argv": argv, "exit_code": result.returncode,
                    "stdout": result.stdout[-200000:], "stderr": result.stderr[-50000:],
                    "broker_code": frozen["broker_code"], "evaluator": frozen["evaluator"],
                    "authority_mounted_in_native_worker": False, "model_scored": False,
                })
                if result.returncode:
                    infra = "native worker exit " + str(result.returncode)
            except Exception as exc:
                infra = type(exc).__name__ + ": " + str(exc)
                engine.write(attempt / "worker_error.json", {"error": infra, "argv": argv})
            outcome = getattr(ledger, "finish_" + kind)(attempt_id, out, infrastructure_error=infra)
            engine.write(attempt / "outcome.json", outcome)
            if kind == "path" and outcome.get("accepted") is True:
                _publish_native(out, revision, outcome["publish_files"], attempt)
            engine.write(attempt / "boundary.json", {
                "schema": "task09-charged-action-boundary/v1", "kind": kind,
                "stage": stage, "blank_id": blank_id, "candidate_inventory": before,
                "charged_before_native": True, "participant_paused": True,
                "model_scored": False,
            })
            return outcome
        finally:
            engine.checked(["unpause", session["container"]])


def run_path(session_id, stage, blank_id):
    return _native_action(session_id, stage, blank_id, "path")


def export_revision(session_id, stage, blank_id):
    return _native_action(session_id, stage, blank_id, "export")


def evaluate(session_id, phase):
    if phase not in ("checkpoint", "final"):
        raise ValueError("unsupported evaluation phase")
    root, session, frozen = _checked_session(session_id)
    with (root / "operator/broker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        core._clear_background(session)
        engine.checked(["pause", session["container"]])
        try:
            attempt = root / "operator" / (phase + "-" + uuid.uuid4().hex)
            attempt.mkdir()
            snapshot = attempt / "submission"
            before = _snapshot(Path(session["submission_root"]) / "output", snapshot)
            grading, authority = attempt / "grading", root / "operator/authority"
            grading.mkdir()
            command = attempt / "native_command.json"
            engine.write(command, [
                sys.executable, str(WORKER), "--public", session["public_root"],
                "--goal-script", str(PACKAGE / "operator/geometry_goal.py"),
                "--revision", "{revision}", "--out", "{out}", "--stage", "{stage}",
                "--bulletin", "{bulletin}",
            ])
            argv = [sys.executable, str(PACKAGE / "operator/evaluate.py"),
                    "--public", session["public_root"], "--submission", str(snapshot),
                    "--output", str(grading), "--seal-dir", str(authority),
                    "--phase", phase, "--replay-command-json", str(command)]
            environment = dict(os.environ, T09_SESSION_ID=session_id, T09_IMAGE_ID=IMAGE,
                               T09_PUBLIC_DIGEST=session["public_digest"],
                               T09_RUNTIME_CODE_DIGEST=engine.digest(code_binding()))
            result = subprocess.run(argv, env=environment, text=True, capture_output=True, timeout=800)
            engine.write(attempt / "run.json", {
                "schema": "task09-v2-external-grading-run/v1", "phase": phase,
                "argv": argv, "exit_code": result.returncode,
                "stdout": result.stdout[-200000:], "stderr": result.stderr[-50000:],
                "public_digest": session["public_digest"], "candidate_inventory": before,
                "evaluator": frozen["evaluator"], "authority_mounted_in_native_worker": False,
                "participant_paused_during_native_replay": True, "model_scored": False,
            })
            result_path = grading / "evaluation.json"
            if result.returncode or not result_path.is_file():
                return {"checkpoint_accepted": False, "goal": False, "error": "external evaluation failed"}
            evaluation = json.loads(result_path.read_text())
            if phase == "checkpoint" and evaluation.get("checkpoint_accepted") is True and evaluation.get("issues") == []:
                for name in ("bulletin.json", "bulletin_receipt.json"):
                    source, destination = grading / name, Path(session["event_root"]) / name
                    if not source.is_file() or source.is_symlink():
                        raise ValueError("missing issued event artifact")
                    if destination.exists() and destination.read_bytes() != source.read_bytes():
                        raise ValueError("incompatible event already issued")
                    shutil.copy2(source, destination)
                    destination.chmod(0o444)
                return {"checkpoint_accepted": True, "goal": False,
                        "event_paths": ["/event/bulletin.json", "/event/bulletin_receipt.json"]}
            return {"checkpoint_accepted": False, "goal": evaluation.get("goal") is True,
                    "issues": evaluation.get("issues", [])}
        finally:
            engine.checked(["unpause", session["container"]])


def checkpoint_r0(session_id):
    return evaluate(session_id, "checkpoint")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("freeze")
    p = commands.add_parser("create"); p.add_argument("--freeze", required=True)
    for name in ("exec", "probe", "stop", "checkpoint_r0", "grade_final", "allocate_blank", "run_path", "export_revision"):
        p = commands.add_parser(name); p.add_argument("--session", required=True)
        if name in ("allocate_blank", "run_path", "export_revision"):
            p.add_argument("--stage", choices=("r0", "r1"), required=True)
        if name in ("run_path", "export_revision"):
            p.add_argument("--blank-id", required=True)
    args = parser.parse_args()
    if args.command == "freeze": result = {"freeze": str(freeze()), "model_scored": False}
    elif args.command == "create": result = create(args.freeze)
    elif args.command == "probe": result = engine.probe(args.session)
    elif args.command == "stop": engine.stop(args.session); result = {"stopped": args.session}
    elif args.command == "checkpoint_r0": result = checkpoint_r0(args.session)
    elif args.command == "grade_final": result = evaluate(args.session, "final")
    elif args.command == "allocate_blank": result = allocate_blank(args.session, args.stage)
    elif args.command == "run_path": result = run_path(args.session, args.stage, args.blank_id)
    elif args.command == "export_revision": result = export_revision(args.session, args.stage, args.blank_id)
    else:
        request = json.load(sys.stdin)
        if not isinstance(request, dict) or set(request) - {"script", "timeout"}:
            raise ValueError("unsupported participant operation")
        result = execute(args.session, request["script"], request.get("timeout", 60))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
