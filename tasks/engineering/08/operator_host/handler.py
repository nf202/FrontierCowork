"""Selected source-09 r3 resource broker, bridged without relaxing its boundary.

The original broker retains its own exact-labelled idle participant container.
Harbor candidate bytes are detached, bounded snapshots; neither that container
nor the native worker sees the Harbor/Docker socket or signing authority.
"""
import asyncio
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task_dir, self.authority = Path(task_dir), Path(authority_dir)
        source = self.task_dir / "source/engineering_lab/_repairs"
        root = self.authority / "original-source"
        group = root / "group09_16_delivery_20261008"
        package = source / "group09_16_delivery_20261008/task09/v2"
        self.package = group / "task09/v2"
        for dirname in ("public", "operator", "runtime", "runtime_r3"):
            shutil.copytree(package / dirname, self.package / dirname,
                            ignore=shutil.ignore_patterns("sessions", "freezes", "__pycache__"))
        shutil.copytree(source / "group09_16_delivery_20261008/runtime", group / "runtime",
                        ignore=shutil.ignore_patterns("sessions", "freezes", "__pycache__"))
        (root / "package333840_delivery_20261008").mkdir()
        shutil.copyfile(source / "package333840_delivery_20261008/sandbox.py",
                        root / "package333840_delivery_20261008/sandbox.py")
        spec = importlib.util.spec_from_file_location("task09_harbor_" + uuid.uuid4().hex,
                                                    self.package / "runtime_r3/broker.py")
        self.broker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.broker)
        bridge_spec = importlib.util.spec_from_file_location("task08_native_bridge_" + uuid.uuid4().hex,
            self.task_dir / "operator_host/native_bridge.py")
        self.native_bridge = importlib.util.module_from_spec(bridge_spec)
        sys.path.insert(0, str(self.task_dir / "operator_host"))
        bridge_spec.loader.exec_module(self.native_bridge)
        self.native_journal = self.authority / "native-lifecycle"
        self.routed_subprocess = self.native_bridge.RoutedSubprocess([
            self.broker.WORKER, self.package / "operator/evaluate.py",
            self.package / "operator/evaluate_rationale_r4.py"], self.native_journal)
        self.broker.subprocess = self.routed_subprocess
        self.runtime_failure = None
        self.session = None
        self.closed = False

    def _assert_native_health(self):
        if self.runtime_failure is not None or self.routed_subprocess.failure is not None:
            raise RuntimeError("Task08 private transport failure retained: "
                + str(self.runtime_failure or self.routed_subprocess.failure))
        self.native_bridge.native_execution.assert_healthy(self.native_journal)

    def _broker_call(self, function, *args, **kwargs):
        try:
            return function(*args, **kwargs)
        except (RuntimeError, OSError, subprocess.SubprocessError) as exc:
            self.runtime_failure = type(exc).__name__ + ": " + str(exc)
            raise

    async def initialize(self, env):
        self.session = await asyncio.to_thread(self.broker.create, self.broker.freeze())
        boundary = self.broker.engine.inspect_session(self.session)
        (self.authority / "original-boundary.json").write_text(json.dumps(boundary, indent=2) + "\n")
        await env.publish_tree(self.package / "public", "/workspace/public")

    async def _capture(self, env):
        capture = self.authority / ("capture-" + uuid.uuid4().hex)
        await env.snapshot_workspace(capture, max_bytes=80 * 1024 * 1024)
        self.latest_capture = capture
        candidate = capture / "output"
        if not candidate.is_dir():
            raise ValueError("Author output/r0 and output/r1 before requesting manufacture")
        destination = Path(self.session["submission_root"]) / "output"
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(candidate, destination)
        for item in [destination, *destination.rglob("*")]:
            item.chmod(0o777 if item.is_dir() else 0o666)
        return capture

    def _corrected_final(self):
        broker, engine = self.broker, self.broker.engine
        root, session, frozen = broker._checked_session(self.session["session"])
        with (root / "operator/broker.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            broker.core._clear_background(session)
            engine.checked(["pause", session["container"]])
            try:
                attempt = root / "operator" / ("final-rationale-r4-" + uuid.uuid4().hex)
                attempt.mkdir()
                snapshot = attempt / "submission"
                inventory = broker._snapshot(Path(session["submission_root"]) / "output", snapshot)
                grading = attempt / "grading"
                command = attempt / "native_command.json"
                engine.write(command, [sys.executable, str(broker.WORKER), "--public", session["public_root"],
                    "--goal-script", str(self.package / "operator/geometry_goal.py"),
                    "--revision", "{revision}", "--out", "{out}", "--stage", "{stage}", "--bulletin", "{bulletin}"])
                argv = [sys.executable, str(self.package / "operator/evaluate_rationale_r4.py"),
                    "--public", session["public_root"], "--submission", str(snapshot), "--output", str(grading),
                    "--seal-dir", str(root / "operator/authority"), "--phase", "final", "--replay-command-json", str(command)]
                environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", T09_SESSION_ID=session["session"],
                    T09_IMAGE_ID=broker.IMAGE, T09_PUBLIC_DIGEST=session["public_digest"],
                    T09_RUNTIME_CODE_DIGEST=engine.digest(broker.code_binding()))
                result = self.routed_subprocess.run(argv, env=environment, text=True, capture_output=True, timeout=1800)
                self._assert_native_health()
                engine.write(attempt / "run.json", dict(argv=argv, returncode=result.returncode,
                    stdout=result.stdout, stderr=result.stderr, candidate_inventory=inventory,
                    selected_correction="delivery-20261008-r2-rationale-r4", model_scored=False))
                if result.returncode or not (grading / "evaluation.json").is_file():
                    raise RuntimeError("Selected original rationale-r4 native grader did not produce a verdict")
                return json.loads((grading / "evaluation.json").read_text())
            finally:
                engine.checked(["unpause", session["container"]])

    async def request(self, env, request):
        self._assert_native_health()
        operation, arguments = request["op"], request["arguments"]
        if operation == "status":
            if arguments:
                raise ValueError("status accepts no arguments")
            root, session, _ = self.broker._checked_session(self.session["session"])
            ledger = self.broker._ledger(root, session)
            with ledger._lock():
                rows = ledger._read()
                state = ledger._state(rows)
            return {"usage": state["usage"], "limits": {"stock_blanks_used": 2, "path_runs_used": 3, "export_attempts_used": 2}}
        if operation in ("allocate_blank", "run_path", "export_revision"):
            expected = {"stage"} if operation == "allocate_blank" else {"stage", "blank_id"}
            if set(arguments) != expected or arguments["stage"] not in ("r0", "r1"):
                raise ValueError("Supply stage r0/r1 and, for physical actions, its blank_id")
            if operation != "allocate_blank":
                await self._capture(env)
            result = await asyncio.to_thread(self._broker_call, getattr(self.broker, operation), self.session["session"], **arguments)
            self._assert_native_health()
            if operation == "run_path" and result.get("accepted") is True:
                native = Path(self.session["submission_root"]) / "output" / arguments["stage"] / "native"
                await env.publish_tree(native, "/workspace/output/" + arguments["stage"] + "/native")
            return result
        if operation == "checkpoint":
            if arguments:
                raise ValueError("checkpoint accepts no arguments")
            await self._capture(env)
            result = await asyncio.to_thread(self._broker_call, self.broker.checkpoint_r0, self.session["session"])
            self._assert_native_health()
            if result.get("checkpoint_accepted") is True:
                for name in ("bulletin.json", "bulletin_receipt.json"):
                    await env.publish_file(Path(self.session["event_root"]) / name, "/workspace/output/" + name)
            return result
        raise ValueError("Allowed operations: status, allocate_blank, run_path, export_revision, checkpoint")

    async def finalize(self, env):
        capture = self.authority / ("final-empty-" + uuid.uuid4().hex)
        try:
            self._assert_native_health()
            try:
                capture = await self._capture(env)
            except ValueError as exc:
                capture = self.latest_capture
                return env.write_grade(score=0, workspace=capture, details={"reason": str(exc), "native_final_completed": False})
            root, session, _ = self.broker._checked_session(self.session["session"])
            if not (root / "operator/authority/checkpoint.json").is_file():
                return env.write_grade(score=0, workspace=capture, details={"reason": "No independent r0 checkpoint", "native_final_completed": False})
            evaluation = await asyncio.to_thread(self._corrected_final)
            return env.write_grade(score=int(evaluation.get("goal") is True and evaluation.get("issues") == []),
                                   workspace=capture, details={"native_evaluation": evaluation, "historical_scores_inherited": False})
        finally:
            if self.session is not None and not self.closed:
                await asyncio.to_thread(self.broker.engine.stop, self.session["session"])
                self.closed = True
