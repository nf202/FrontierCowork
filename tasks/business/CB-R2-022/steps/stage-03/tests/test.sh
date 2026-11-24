#!/bin/sh
set -eu
cd /tests
sha256sum --check context.sha256
python3 /tests/evaluate.py
