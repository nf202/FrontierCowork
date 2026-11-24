"""Private author witness; generates all native outputs in this fresh episode."""
import json
from pathlib import Path
import shlex
from harbor.agents.base import BaseAgent
from harbor.agents.capabilities import AgentCapabilities

ROOT = Path(__file__).resolve().parent.parent


class RiverbendReference(BaseAgent):
    capabilities = AgentCapabilities()

    @staticmethod
    def name(): return "riverbend-fresh-native-reference"

    def version(self): return "r3"

    async def setup(self, environment): return

    async def run(self, instruction, environment, context):
        async def run(command, timeout=60):
            result = await environment.exec(command=command, user="60020:60020", timeout_sec=timeout)
            self.logger.info("REFERENCE_COMMAND " + json.dumps({"command": command, "returncode": result.return_code,
                "stdout": result.stdout, "stderr": result.stderr}))
            if result.return_code:
                raise RuntimeError("Native reference command failed")
        await run("mkdir -p /workspace/submission")
        await environment.upload_file(ROOT / "operator_host/reference_design.json", "/tmp/riverbend-author-design.json")
        await run("cp /tmp/riverbend-author-design.json /workspace/submission/design.json")
        await run("python3 -I /opt/cowork/operator.py baseline", 750)
        await run("python3 -I /opt/cowork/operator.py issue", 120)
        code = "from pathlib import Path;import json;p=Path('/workspace/submission/design.json');d=json.loads(p.read_text());e=json.loads(Path('/workspace/inbox/events.json').read_text());d['incident'].update(apply_events=True,acknowledged_events=[v['event_id'] for v in e['events']]);p.write_text(json.dumps(d,indent=2)+'\\n')"
        await run("python3 -I -c " + shlex.quote(code))
        await run("/usr/bin/python3 -I -S /public/launch.py --submission /workspace/submission --output /workspace/submission/output --stage full --events /workspace/inbox/events.json", 1800)
        await environment.upload_file(ROOT / "operator_host/reference_finish.py", "/workspace/reference_finish.py")
        await run("python3 -I /workspace/reference_finish.py")
