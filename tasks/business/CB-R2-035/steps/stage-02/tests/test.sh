#!/bin/sh
set -eu
cd /tests
sha256sum --check context.sha256
python3 /tests/evaluate.py
python3 /tests/verify_materials.py
python3 /tests/scenario_verify.py
