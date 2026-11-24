"""Original authoritative controller/package engine; only transport is new."""
import asyncio
import importlib.util
import json
from pathlib import Path
import shutil
import uuid

class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task_dir, self.authority = Path(task_dir), Path(authority_dir)
        source = self.task_dir / "source/engineering_lab/_repairs/task01_delivery_20261008/builder/operator"
        private = self.authority / "original-operator"
        shutil.copytree(source, private, ignore=shutil.ignore_patterns("__pycache__"))
        spec = importlib.util.spec_from_file_location("t01engine_" + uuid.uuid4().hex, private / "engine.py")
        self.engine = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.engine)
        # OCI archive import restores config IDs, not registry RepoDigests. These
        # immutable IDs are exactly the source engine's two pinned images.
        self.engine.NATIVE = "sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088"
        self.engine.ORFS = "sha256:d6b50de82a7ace6fee1ee6c1f7c91ab895096883bfa4e55fa240c87eb64f4dbe"
        transport_spec = importlib.util.spec_from_file_location("task01_native_transport_" + uuid.uuid4().hex,
                                                               Path(__file__).with_name("native_transport.py"))
        transport = importlib.util.module_from_spec(transport_spec)
        transport_spec.loader.exec_module(transport)
        transport.install(self.engine)
        self.session = self.authority / "native-session"

    async def initialize(self, env):
        await asyncio.to_thread(self.engine.init, self.session, self.task_dir / "environment/public")
        await env.publish_tree(self.session / "workspace")

    async def _capture(self, env):
        capture = self.authority / ("capture-" + uuid.uuid4().hex)
        await env.snapshot_workspace(capture)
        workspace = self.session / "workspace"
        shutil.rmtree(workspace)
        shutil.copytree(capture, workspace)
        return capture

    async def request(self, env, request):
        self.engine.assert_native_infrastructure()
        op, args = request["op"], request["arguments"]
        if op == "run":
            if set(args) != {"stage"} or args["stage"] not in ("pnr", "spice", "cad"):
                raise ValueError("run requires stage pnr/spice/cad")
        elif op not in ("bulletin", "release", "evaluate", "status") or args:
            raise ValueError("Allowed operations: run(stage), bulletin, release, evaluate, status")
        await self._capture(env)
        if op == "run":
            result = await asyncio.to_thread(self.engine.run_stage, self.session, args["stage"])
            self.engine.assert_native_infrastructure()
        elif op == "status":
            state = self.engine.load(self.session)
            result = {"runs": [{"id": r["id"], "stage": r["stage"], "exit_code": r["exit_code"]} for r in state["runs"]],
                      "bulletin_issued": state["bulletin"] is not None, "releases": len(state["releases"])}
        else:
            result = await asyncio.to_thread(getattr(self.engine, op), self.session)
        await env.publish_tree(self.session / "workspace/output", "/workspace/output")
        return result

    async def finalize(self, env):
        self.engine.assert_native_infrastructure()
        capture = await self._capture(env)
        result = await asyncio.to_thread(self.engine.evaluate, self.session)
        return env.write_grade(score=int(result.get("goal") is True), workspace=capture,
            details={"original_native_history_evaluation": result, "historical_model_score_inherited": False})
