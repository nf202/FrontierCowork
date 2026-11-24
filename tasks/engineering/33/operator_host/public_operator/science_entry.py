"""Fixed native-container entry point; never execute candidate source as root.

The scientific evaluator modules are copied byte-for-byte, not edited. Only
its candidate_process function starts authored code, as unprivileged UID1000.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys


def main():
    scratch = Path("/scratch")
    trusted = scratch / "trusted"
    trusted.mkdir(mode=0o700)
    shutil.copytree("/root/task33-science-ro/evaluator", trusted / "evaluator")
    shutil.copytree("/root/task33-science-ro/public", trusted / "public")
    shutil.copytree("/root/task33-authority-ro", trusted / "private")
    expected = json.loads(Path("/root/task33-source-closure.json").read_text())["scientific_files"]
    actual = {str(p.relative_to(trusted)): hashlib.sha256(p.read_bytes()).hexdigest()
              for branch in ("evaluator", "public") for p in (trusted / branch).rglob("*") if p.is_file()}
    if actual != expected:
        raise RuntimeError("Unchanged scientific-source closure mismatch")
    isolation = []
    for private in ("/root/task33-science-ro/evaluator/evaluate.py",
                    "/root/task33-authority-ro/checkpoint-key.bin",
                    "/root/task33-source-closure.json"):
        code = "import pathlib,sys\ntry:pathlib.Path(sys.argv[1]).read_bytes()\nexcept PermissionError:pass\nelse:raise SystemExit(3)"
        probe = subprocess.run(["python3", "-I", "-c", code, private], user=1000, group=1000,
                               extra_groups=[], capture_output=True, timeout=10)
        if probe.returncode:
            raise RuntimeError("Native adapter did not isolate its private input mounts from UID1000")
        isolation.append(dict(path=private, uid=1000, private_read_denied=True))
    # evaluate() seals/chowns its input and creates fresh runtime copies. A
    # writable private Linux scratch copy is essential; no host input mutation.
    candidate = scratch / "candidate"
    shutil.copytree("/candidate-ro", candidate)
    tmp = scratch / "tmp"
    tmp.mkdir(mode=0o755)
    os.environ["TMPDIR"] = str(tmp)
    import tempfile
    tempfile.tempdir = str(tmp)
    sys.path.insert(0, str(trusted / "evaluator"))
    from evaluate import evaluate
    result = evaluate(candidate, trusted / "public", trusted / "private/event.json",
                      trusted / "result.json", Path("/attempt-id").read_text().strip())
    result["operator_adapter_private_mount_probes"] = isolation
    # The existing evaluator establishes candidate descendant closure before
    # this trusted-only output is materialized. Never export a candidate path.
    Path("/scratch/result.json").write_text(json.dumps(result, allow_nan=False) + "\n")
    return 125 if result.get("evaluation_status") == "invalid" else 0


if __name__ == "__main__":
    raise SystemExit(main())
