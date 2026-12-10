"""MIT: OR2 Harbor adapter for the retained original Task37 scientific interface."""
import _imp
import asyncio
import importlib.util
from pathlib import Path
import shutil
import sys
import uuid


def load_local_modules(root):
    """Bind canonical run/broker imports only during this episode-local load."""
    names = ("run", "broker")
    result = {}
    _imp.acquire_lock()
    try:
        old_path = list(sys.path)
        previous = {name: sys.modules.get(name) for name in names}
        for name, relative in (("run", "public/runtime/run.py"),
                               ("broker", "operator/broker.py"), ("evaluate", "operator/evaluate.py")):
            spec = importlib.util.spec_from_file_location("or2_" + name + "_" + uuid.uuid4().hex, root / relative)
            module = importlib.util.module_from_spec(spec)
            if name in names:
                sys.modules[name] = module
            spec.loader.exec_module(module)
            result[name] = module
        return result
    finally:
        sys.path[:] = old_path
        for name in names:
            if previous[name] is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous[name]
        _imp.release_lock()


class Handler:
    def __init__(self, task_dir, authority_dir):
        self.task_dir = Path(task_dir)
        self.authority = Path(authority_dir)
        self.root = self.authority / "or2-native-source"
        shutil.copytree(self.task_dir / "operator_host/source", self.root)
        modules = load_local_modules(self.root)
        self.broker, self.evaluator = modules["broker"], modules["evaluate"]
        self.session = "harbor-" + uuid.uuid4().hex
        self.state = self.root / "operator/sessions" / self.session
        self.workspace = self.root / "workspace" / self.session
        self.state.mkdir(parents=True)
        self.workspace.mkdir(parents=True)
        spec = importlib.util.spec_from_file_location("or2_transport_" + uuid.uuid4().hex,
                                                     Path(__file__).with_name("native_runtime.py"))
        transport = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(transport)
        transport.install(self.broker, self.workspace)

    async def initialize(self, env):
        def bound_session(name):
            if name != self.session:
                raise ValueError("Only the current trial session is authorized")
            return self.state, self.workspace, env._bridge_container_id
        self.broker.session = bound_session
        self.broker._bridge_container_id = env._bridge_container_id
        self.broker.run.write(self.state / "state.json", {
            "schema": "v545-delivery-session-1", "version": "V5-45-delivery-20261008-r1",
            "name": self.session, "container": env._bridge_container_id, "revision": -1,
            "cursor": 0, "clock": -1, "commits": [], "invalidated": False,
            "public_manifest": self.broker.run.manifest(self.root / "public"),
            "model_result": None, "harbor_binding": env.binding})

    async def capture(self, env):
        path = self.authority / ("or2-capture-" + uuid.uuid4().hex)
        await env.snapshot_workspace(path)
        shutil.rmtree(self.workspace)
        shutil.copytree(path, self.workspace)
        return path

    async def request(self, env, request):
        self.broker.assert_native_infrastructure()
        operation, arguments = request["op"], request["arguments"]
        permitted = {"commit": {"project", "ack"}, "advance": set(), "finalize": {"memo"},
                     "status": set(), "verify": set()}
        if operation not in permitted or set(arguments) - permitted[operation]:
            raise ValueError("Only the declared public operations and fields are supported")
        if operation == "commit" and "project" not in arguments:
            raise ValueError("commit requires project")
        if any(not isinstance(value, str) or Path(value).is_absolute() or ".." in Path(value).parts
               for value in arguments.values()):
            raise ValueError("Operation references must be workspace-relative strings")
        await self.capture(env)
        data = {"action": operation, "session": self.session, **arguments}
        if operation == "finalize":
            data.setdefault("memo", "release_memo.json")
        result = await asyncio.to_thread(self.broker.dispatch, data)
        await env.publish_tree(self.workspace)
        return {"accepted": True, **result}

    async def finalize(self, env):
        self.broker.assert_native_infrastructure()
        captured = await self.capture(env)
        state = self.broker.run.read(self.state / "state.json")
        if len(state["commits"]) != 3 or not state.get("release_memo_sha256"):
            env.write_grade(score=0, workspace=captured,
                            details={"reason": "Native commit/comment/release lifecycle incomplete",
                                     "revision": state["revision"], "cursor": state["cursor"]})
            return
        result = await asyncio.to_thread(self.evaluator.evaluate, self.session)
        env.write_grade(score=int(result["goal_satisfied"] is True), workspace=captured, details=result)
