#!/usr/bin/env python3
"""Stage only unchanged participant public files into the Docker build context."""
import argparse
import hashlib
from pathlib import Path
import shutil


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=here.parent / "source/engineering_lab/_repairs/group09_16_delivery_20261008/task16/r2")
    args = parser.parse_args()
    source = args.source_root / "public"
    target = here / "environment/public"
    if not (source / "task.md").is_file():
        raise ValueError("selected public source is unavailable")
    files = sorted(path for path in source.rglob("*") if path.is_file())
    if any(path.is_symlink() for path in source.rglob("*")):
        raise ValueError("symlink in selected public input")
    for path in files:
        destination = target / path.relative_to(source)
        if destination.exists() and hashlib.sha256(destination.read_bytes()).digest() != hashlib.sha256(path.read_bytes()).digest():
            raise ValueError("existing staged public differs: " + str(destination))
    for path in files:
        destination = target / path.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            shutil.copy2(path, destination)
    if sorted(path.relative_to(target) for path in target.rglob("*") if path.is_file()) != sorted(path.relative_to(source) for path in files):
        raise ValueError("unexpected file in staged public context")
    instruction = here / "instruction.md"
    if instruction.exists() and instruction.read_bytes() != (source / "task.md").read_bytes():
        raise ValueError("existing Harbor instruction differs from selected public task")
    if not instruction.exists():
        shutil.copy2(source / "task.md", instruction)
    print(f"Staged {len(files)} selected public files; no operator/evidence/authority files copied.")


if __name__ == "__main__":
    main()
