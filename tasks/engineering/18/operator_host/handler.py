"""Harbor baseline/event delivery and unchanged native crossing evaluator."""
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import shlex


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task, self.state = Path(task_dir), Path(authority_dir)
        spec = importlib.util.spec_from_file_location('crossing_issuance', self.task/'tests/operator/issue_event.py')
        self.issuer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.issuer)
        self.baseline = False
        self.issued = False
        spec = importlib.util.spec_from_file_location('crossing_exec_attestation', self.task/'operator_host/exec_attestation.py')
        self.exec_attestation = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.exec_attestation)
        self.native_failure = None
        self.baseline_running = False

    def _check_native(self):
        if self.native_failure is not None:
            raise self.native_failure
        if self.baseline_running:
            raise self.exec_attestation.NativeInfrastructure('Official baseline has no verified terminal exec receipt')

    async def _baseline_exec(self, env, command):
        self.baseline_running = True
        try:
            result = await asyncio.to_thread(self.exec_attestation.execute,
                binding=dict(env.binding), argv=env._platform.exec_shell_args(command),
                user='65534:65534', cwd=env.task_env_config.workdir,
                environment=env._merge_env(None), memory=env.task_env_config.memory_mb*1024**2,
                cpus=env.task_env_config.cpus, authority=self.state/'baseline-execution', timeout=900)
        except BaseException as error:
            self.native_failure = self.exec_attestation.NativeInfrastructure('Crossing official baseline execution is infrastructure-invalid: '+str(error))
            if isinstance(error, Exception):
                raise self.native_failure from error
            raise
        self.baseline_running = False
        return result

    async def initialize(self, env):
        native_probe = 'import sys;sys.path[:0]=["/usr/lib/freecad/lib","/usr/lib/freecad-python3/lib"];import FreeCAD'
        probe = await env.exec(command='test -r /public/tools/run.py && command -v sumo && command -v ffmpeg && /usr/bin/python3 -c '+shlex.quote(native_probe),
                               user='65534:65534', timeout_sec=30)
        if probe.return_code:
            raise RuntimeError('Crossing native environment unavailable: '+str(probe.stdout)+str(probe.stderr))

    async def request(self, env, request):
        self._check_native()
        try:
            return await self._request(env, request)
        except (ValueError, FileNotFoundError, AssertionError):
            raise
        except BaseException as error:
            self.native_failure = self.exec_attestation.NativeInfrastructure('Crossing official transition infrastructure-invalid: '+str(error))
            if isinstance(error, Exception):
                raise self.native_failure from error
            raise

    async def _request(self, env, request):
        if request['arguments']:
            raise ValueError('Official transitions do not accept caller-controlled arguments')
        if request['op'] == 'baseline':
            if self.baseline or self.issued:
                raise ValueError('Baseline is committed once per episode')
            command = '/usr/bin/python3 /public/tools/run.py baseline --design /workspace/output/design.json --out /workspace/output/run'
            proc = await self._baseline_exec(env, command)
            (self.state/'baseline-process.json').write_text(json.dumps({'command': command, **proc})+'\n')
            if proc['returncode']:
                raise ValueError('Native baseline did not complete; inspect its native logs')
            snapshot = await env.snapshot_workspace(self.state/'baseline-snapshot', max_bytes=1073741824)
            sub = snapshot/'output'
            proof = {'completed': True, 'native_exit_code': 0, 'checkpoint_sha256': sha(sub/'run/checkpoint.json'),
                     'design_sha256': sha(sub/'design.json')}
            (self.state/'baseline-proof.json').write_text(json.dumps(proof)+'\n')
            self.baseline = True
            return {'completed': True, 'checkpoint_sha256': proof['checkpoint_sha256']}
        if request['op'] != 'issue_event' or not self.baseline or self.issued:
            raise ValueError('Complete baseline, then invoke issue_event exactly once')
        snapshot = await env.snapshot_workspace(self.state/'issuance-snapshot', max_bytes=1073741824)
        seal = await asyncio.to_thread(self.issuer.issue, snapshot/'output', self.task/'tests/public',
                                      self.state/'native-issuance.json', self.state/'baseline-proof.json')
        for name in ('event.json', 'event_receipt.json'):
            await env.publish_file(snapshot/'output/run'/name, '/workspace/output/run/'+name)
        self.issued = True
        return {'issued': True, 'event': '/workspace/output/run/event.json', 'checkpoint_sha256': seal['checkpoint_sha256']}

    async def finalize(self, env):
        self._check_native()
        snapshot = await env.snapshot_workspace(self.state/'final-snapshot', max_bytes=1073741824)
        if not self.issued:
            env.write_grade(score=0, workspace=snapshot, details={'goal_satisfied': False, 'reason': 'Native baseline and official event were not completed'})
            return
        grade = self.state/'native-grade'
        grade.mkdir()
        argv = ['docker','run','--rm','--pull=never','--network=none','--cpus=1','--memory=1024m','--pids-limit=256',
                '--cap-drop=ALL','--security-opt=no-new-privileges','--user=0:0',
                '--mount','type=bind,src='+str(snapshot/'output')+',dst=/workspace/output,readonly',
                '--mount','type=bind,src='+str(self.task/'tests')+',dst=/task,readonly',
                '--mount','type=bind,src='+str(self.state/'native-issuance.json')+',dst=/run/sealed/native-issuance.json,readonly',
                '--mount','type=bind,src='+str(grade)+',dst=/logs/verifier',
                '--entrypoint=/usr/bin/python3','cowork-repaired-18:20261029-r3','/task/operator/evaluate.py',
                '--submission','/workspace/output','--authority','/run/sealed/native-issuance.json',
                '--output','/logs/verifier/native-result.json','--scratch','/tmp/native-regeneration']
        spec=importlib.util.spec_from_file_location('crossing_native_transport',self.task/'operator_host/native_transport.py')
        transport=importlib.util.module_from_spec(spec);spec.loader.exec_module(transport)
        invocation=transport.Invocation(argv,self.state,0,0,{'/logs/verifier'})
        argv=invocation.argv
        spec=importlib.util.spec_from_file_location('crossing_exact_native_completion',self.task/'operator_host/task18_native_completion.py')
        completion=importlib.util.module_from_spec(spec);spec.loader.exec_module(completion)
        try:
            proc = await asyncio.to_thread(completion.run, argv, authority=self.state,
                                          binding=dict(env.binding), timeout=1800)
            native_reference=completion.parent_reference(proc.native_execution_receipt,binding=dict(env.binding))
            if native_reference['native_exit_code']!=proc.returncode:
                raise completion.NativeInfrastructure('Crossing final parent/native return mismatch')
        except BaseException as error:
            self.native_failure = self.exec_attestation.NativeInfrastructure('Crossing final grader native identity/completion infrastructure-invalid: '+str(error))
            if isinstance(error, Exception):
                raise self.native_failure from error
            raise
        # Readback is unreachable on partial/unknown native lifecycle evidence.
        admission=await asyncio.to_thread(invocation.finish)
        admission['native_execution']=native_reference
        (grade/'transport-receipt.json').write_text(json.dumps(admission,indent=2)+'\n')
        path = grade/'native-result.json'
        if proc.returncode not in (0,1) or not path.is_file():
            raise RuntimeError('Original crossing native grader did not return a result')
        result = json.loads(path.read_text())
        if type(result.get('goal_satisfied')) is not bool:
            raise RuntimeError('Original crossing native grader returned no semantic verdict')
        env.write_grade(score=int(result['goal_satisfied']), workspace=snapshot, details=result)
