"""Fresh 16R2 checkpoint authority and original manifest-r3 final evaluator.

Only frozen data enters native sidecars. Old adopted sessions, authority keys,
candidate products and grades are not copied or accepted as a new episode.
"""
import asyncio
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

IMAGE = "sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8"


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task = Path(task_dir)
        self.authority = Path(authority_dir)
        source = self.task / "operator_host/source"
        self.provenance = json.loads((self.task / "SOURCE_PROVENANCE.json").read_text())
        for rel, digest in self.provenance["frozen_source_sha256"].items():
            path = source / rel
            if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise RuntimeError("Frozen 16R2 scientific source differs: " + rel)
        self.root = self.authority / "fresh-source"
        shutil.copytree(source, self.root)
        self.package = self.root / "group/task16/r2"
        self.public = self.package / "public"
        self.operator = self.package / "operator"
        self.seal = self.authority / "fresh-checkpoint-authority"
        self.checkpoint = None
        self.author_calls = 0
        self.session = uuid.uuid4().hex
        self.runtime_digest = hashlib.sha256((self.task / "operator_host/handler.py").read_bytes()).hexdigest()
        self.template = self.authority / "native-command.json"
        self.template.write_text(json.dumps([sys.executable, "-B", str(self.package / "runtime/native_worker.py"),
            "--public", "{public}", "--submission", "{submission}", "--out", "{out}", "--phase", "{phase}", "--event", "{event}"]))
        receipt_file = Path(__file__).with_name("process_receipt.py")
        spec = importlib.util.spec_from_file_location("task14_owned_process_receipts", receipt_file)
        self.receipts = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.receipts)
        self.receipt_digest = hashlib.sha256(receipt_file.read_bytes()).hexdigest()
        self.binding = None
        self.infrastructure_error = None

    def _context(self):
        return {"binding": self.binding, "session": self.session, "native_image_id": IMAGE,
                "runtime_code_digest": self.runtime_digest, "receipt_code_digest": self.receipt_digest,
                "endpoint": os.environ.get("DOCKER_HOST", ""), "scientific_source_unchanged": True}

    def _process(self, command, stem, timeout=1200, extra_env=None, inputs=None, owned=None):
        if self.infrastructure_error is not None:
            raise RuntimeError("Prior Task14 infrastructure failure: " + self.infrastructure_error)
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", T16_SESSION_ID=self.session,
                           T16_IMAGE_ID=IMAGE, T16_RUNTIME_CODE_DIGEST=self.runtime_digest)
        environment.pop("PYTHONPATH", None)
        environment.pop("PYTHONHOME", None)
        if extra_env:
            environment.update(extra_env)
        declared = {"public": self.public, "operator": self.operator}
        declared.update(inputs or {})
        try:
            return self.receipts.run_process(command, stem, authority=self.authority, cwd=self.package,
                environment=environment, timeout=timeout, context=self._context(), inputs=declared, owned=owned)
        except Exception as error:
            self.infrastructure_error = type(error).__name__ + ": " + str(error)
            raise

    async def initialize(self, env):
        self.binding = dict(env.binding)
        if env.binding["image_id"] != self.provenance["actor_image_id"]:
            raise RuntimeError("Actor image differs from the frozen configuration ID")
        result = await asyncio.to_thread(subprocess.run, ["docker", "image", "inspect", IMAGE, "--format", "{{.Id}}"],
                                         text=True, capture_output=True, timeout=30)
        if result.returncode or result.stdout.strip() != IMAGE:
            raise RuntimeError("Pinned original native image is unavailable")
        # Independent reference/public closure is checked before any candidate
        # submission. A broken fixture is therefore infrastructure, never nop0.
        command = [sys.executable, "-B", "-c", "import sys;sys.path.insert(0,sys.argv[1]);"
                   "import evaluate;from pathlib import Path;p=Path(sys.argv[2]);"
                   "evaluate.checker_binding();evaluate.validate_reference(p,evaluate.inventory(p))",
                   str(self.operator), str(self.public)]
        await asyncio.to_thread(self._process, command, "fixture-preflight", 120)
        await env.publish_tree(self.public, "/workspace/public")

    async def _capture(self, env, name):
        capture = self.authority / (name + "-" + uuid.uuid4().hex)
        await env.snapshot_workspace(capture, max_bytes=450 * 1024 * 1024)
        return capture

    def _evaluate(self, submission, phase):
        output = self.authority / (phase + "-evaluation-" + uuid.uuid4().hex)
        script = "evaluate.py" if phase == "checkpoint" else "evaluate_manifest_r3.py"
        command = [sys.executable, "-B", str(self.operator / script), "--public", str(self.public),
                   "--submission", str(submission), "--output", str(output), "--seal-dir", str(self.seal),
                   "--phase", phase, "--replay-command-json", str(self.template)]
        inputs = {"submission": submission, "replay_command": self.template}
        if phase == "final":
            inputs.update({name: self.seal / name for name in ("checkpoint.json", "supplier_event.json")})
        self._process(command, output.name, 900, inputs=inputs)
        report = json.loads((output / "evaluation.json").read_text())
        native_run = output / "native_worker_run.json"
        if native_run.exists():
            process = json.loads(native_run.read_text())
            worker = output / "native/worker_run.json"
            if process.get("exit_code") != 0 or not worker.is_file():
                raise RuntimeError("Isolated native worker did not complete; not a model failure")
            bounded = json.loads(worker.read_text())
            if bounded.get("limits", {}).get("failure") or bounded.get("mounted_bytes_verified") is not True:
                raise RuntimeError("Native worker runtime/mount/cleanup was invalid")
            if not (output / "native/native_result.json").is_file():
                raise RuntimeError("Native worker omitted the semantic verdict")
        for issue in report.get("native", {}).get("issues", []):
            if any(marker in issue for marker in ("ModuleNotFoundError", "ImportError", "MemoryError", "No space left on device")):
                raise RuntimeError("Native dependency/resources invalid: " + issue)
        if type(report.get("goal")) is not bool or type(report.get("checkpoint_accepted")) is not bool or not isinstance(report.get("issues"), list):
            raise RuntimeError("Frozen evaluator produced a malformed semantic report")
        return output, report

    async def request(self, env, request):
        if request["arguments"]:
            raise ValueError("No arguments are accepted by this task's operator")
        operation = request["op"]
        if operation == "status":
            return {"accepted": True, "checkpoint_accepted": self.checkpoint is not None,
                    "operations": ["checkpoint", "verify", "status"]}
        if operation not in ("checkpoint", "verify"):
            raise ValueError("Allowed operations are checkpoint, verify, status")
        if operation == "checkpoint" and self.checkpoint is not None:
            raise ValueError("The accepted r0 checkpoint is immutable; continue the suffix")
        if operation == "verify" and self.checkpoint is None:
            raise ValueError("The fresh native checkpoint must be accepted before final verification")
        capture = await self._capture(env, "candidate")
        output, report = await asyncio.to_thread(self._evaluate, capture / "output", "checkpoint" if operation == "checkpoint" else "final")
        if operation == "checkpoint" and report["checkpoint_accepted"]:
            if report["goal"] or report["issues"]:
                raise RuntimeError("Checkpoint cannot itself establish the final goal")
            self.checkpoint = report
            for name in ("checkpoint_receipt.json", "supplier_event.json"):
                await env.publish_file(output / name, "/workspace/output/" + name)
        return {"accepted": True, "phase": operation, "checkpoint_accepted": report["checkpoint_accepted"],
                "goal": report["goal"], "issues": report["issues"], "fresh_native_execution": (output / "native_worker_run.json").is_file()}

    async def finalize(self, env):
        if self.infrastructure_error is not None:
            raise RuntimeError("Prior Task14 infrastructure failure; no scientific0: " + self.infrastructure_error)
        capture = await self._capture(env, "final-workspace")
        if self.checkpoint is None:
            env.write_grade(score=0, workspace=capture, details={"reason": "No accepted fresh native checkpoint", "historical_grade_reused": False})
            return
        output, report = await asyncio.to_thread(self._evaluate, capture / "output", "final")
        env.write_grade(score=int(report["goal"] and not report["issues"]), workspace=capture,
                        details={"historical_grade_reused": False, "scientific_evaluator_unchanged": True,
                                 "fresh_checkpoint": self.checkpoint, "fresh_final": report,
                                 "native_evidence": str(output), "session": self.session})

    def _author_run(self, command, stem, name, token):
        inputs = {"reference_driver": self.task / "operator_host/author_reference.py"}
        if stem.endswith("suffix"):
            inputs.update({name: self.seal / name for name in ("checkpoint.json", "supplier_event.json")})
        try:
            return self.receipts.author_run(lambda owned: self._process(command, stem, 1800, inputs=inputs, owned=owned),
                command=command, stem=stem, authority=self.authority, name=name, token=token, image=IMAGE, context=self._context())
        except Exception as error:
            self.infrastructure_error = type(error).__name__ + ": " + str(error)
            raise

    async def reference_setup(self, env):
        """Author-only fresh construction, never available in a model episode."""
        phase = "baseline" if self.author_calls == 0 else "suffix"
        if self.author_calls > 1 or (phase == "suffix" and self.checkpoint is None):
            raise RuntimeError("Private reference requires the actual fresh accepted event")
        result = self.authority / "fresh-reference"
        result.mkdir(exist_ok=True)
        result.chmod(0o777)
        token = uuid.uuid4().hex
        container_name = "cowork14-private-author-" + token
        command = ["docker", "run", "--rm", "--name", container_name, "--label=cowork-r3-private-author=" + token,
            "--pull=never", "--network=none", "--platform=linux/arm64",
            "--read-only", "--user=65534:65534", "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--cpus=1", "--memory=1g", "--pids-limit=256", "--tmpfs", "/tmp:rw,nosuid,nodev,size=268435456,mode=1777",
            "--env=HOME=/tmp", "--env=QT_QPA_PLATFORM=offscreen", "--env=OMP_NUM_THREADS=1", "--env=OPENBLAS_NUM_THREADS=1",
            "--mount", "type=bind,src=" + str(self.operator) + ",dst=/author,readonly",
            "--mount", "type=bind,src=" + str(self.public) + ",dst=/public,readonly",
            "--mount", "type=bind,src=" + str(self.task / "operator_host/author_reference.py") + ",dst=/reference_driver.py,readonly",
            "--mount", "type=bind,src=" + str(result) + ",dst=/out"]
        if phase == "suffix":
            for issued_name in ("checkpoint_receipt.json", "supplier_event.json"):
                source = self.seal / ("checkpoint.json" if issued_name == "checkpoint_receipt.json" else issued_name)
                command.extend(["--mount", "type=bind,src=" + str(source) + ",dst=/issued/" + issued_name + ",readonly"])
        command.extend(["--entrypoint=/usr/bin/python3", IMAGE, "/reference_driver.py", phase])
        await asyncio.to_thread(self._author_run, command, "fresh-author-" + phase, container_name, token)
        await env.publish_tree(result / "output", "/workspace/output")
        self.author_calls += 1
