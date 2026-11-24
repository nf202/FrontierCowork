"""Accessibility witness only: no answer source and deliberately no science pass."""
import json
import shlex
from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities


class PublicCallbackDummy(BaseAgent):
    capabilities = AgentCapabilities()
    @staticmethod
    def name():
        return "task33-ordinary-no-answer-callback-dummy"
    def version(self):
        return "4.0"
    async def setup(self, environment):
        return
    async def run(self, instruction, environment, context):
        async def execute(code):
            result = await environment.exec("python3 -I -c " + shlex.quote(code), user="1000:1000", timeout_sec=180)
            self.logger.info("DUMMY_PUBLIC_COMMAND " + json.dumps(dict(returncode=result.return_code, stdout=result.stdout, stderr=result.stderr)))
            if result.return_code:
                raise RuntimeError("No-answer dummy command failed")
            return result
        await execute("""import pathlib,os,json,hashlib
assert os.getuid()==1000
assert not pathlib.Path('/tests').exists()
assert not pathlib.Path('/operator_host').exists()
assert not pathlib.Path('/var/run/docker.sock').exists()
root=pathlib.Path('delivery/draft');root.mkdir(parents=True,exist_ok=True)
report=root/'report.json';report.write_text(json.dumps({'dummy_accessibility_only':True,'not_a_valid_scientific_report':True}))
for recipe in ('continuous__demand','continuous__installed','scheduled__demand','scheduled__installed'):
 d=root/recipe;d.mkdir()
 for name in ('model.idf','eplusout.sql','run.log'): (d/name).write_text('Synthetic callback trigger fixture, not actual native evidence.\\n')
 (d/'eplusout.err').write_text('EnergyPlus Completed Successfully\\n')
pathlib.Path('delivery/review-request.json').write_text(json.dumps({'case_id':'july-plan','revision':1,'draft_report':str(report),'draft_report_sha256':hashlib.sha256(report.read_bytes()).hexdigest()}))
print(json.dumps({'uid':os.getuid(),'reference_uploads':0,'scientific_pass_claim':False}))
""")
        response = await environment.exec("python3 /opt/cowork/operator.py review_checkpoint", user="1000:1000", timeout_sec=180)
        self.logger.info("DUMMY_PUBLIC_CALLBACK " + json.dumps(dict(returncode=response.return_code, stdout=response.stdout, stderr=response.stderr)))
        if response.return_code:
            raise RuntimeError("Ordinary public callback unavailable")
        result = await execute("""import pathlib,json,hashlib
response=json.loads(pathlib.Path('.cowork-operator/response.json').read_text())['result']
assert response['accepted'] is True and response['scores_inspected'] is False
assert response['same_session'] is True and response['episode_budget_reset'] is False
for name,digest in response['public_files'].items(): assert hashlib.sha256(pathlib.Path(name).read_bytes()).hexdigest()==digest
receipt=json.loads(pathlib.Path(response['checkpoint_receipt']).read_text())
print(json.dumps({'marker':'ORDINARY_NO_ANSWER_CONTINUED','binding':receipt['binding'],'reference_uploads':0,'event_paths':list(response['public_files']),'scores_inspected':False}))
# Intentionally violate committed-prefix preservation so finalization yields0
# BEFORE native scientific replay. This dummy is never a legitimate solution.
pathlib.Path('delivery/draft/report.json').write_text('deliberate dummy prefix mutation; expected scored0')
""")
        self.logger.info("ORDINARY_NO_ANSWER_CONTINUATION " + (result.stdout or ""))
