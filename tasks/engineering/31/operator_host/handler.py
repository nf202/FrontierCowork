"""Bind original bridge native checks and selected semantic-v3 to Harbor phases."""
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import uuid


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task = Path(task_dir)
        self.state = Path(authority_dir)
        path = self.task / 'tests/semantic_v3/evaluate_semantic_v3.py'
        spec = importlib.util.spec_from_file_location('bridge_semantic_' + uuid.uuid4().hex, path)
        wrapper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(wrapper)
        wrapper.ORIGINAL = self.task / 'tests/bundle/private/evaluate.py'
        self.evaluator, self.proof = wrapper.load_corrected()
        transport_path = self.task / 'operator_host/native_runtime.py'
        transport_spec = importlib.util.spec_from_file_location('bridge_native_transport_' + uuid.uuid4().hex, transport_path)
        transport = importlib.util.module_from_spec(transport_spec)
        transport_spec.loader.exec_module(transport)
        self.native_runtime = transport.NativeRuntime(self.task, self.state)
        self.evaluator['runtime'] = self.native_runtime
        self.proof['runtime_transport_revision'] = transport.REVISION
        self.proof['runtime_transport_sha256'] = sha(transport_path)
        self.proof['document_guard_sha256'] = sha(transport_path.with_name('document_guard.py'))
        self.issued = False

    async def initialize(self, env):
        probe = await env.exec(command='test -r /public/runtime/driver.py && test -d /usr/lib/freecad && command -v libreoffice',
                               user='65534:65534', timeout_sec=15)
        if probe.return_code:
            raise RuntimeError('FreeCAD/LibreOffice native environment is unavailable')

    async def request(self, env, request):
        self.native_runtime.assert_healthy()
        if request['op'] not in {'issue', 'issue_event'} or request['arguments']:
            raise ValueError('Use issue without additional arguments after the initial native solve')
        if self.issued:
            raise ValueError('Clarification is issued once per native initial revision')
        snapshot = await env.snapshot_workspace(self.state / 'initial-snapshot')
        base = snapshot / 'submission/r00'
        def issue():
            self.evaluator['secure_files'](base)
            receipt = self.evaluator['load'](base / 'receipt.json')
            expected = {'bridge.FCStd', 'bridge.step', 'load_sheet.ods', 'beam_results.csv', 'station_table.csv', 'native_readback.json', 'native.log'}
            if receipt.get('stage') != 'initial' or set(receipt.get('files', {})) != expected or {p.name for p in base.iterdir()} != expected | {'receipt.json'}:
                raise ValueError('Complete native initial artifact set is required')
            if any(sha(base / name) != value for name, value in receipt['files'].items()):
                raise ValueError('Initial receipt does not bind retained native bytes')
            verification = self.evaluator['check_revision'](base, False, enforce_design=False)
            fixture = self.task / 'tests/bundle/late_event'
            event = json.loads((fixture / 'clarification.json').read_text())
            event['baseline_receipt_sha256'] = sha(base / 'receipt.json')
            event['baseline_inventory'] = {p.name: sha(p) for p in sorted(base.iterdir())}
            issued = self.state / 'issued'
            issued.mkdir()
            (issued / 'clarification.json').write_text(json.dumps(event, indent=2) + '\n')
            (issued / 'baseline_verification.json').write_text(json.dumps(verification, indent=2) + '\n')
            shutil.copy2(fixture / 'load_clarification.pdf', issued / 'load_clarification.pdf')
            return event
        event = await asyncio.to_thread(issue)
        self.native_runtime.assert_healthy()
        for name in ('clarification.json', 'load_clarification.pdf'):
            await env.publish_file(self.state / 'issued' / name, '/workspace/event/' + name)
        self.issued = True
        return {'issued': True, 'path': '/event/clarification.json', 'baseline_receipt_sha256': event['baseline_receipt_sha256']}

    async def finalize(self, env):
        self.native_runtime.assert_healthy()
        snapshot = await env.snapshot_workspace(self.state / 'final-snapshot')
        if not self.issued:
            env.write_grade(score=0, workspace=snapshot, details={'goal_satisfied': False,
                            'reason': 'A complete initial native revision and official load clarification were not produced'})
            return
        def grade():
            try:
                return self.evaluator['evaluate'](snapshot / 'submission', self.state / 'issued/clarification.json')
            except (ValueError, FileNotFoundError, KeyError, TypeError) as error:
                return {'goal_satisfied': False, 'reason': type(error).__name__ + ': ' + str(error)}
        result = await asyncio.to_thread(grade)
        self.native_runtime.assert_healthy()
        result['evaluator_correction_version'] = 'semantic-invalidation-v3'
        result['correction_proof'] = self.proof
        env.write_grade(score=int(result.get('goal_satisfied') is True), workspace=snapshot, details=result)

