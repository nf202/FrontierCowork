#!/bin/sh
set -eu
python3 /tests/evaluate.py
python3 /tests/evaluate_scope_extension.py
