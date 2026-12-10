"""Load unchanged source-09 programs under the revised transport boundary."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import native_execution


class RoutedSubprocess:
    def __init__(self, originals, authority):
        self.originals = {str(Path(path).resolve()) for path in originals}
        self.authority = Path(authority)
        self.failure = None

    def __getattr__(self, name):
        return getattr(subprocess, name)

    def run(self, argv, *args, **kwargs):
        if (isinstance(argv, (list, tuple)) and len(argv) > 1
                and str(Path(argv[1]).resolve()) in self.originals):
            routed = [argv[0], "-I", "-B", str(Path(__file__).resolve()),
                      str(self.authority), str(Path(argv[1]).resolve()), *argv[2:]]
            if Path(argv[1]).name == "native_worker.py" and kwargs.get("timeout") is not None:
                # Native computation remains the unchanged 300-second worker
                # limit. Separate admission/inspect/removal need their own
                # bounded margin so an outer timeout cannot kill its cleanup.
                kwargs = dict(kwargs, timeout=max(kwargs["timeout"], 600))
            marker = self.authority / ("host-wrapper-" + uuid.uuid4().hex + ".json")
            row = {"schema": "exact-owned-native-completion/v2", "kind": "host-wrapper",
                   "original_argv": list(argv), "transport_argv": routed,
                   "disposition": "started", "closed": False}
            try:
                self.authority.mkdir(parents=True, exist_ok=True, mode=0o700)
                native_execution.write(marker, row)
                result = subprocess.run(routed, *args, **kwargs)
                if result.returncode:
                    raise native_execution.NativeInfrastructure("Original native wrapper did not complete")
                # Other journal rows are checked by the host after this marker closes.
                row.update(disposition="verified_native_exit", closed=True)
                native_execution.write(marker, row)
                return result
            except Exception as exc:
                self.failure = type(exc).__name__ + ": " + str(exc)
                row.update(disposition="infrastructure", error=type(exc).__name__ + ": " + str(exc))
                try:
                    native_execution.write(marker, row)
                except Exception:
                    pass  # In-memory failure still survives a host write outage.
                raise
        return subprocess.run(argv, *args, **kwargs)


def execute(authority, script, arguments):
    script, authority = Path(script).resolve(), Path(authority).resolve()
    spec = importlib.util.spec_from_file_location("unchanged_source09_" + uuid.uuid4().hex, script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if script.name == "native_worker.py":
        def bounded(argv, container, output, timeout=300, limit=2*1024*1024):
            started = time.monotonic()
            completed = native_execution.run(argv, image=module.IMAGE, user="65534:65534",
                authority=authority, timeout=timeout, prefix="task08-native", limit=limit)
            transport = output.parent / (output.name + "-transport")
            transport.mkdir(exist_ok=True)
            (transport / "native_stdout.txt").write_text(completed.stdout)
            (transport / "native_stderr.txt").write_text(completed.stderr)
            return completed, {"failure": None, "elapsed_s": time.monotonic()-started,
                "output_limit_bytes": limit,
                "output_bytes_written": len(completed.stdout.encode())+len(completed.stderr.encode()),
                "cleanup": {"container": container, "container_id":
                    completed.native_execution_record["container_id"], "client_reaped": True,
                    "container_absent": True},
                "lifecycle_receipt": completed.native_execution_receipt}
        module.bounded_native = bounded
    elif script.name in ("evaluate.py", "evaluate_rationale_r4.py"):
        worker = script.parent.parent / "runtime/native_worker.py"
        module.subprocess = RoutedSubprocess([worker], authority)
    else:
        raise native_execution.NativeInfrastructure("Unexpected original task08 entry")
    sys.argv = [str(script), *arguments]
    result = module.main()
    if hasattr(module.subprocess, "failure") and module.subprocess.failure is not None:
        raise native_execution.NativeInfrastructure("Original evaluator swallowed native infrastructure: "
            + module.subprocess.failure)
    return result


if __name__ == "__main__":
    raise SystemExit(execute(sys.argv[1], sys.argv[2], sys.argv[3:]))

