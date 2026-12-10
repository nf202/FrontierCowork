"""Harbor phase transport; the original native engineering evaluator is unchanged."""
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task = Path(task_dir)
        self.state = Path(authority_dir)
        spec = importlib.util.spec_from_file_location("riverbend_original_issuance", self.task / "private/issue_event.py")
        self.issuer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.issuer)
        self.baseline = None
        self.issued = False
        spec = importlib.util.spec_from_file_location('riverbend_exec_attestation', self.task/'operator_host/exec_attestation.py')
        self.exec_attestation = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.exec_attestation)
        self.native_failure = None
        self.baseline_running = False
        spec = importlib.util.spec_from_file_location('riverbend_exact_final_native',self.task/'operator_host/native_execution.py')
        self.final_native = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.final_native)

    def _check_native(self):
        self.final_native.assert_healthy(self.state/'native-lifecycle')
        if self.native_failure is not None:
            raise self.native_failure
        if self.baseline_running:
            raise self.exec_attestation.NativeInfrastructure('Official baseline has no verified terminal exec receipt')

    async def _baseline_exec(self, env, command):
        reference = sys.modules.get('reference_agent')
        if reference is not None:
            expected = self.task/'operator_host/reference_agent.py'
            if (Path(reference.__file__).resolve() != expected.resolve() or
                    Path(reference.ROOT).resolve() != self.task.resolve() or
                    Path(reference.RiverbendReference.run.__code__.co_filename).resolve() != expected.resolve()):
                raise self.exec_attestation.NativeInfrastructure('Loaded private reference source closure differs from this task')
            closure = {'module_file':str(Path(reference.__file__).resolve()),
                       'class':'reference_agent.RiverbendReference',
                       'run_code_filename':reference.RiverbendReference.run.__code__.co_filename,
                       'ROOT':str(reference.ROOT), 'baseline_binding':dict(env.binding),
                       'files':{name:sha(self.task/'operator_host'/name) for name in
                                ('reference_agent.py','reference_design.json','reference_finish.py')}}
            (self.state/'actual-reference-source-closure.json').write_text(json.dumps(closure,indent=2)+'\n')
        self.baseline_running = True
        try:
            result = await asyncio.to_thread(self.exec_attestation.execute,
                binding=dict(env.binding), argv=env._platform.exec_shell_args(command),
                user='60020:60020', cwd=env.task_env_config.workdir,
                environment=env._merge_env(None), memory=env.task_env_config.memory_mb*1024**2,
                cpus=env.task_env_config.cpus, authority=self.state/'baseline-execution', timeout=660)
        except BaseException as error:
            self.native_failure = self.exec_attestation.NativeInfrastructure('Riverbend official baseline execution is infrastructure-invalid: '+str(error))
            if isinstance(error, Exception):
                raise self.native_failure from error
            raise
        self.baseline_running = False
        return result

    async def initialize(self, env):
        probe = await env.exec(command="/usr/bin/python3 -I -S -c 'import os; assert os.path.isfile(\"/public/launch.py\")' && energyplus --version && sumo --version",
                               user="60020:60020", timeout_sec=30)
        if probe.return_code:
            raise RuntimeError("Riverbend native runtime unavailable: " + str(probe.stderr))
        (self.state / "runtime-preflight.json").write_text(json.dumps({"stdout": probe.stdout, "returncode": probe.return_code}) + "\n")

    async def request(self, env, request):
        self._check_native()
        try:
            return await self._request(env, request)
        except (ValueError, FileNotFoundError, AssertionError):
            raise
        except BaseException as error:
            self.native_failure = self.exec_attestation.NativeInfrastructure('Riverbend official transition infrastructure-invalid: '+str(error))
            if isinstance(error, Exception):
                raise self.native_failure from error
            raise

    async def _request(self, env, request):
        if request["arguments"]:
            raise ValueError("baseline/issue accept no caller-controlled arguments")
        if request["op"] == "baseline":
            if self.baseline is not None or self.issued:
                raise ValueError("Committed baseline is append-only; use a fresh episode")
            command = "/usr/bin/python3 -I -S /public/launch.py --submission /workspace/submission --output /workspace/baseline --stage baseline"
            proc = await self._baseline_exec(env, command)
            (self.state / "baseline-process.json").write_text(json.dumps({"argv": command, **proc}) + "\n")
            if proc['returncode']:
                # A user-invalid design is a rejected request, not success.
                raise ValueError("Native baseline did not complete; inspect /workspace/baseline logs")
            self.baseline = await env.snapshot_workspace(self.state / "baseline-snapshot", max_bytes=1073741824)
            checkpoint = self.baseline / "baseline/checkpoint.json"
            proof = {"completed": True, "native_exit_code": 0, "checkpoint_sha256": sha(checkpoint),
                     "design_sha256": sha(self.baseline / "submission/design.json")}
            (self.state / "baseline_proof.json").write_text(json.dumps(proof, indent=2) + "\n")
            return {"completed": True, "checkpoint": "/workspace/baseline/checkpoint.json",
                    "checkpoint_sha256": proof["checkpoint_sha256"]}
        if request["op"] != "issue":
            raise ValueError("Supported official operations: baseline, issue")
        if self.baseline is None or self.issued:
            raise ValueError("Complete exactly one trusted baseline before issue")
        snapshot = await env.snapshot_workspace(self.state / "issuance-snapshot", max_bytes=1073741824)
        result = self.issuer.issue(snapshot, self.task / "public", self.state / "authority.json",
                                   self.state / "baseline_proof.json")
        for name in ("events.json", "issue_receipt.json"):
            await env.publish_file(snapshot / "inbox" / name, "/workspace/inbox/" + name)
        self.issued = True
        return result

    async def finalize(self, env):
        self._check_native()
        snapshot = await env.snapshot_workspace(self.state / "final-snapshot", max_bytes=1073741824)
        sub = snapshot / "submission"
        if not self.issued:
            env.write_grade(score=0, workspace=snapshot,
                            details={"goal_satisfied": False, "reason": "Required native baseline and incident issuance were not completed"})
            return
        contract = json.loads((self.task / "public/contract.json").read_text())
        missing = [name for name in contract["submission"]["required"] if not (sub / name).is_file()]
        if missing:
            env.write_grade(score=0, workspace=snapshot,
                            details={"goal_satisfied": False, "checks": [{"name": "complete_submission", "passed": False, "missing": missing}]})
            return
        grade_dir = self.state / "native-grade"
        grade_dir.mkdir()
        args = ["docker", "run", "--rm", "--pull=never", "--platform=linux/amd64",
                "--network=none", "--cpus=1", "--memory=1536m", "--pids-limit=128",
                "--cap-drop=ALL", "--security-opt=no-new-privileges", "--user=0:0",
                "--mount", "type=bind,src=" + str(sub) + ",dst=/workspace/submission,readonly",
                "--mount", "type=bind,src=" + str(self.state / "authority.json") + ",dst=/run/riverbend-authority/authority.json,readonly",
                "--mount", "type=bind,src=" + str(grade_dir) + ",dst=/logs/verifier",
                "--entrypoint=/usr/bin/python3", "cowork-repaired-20-verifier:20261029-r3", "-I", "-S", "/tests/verify_entry.py"]
        spec=importlib.util.spec_from_file_location('riverbend_native_transport',self.task/'operator_host/native_transport.py')
        transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
        invocation=transport.Invocation(args,self.state,0,0,{'/logs/verifier'})
        args=invocation.argv
        image = 'sha256:41f8bb4a9e8b9f8a98992816e804caf3ff57c26316088dc5dc06e3557c15f11a'
        if invocation.receipt['immutable_image_id'] != image:
            raise RuntimeError('Riverbend final grader immutable image differs from selected source')
        proc = await asyncio.to_thread(self.final_native.run,args,image=image,user='0:0',
            authority=self.state/'native-lifecycle',timeout=1800,prefix='task20-final-native',
            limit=32*1024*1024,merge=False)
        (grade_dir/'host.stdout').write_text(proc.stdout)
        (grade_dir/'host.stderr').write_text(proc.stderr)
        (grade_dir/'host.log').write_text(proc.stdout+proc.stderr)
        admission=await asyncio.to_thread(invocation.finish)
        (grade_dir / "host-receipt.json").write_text(json.dumps({"argv": args, "returncode": proc.returncode,
            'stdout':proc.stdout,'stderr':proc.stderr,'native_transport':admission,
            'native_execution_receipt':proc.native_execution_receipt,
            'native_execution_record':proc.native_execution_record}) + "\n")
        self._check_native()
        reward = grade_dir / "reward.txt"
        if proc.returncode not in (0, 1) or not reward.is_file() or (grade_dir / "infra_error.json").exists():
            raise RuntimeError("Original Riverbend native grader did not return a scientific verdict; see host native-grade evidence")
        value = float(reward.read_text())
        if value not in (0, 1):
            raise RuntimeError("Invalid Riverbend binary verdict")
        details = json.loads((grade_dir / "result.json").read_text())
        env.write_grade(score=value, workspace=snapshot, details=details)

