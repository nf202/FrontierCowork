#!/usr/bin/env python3
"""Record pristine operator preflight without consuming a candidate request."""
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import runtime


def ref(path):
    path = Path(path).resolve()
    return {"path": str(path), "sha256": runtime.sha(path)}


def main():
    run_id = "candidate-02"
    root = runtime.session_root(run_id)
    conf = runtime.config()
    state, inspected, boundary = runtime.inspect(run_id, conf)
    assert inspected["State"]["Running"] and not inspected["State"]["Paused"]
    assert state["model_started"] is False and state["model_result"] is None
    assert list((root / "broker/commands").iterdir()) == []
    assert list((root / "broker/facade_commands").iterdir()) == []
    files = sorted(str(p.relative_to(root / "workspace/output")) for p in (root / "workspace/output").rglob("*") if p.is_file())
    assert files == ["events.json"], files
    private = json.loads((root / "private/state.json").read_text())
    assert private["runs"] == [] and private["bulletin"] is None and private["releases"] == []
    result = runtime.engine(conf, root, "evaluate", timeout=60)
    evaluation = json.loads(result.stdout)
    assert result.returncode == 0 and evaluation["goal"] is False
    report = {"schema": "task01-pristine-v2", "passed": True, "run_id": run_id,
              "state": ref(root / "broker/state.json"), "container_id": state["container_id"],
              "endpoint": ref(root / "broker/endpoint.py"), "broker_argv": state["broker_argv"],
              "task": conf["task"], "public_digest": conf["public_digest"], "engine_code": conf["engine_code"],
              "production_transport": [ref(runtime.ROOT / "operator" / name) for name in ("runtime.py", "candidate.py", "candidate_facade.py")],
              "boundary": boundary, "output_files": files, "candidate_requests": 0,
              "initial_goal": False, "evaluation": evaluation, "evaluation_exit_code": result.returncode,
              "model_started": False, "model_result": None, "hard_model_tool_confinement": False}
    path = root / "broker/pristine_preflight_v2.json"
    with path.open("x") as out:
        out.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"preflight": ref(path), "passed": True, "container_id": state["container_id"]}, indent=2))


if __name__ == "__main__":
    main()
