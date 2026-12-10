#!/usr/bin/env python3
"""Freeze exact public/production bytes for one new operator broker session.

This creates no readiness assertion and never launches a native process/model.
It refuses existing seals; retain them and use a new delivery revision if needed.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys

from runtime import NATIVE_IMAGE, ROOT, canonical, sha


def main():
    public = ROOT / "builder" / "public"
    files = sorted(public.rglob("*"))
    if not public.is_dir() or any(p.is_symlink() or (not p.is_dir() and not p.is_file()) for p in files):
        raise ValueError("public tree is missing or contains nonregular objects")
    inventory = {"files": [{"path": str(p.relative_to(public)), "sha256": sha(p)} for p in files if p.is_file()]}
    import hashlib
    digest = hashlib.sha256(canonical(inventory)).hexdigest()
    source_identity = json.loads((ROOT / "task_identity.json").read_text())
    task = {k: source_identity[k] for k in ("display_id", "canonical_id", "source_identity_version", "version")}
    production = ROOT / "builder" / "operator"
    code = [{"path": str(production / rel), "sha256": sha(production / rel)} for rel in ("engine.py", "native/run.py", "native/cad.py")]
    config = {"schema": "task01-scoped-runtime/v1", "task": task, "public_root": str(public),
              "frozen_inventory": str(ROOT / "freeze_inventory.json"), "public_digest": digest,
              "engine": str(production / "engine.py"), "engine_code": code, "native_image": NATIVE_IMAGE,
              "hard_model_tool_confinement": False, "admission_status": "NOT_ASSERTED_BY_FREEZE",
              "model_started": False, "model_result": None}
    destinations = [(ROOT / "freeze_inventory.json", inventory), (ROOT / "runtime_config.json", config)]
    if any(path.exists() or path.is_symlink() for path, _ in destinations):
        raise ValueError("freeze exists; preserve it and select a new delivery revision")
    for path, value in destinations:
        with path.open("x") as stream:
            stream.write(json.dumps(value, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"public_digest": digest, "public_files": len(inventory["files"]), "engine_code": code,
                      "admission_status": "NOT_ASSERTED_BY_FREEZE", "native_or_model_started": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"status": "NOT_READY", "error": str(exc)}))
        raise SystemExit(1)
