"""Ordinary-solver calendar operator. Inactive until a separately approved R4.

This module never reads or uploads reference/answer source. Only two fixed
score-blind operations are participant callable. Scientific grading is delegated
to byte-identical task33 modules in a separate offline native container.
"""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import time
import uuid

from checkpoint import PUBLIC_PATHS, RECEIPT, prepare, verify_preserved
from limits import EPISODE_SECONDS, OPS, manifest, strict_json
from native_watchdog import wait_bounded
from native_state import owned, exited, stopped_for_cleanup, confirm_absent

NATIVE_IMAGE = "sha256:15e9c93f902b00db0488986e95d125956c4a86d8a60c1c37082ff96a743a0d4c"
HOST_RESERVE_BYTES = 2 * 1024**3
NATIVE_ALLOWANCE_BYTES = 1024**3
HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task_dir, self.authority = Path(task_dir), Path(authority_dir)
        self.receipt = None
        self.pending = None
        self.budget_exhausted = False

    async def initialize(self, env):
        self.env = env
        self.binding = dict(env.binding)
        self.started = time.monotonic()
        self.deadline = self.started + EPISODE_SECONDS
        self.attempt = "task33-public-" + self.binding["nonce"]
        closure = strict_json((HERE / "SOURCE_SNAPSHOT.json").read_bytes())
        for rel, expected in closure["task_files"].items():
            path = self.task_dir / rel
            if path.is_symlink() or not path.is_file() or sha(path) != expected:
                raise RuntimeError("Frozen task33 source changed: " + rel)
        for rel, expected in closure["extension_files"].items():
            path = HERE / rel
            if path.is_symlink() or not path.is_file() or sha(path) != expected:
                raise RuntimeError("Frozen task33 extension changed: " + rel)
        self.private = self.authority / "task33-private"
        self.private.mkdir(mode=0o700)
        self.event_bytes = (self.task_dir / "tests/private/event.json").read_bytes()
        self.case_bytes = (self.task_dir / "tests/public/inputs/july.json").read_bytes()
        (self.private / "event.json").write_bytes(self.event_bytes)
        self.key = secrets.token_bytes(32)
        key_path = self.private / "checkpoint-key.bin"
        key_path.write_bytes(self.key)
        key_path.chmod(0o600)
        self.attempt_file = self.authority / "task33-attempt-id"
        self.attempt_file.write_text(self.attempt + "\n")
        (self.authority / "task33-session.json").write_text(json.dumps(dict(binding=self.binding,
            attempt_id=self.attempt, episode_seconds=EPISODE_SECONDS, budget_reset_on_event=False,
            ops=sorted(OPS), native_image=NATIVE_IMAGE, scientific_source_sha256=closure["scientific_files"]), indent=2) + "\n")

    def _response(self):
        return dict(accepted=True, state="calendar_amendment_delivered", scores_inspected=False,
                    public_files=dict(self.receipt["public_files"]), checkpoint_receipt=RECEIPT,
                    checkpoint_receipt_sha256=sha(self.pending / RECEIPT), same_session=True,
                    episode_budget_reset=False)

    async def request(self, env, request):
        if request.get("op") not in OPS or request.get("arguments") != {}:
            raise ValueError("Only review_checkpoint/status with no arguments are supported")
        if request["op"] == "status":
            return dict(checkpoint_delivered=self.receipt is not None,
                        episode_budget_reset=False, same_session=True)
        if time.monotonic() >= self.deadline:
            self.budget_exhausted = True
            raise ValueError("The same7200s episode budget is exhausted")
        if self.receipt is not None:
            return self._response()
        # A pending publication is immutable private state. A safe retry can
        # finish the identical transaction; it never selects a different event.
        if self.pending is None:
            capture = self.authority / ("checkpoint-capture-" + uuid.uuid4().hex)
            await env.snapshot_workspace(capture)
            receipt, payloads = prepare(capture, self.case_bytes, self.event_bytes,
                                        self.key, self.binding, self.attempt)
            self.pending = self.authority / "pending-publication"
            self.pending.mkdir(mode=0o700)
            for name, data in payloads.items():
                path = self.pending / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
            (self.authority / "checkpoint-authority.json").write_text(json.dumps(receipt, indent=2) + "\n")
        else:
            receipt = strict_json((self.authority / "checkpoint-authority.json").read_bytes())
        if time.monotonic() >= self.deadline:
            self.budget_exhausted = True
            raise ValueError("Episode deadline reached during checkpoint capture")
        for name in (*PUBLIC_PATHS, RECEIPT):
            await env.publish_file(self.pending / name, "/workspace/" + name)
        self.receipt = receipt
        return self._response()

    def _run_native_science(self, capture):
        """Fixed argv only. Never interpolate participant paths or shell input."""
        env = self.env
        engine = env._engine_cmd
        run_dir = self.authority / "scientific-replay"
        run_dir.mkdir(mode=0o700)
        size = sum(p.stat().st_size for p in capture.rglob("*") if p.is_file())
        required = HOST_RESERVE_BYTES + NATIVE_ALLOWANCE_BYTES + 4 * size
        if shutil.disk_usage(run_dir).free < required:
            raise RuntimeError("Insufficient private native scratch; preserve2GiB host reserve")
        token = self.binding["nonce"]
        volume = "cowork-task33-science-" + token
        cid = None
        volume_created = False
        def call(*args, timeout=30, check=True):
            result = subprocess.run(engine(*args), capture_output=True, text=True, timeout=timeout)
            if check and result.returncode:
                raise RuntimeError("Fixed native operator command failed: " + result.stderr[-1000:])
            return result
        def inspect_owned():
            info = strict_json(call("inspect", cid).stdout)[0]
            return owned(info, cid, NATIVE_IMAGE, token)
        def abort_owned():
            info = inspect_owned()
            if info["State"]["Running"]:
                killed = call("kill", cid, check=False)
                if killed.returncode and inspect_owned()["State"]["Running"]:
                    raise RuntimeError("Could not stop the exact owned native CID")
            for _ in range(50):
                info = inspect_owned()
                if not info["State"]["Running"]:
                    return stopped_for_cleanup(info)
                time.sleep(.1)
            raise RuntimeError("Owned native CID did not stop within cleanup bound")
        try:
            call("volume", "create", "--label", "cowork.task33.nonce=" + token, volume)
            volume_created = True
            args = ["create", "--pull=never", "--platform=linux/amd64", "--network=none", "--read-only",
                    "--label", "cowork.task33.nonce=" + token, "--user=0:0", "--cpus=1", "--memory=1g", "--pids-limit=128",
                    "--security-opt=no-new-privileges", "--cap-drop=ALL"]
            # Trusted evaluator changes to UID1000 and closes its descendants;
            # its scientific source is unchanged. Root is not a candidate UID.
            for capability in ("CHOWN", "DAC_OVERRIDE", "FOWNER", "KILL", "SETUID", "SETGID"):
                args += ["--cap-add=" + capability]
            args += ["--tmpfs", "/tmp:rw,nosuid,nodev,size=128m,mode=1777", "--workdir=/scratch",
                     "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "OMP_NUM_THREADS=1", "--env", "OPENBLAS_NUM_THREADS=1"]
            mounts = [("bind", capture, "/candidate-ro", True),
                      ("bind", self.task_dir / "tests", "/root/task33-science-ro", True),
                      ("bind", self.private, "/root/task33-authority-ro", True),
                      ("bind", self.attempt_file, "/attempt-id", True),
                      ("bind", HERE / "science_entry.py", "/root/task33-science-entry.py", True),
                      ("bind", HERE / "SOURCE_SNAPSHOT.json", "/root/task33-source-closure.json", True),
                      ("volume", volume, "/scratch", False)]
            for kind, source, target, readonly in mounts:
                args += ["--mount", f"type={kind},src={source},dst={target}" + (",readonly" if readonly else "")]
            args += ["--entrypoint=python3", NATIVE_IMAGE, "-I", "/root/task33-science-entry.py"]
            cid = call(*args).stdout.strip()
            if len(cid) != 64 or any(x not in "0123456789abcdef" for x in cid):
                raise RuntimeError("Native create returned no exact CID")
            identity = inspect_owned()
            (run_dir / "native-identity.json").write_text(json.dumps(identity, indent=2) + "\n")
            with (run_dir / "stdout.txt").open("w") as stdout, (run_dir / "stderr.txt").open("w") as stderr:
                process = subprocess.Popen(engine("start", "-a", cid), stdout=stdout, stderr=stderr, text=True)
                try:
                    terminal = wait_bounded(process, lambda: shutil.disk_usage(run_dir).free, abort_owned, inspect_owned)
                finally:
                    if process.poll() is None:
                        abort_owned()
                        try: process.wait(timeout=10)
                        except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=5)
            # Reinspect immediately before copying any result. A cached create
            # record or successful attach CLI is not native execution evidence.
            terminal = exited(inspect_owned())
            (run_dir / "native-terminal-state.json").write_text(json.dumps(terminal, indent=2) + "\n")
            call("cp", cid + ":/scratch/result.json", str(run_dir / "result.json"))
            if (run_dir / "result.json").stat().st_size > 10 * 1024**2:
                raise RuntimeError("Trusted scientific result exceeds expected bounded envelope")
            result = strict_json((run_dir / "result.json").read_bytes())
            if result.get("evaluation_status") not in ("scored", "invalid"):
                raise RuntimeError("Missing trusted scientific disposition")
            if terminal["State"]["ExitCode"] != 0 or result["evaluation_status"] == "invalid":
                raise RuntimeError("Unchanged scientific evaluator infrastructure failed")
            return result
        finally:
            if cid is not None:
                stopped = abort_owned()
                (run_dir / "native-stopped-before-cleanup.json").write_text(json.dumps(stopped, indent=2) + "\n")
                call("rm", cid)
                absent = call("inspect", cid, check=False)
                listing = call("ps", "-a", "--no-trunc", "--filter", "id=" + cid, "--format", "{{.ID}}", check=False)
                confirm_absent(cid, absent, listing)
                (run_dir / "native-cleanup.json").write_text(json.dumps(dict(cid=cid, stopped=True, deletion_confirmed=True)) + "\n")
            if volume_created:
                info = strict_json(call("volume", "inspect", volume).stdout)[0]
                if info.get("Labels", {}).get("cowork.task33.nonce") != token:
                    raise RuntimeError("Refuse cleanup of unowned native volume")
                call("volume", "rm", volume)

    async def finalize(self, env):
        capture = self.authority / "final-capture"
        await env.snapshot_workspace(capture)
        elapsed = time.monotonic() - self.started
        if self.receipt is None or self.budget_exhausted or elapsed > EPISODE_SECONDS:
            return env.write_grade(score=0, workspace=capture, details=dict(
                reason="No committed calendar checkpoint or same-session episode budget exhausted",
                active_episode_elapsed_seconds=elapsed, model_results="pending"))
        try:
            verify_preserved(capture, self.receipt, self.key, self.binding, self.attempt)
        except ValueError as error:
            return env.write_grade(score=0, workspace=capture, details=dict(reason=str(error), model_results="pending"))
        result = await asyncio.to_thread(self._run_native_science, capture)
        passed = result.get("strict_pass")
        if type(passed) is not bool:
            raise RuntimeError("Scientific evaluator omitted its actual boolean result")
        return env.write_grade(score=int(passed), workspace=capture, details=dict(
            scientific_result=result, checkpoint_binding=self.binding, callback_scores_inspected=False,
            native_image=NATIVE_IMAGE, active_episode_elapsed_seconds=elapsed,
            grading_outside_agent_budget=True, model_results="pending", reference_result_inherited=False))
