#!/bin/bash
set -euo pipefail
P27_TESTS_DIR="$(cd "$(dirname "$0")" && pwd)"
P27_RESULT_DIR="${P27_RESULT_DIR:-/logs/verifier}"
mkdir -p "$P27_RESULT_DIR"
chmod 700 "$P27_TESTS_DIR" "$P27_RESULT_DIR"
export PYTHONDONTWRITEBYTECODE=1
/usr/bin/python3 "$P27_TESTS_DIR/check.py" --submission "${P27_SUBMISSION:-/work/out}" --input-dir "${P27_INPUT_DIR:-/work/input}" --result "$P27_RESULT_DIR/result.json"
