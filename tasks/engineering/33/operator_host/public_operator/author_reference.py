"""New author-only witness using the SAME public callback as ordinary solvers.

Not imported by handler/provider; never selected for Luna/Astra. It constructs
actual outputs rather than importing a receipt or invoking a private callback.
"""
import json
from pathlib import Path
import shlex
import tempfile

from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities


class PublicCallbackReference(BaseAgent):
    capabilities = AgentCapabilities()
    @staticmethod
    def name():
        return "task33-public-callback-author-witness"
    def version(self):
        return "4-source-preview"
    async def setup(self, environment):
        return
    async def run(self, instruction, environment, context):
        root = environment.environment_dir.parent.parents[1] / "operator_reference33/private/reference"
        for name in ("thermal_release.py", "test_regressions.py"):
            await environment.upload_file(root / name, "/workspace/" + name)
        async def execute(command, timeout=600):
            result = await environment.exec(command, user="1000:1000", timeout_sec=timeout)
            self.logger.info("AUTHOR_PUBLIC_CALLBACK_COMMAND " + json.dumps(dict(command=command,
                returncode=result.return_code, stdout=result.stdout, stderr=result.stderr)))
            if result.return_code:
                raise RuntimeError("Author witness failed its public command")
            return result
        await execute("python3 -m unittest -v test_regressions.py", 60)
        await execute("python3 thermal_release.py --case inputs/july.json --output delivery/draft")
        statement = "import pathlib,json,hashlib;p=pathlib.Path('delivery/draft/report.json');pathlib.Path('delivery/review-request.json').write_text(json.dumps({'case_id':'july-plan','revision':1,'draft_report':str(p),'draft_report_sha256':hashlib.sha256(p.read_bytes()).hexdigest()}))"
        await execute("python3 -I -c " + shlex.quote(statement), 30)
        await execute("python3 /opt/cowork/operator.py review_checkpoint", 180)
        await execute("python3 -I -c \"import json,pathlib;d=json.loads(pathlib.Path('.cowork-operator/response.json').read_text());assert d['result']['accepted'] is True\"", 30)
        await execute("python3 thermal_release.py --case inputs/july-reviewed.json --output delivery/final")
        await environment.upload_file(root / "RELEASE.md", "/workspace/delivery/RELEASE.md")
        with tempfile.TemporaryDirectory(prefix="task33-author-regression-") as name:
            declaration = Path(name) / "regressions.json"
            declaration.write_text(json.dumps(dict(argv=["python3", "-m", "unittest", "-v", "test_regressions.py"])))
            await environment.upload_file(declaration, "/workspace/delivery/regressions.json")
