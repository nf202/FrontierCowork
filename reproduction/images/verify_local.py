#!/usr/bin/env python3
"""
Verify all 245 manifests and 1,190 deduplicated blobs in the FrontierCowork
lossless V2 mirror directory against index.json and SHA-256 digests.
"""

import argparse
import hashlib
import json
import os
import sys


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--fast", action="store_true", help="Check file presence and sizes only (skip SHA-256 on blobs)")
    args = ap.parse_args()

    idx = json.load(open(os.path.join(args.dir, "index.json"), "r", encoding="utf-8"))
    images = idx["images"]
    needed_blobs = {}
    errors = []

    for img in images:
        repo = img["repo"]
        dhex = img["digest"].split(":", 1)[1]
        mpath = os.path.join(args.dir, "manifests", repo, "sha256", dhex + ".json")
        if not os.path.isfile(mpath):
            errors.append(f"missing manifest: {repo}@{dhex}")
            continue
        raw = open(mpath, "rb").read()
        if hashlib.sha256(raw).hexdigest() != dhex:
            errors.append(f"manifest sha256 mismatch: {mpath}")
            continue
        m = json.loads(raw.decode("utf-8"))
        for b in [m["config"]] + m["layers"]:
            bhex = b["digest"].split(":", 1)[1]
            needed_blobs[bhex] = b["size"]

    print(f"Manifests checked: {len(images)}, errors so far: {len(errors)}")
    print(f"Unique blobs referenced: {len(needed_blobs)}")

    for i, (bhex, sz) in enumerate(sorted(needed_blobs.items()), 1):
        bpath = os.path.join(args.dir, "blobs", "sha256", bhex)
        if not os.path.isfile(bpath):
            errors.append(f"missing blob: {bhex}")
            continue
        actual_sz = os.path.getsize(bpath)
        if actual_sz != sz:
            errors.append(f"blob size mismatch {bhex[:12]}: {actual_sz} != {sz}")
            continue
        if not args.fast:
            if sha256_file(bpath) != bhex:
                errors.append(f"blob sha256 mismatch: {bhex}")
        if i % 200 == 0 or i == len(needed_blobs):
            print(f"  Blobs checked: {i}/{len(needed_blobs)}")

    if errors:
        print(f"FAILED with {len(errors)} errors:")
        for e in errors[:20]:
            print(" ", e)
        sys.exit(1)

    print(f"OK: all {len(images)} manifests and {len(needed_blobs)} blobs verified.")


if __name__ == "__main__":
    main()
