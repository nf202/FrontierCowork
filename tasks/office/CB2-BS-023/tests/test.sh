#!/bin/bash
# Harbor wrapper. Optional path overrides allow isolated local author testing.
set -u
VERIFIER_LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
SUBMISSION_PATH="${SUBMISSION_PATH:-/workspace/output/report.xlsx}"
mkdir -p "$VERIFIER_LOG_DIR"
rm -f "$VERIFIER_LOG_DIR/reward.txt"
SCRIPT_DIR="$(cd -- "$(dirname -- "$0")" && pwd)"
EVIDENCE_DIR="$(mktemp -d "$VERIFIER_LOG_DIR/native-run-XXXXXX")"
rmdir "$EVIDENCE_DIR"
python "$SCRIPT_DIR/code/verify.py" "$SUBMISSION_PATH" "$EVIDENCE_DIR"
result=$?
if [ "$result" -eq 2 ]; then
  exit 2
elif [ "$result" -eq 1 ]; then
  printf '1\n' > "$VERIFIER_LOG_DIR/reward.txt"
  exit 0
else
  printf '0\n' > "$VERIFIER_LOG_DIR/reward.txt"
  exit 0
fi
