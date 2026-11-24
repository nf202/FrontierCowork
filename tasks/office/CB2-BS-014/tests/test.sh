#!/bin/bash
set -u
mkdir -p /logs/verifier
rm -f /logs/verifier/reward.txt
audit_run_dir=$(mktemp -d /logs/verifier/audit.XXXXXX)
printf '%s\n' "$audit_run_dir" > /logs/verifier/latest-run.txt
python /tests/verify.py /workspace/output/report.xlsx --source /tests/original.xlsx --evidence "$audit_run_dir"
result_code=$?
case "$result_code" in
  0|1)
    if [ ! -f "$audit_run_dir/reward.txt" ]; then exit 2; fi
    cp "$audit_run_dir/reward.txt" /logs/verifier/reward.txt
    exit 0
    ;;
  *)
    rm -f /logs/verifier/reward.txt
    exit 2
    ;;
esac
