#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
# A reused log directory must never retain a reward from a prior execution.
rm -f /logs/verifier/reward.txt /logs/verifier/result.json
infra_failure() {
 local original_exit=$?
 trap - ERR
 rm -f /logs/verifier/reward.txt
 printf '{"status":"infrastructure_invalid","technical_diagnostic":null,"strict":null,"strict_pass":null,"entry_exit":%s}\n' "$original_exit" > /logs/verifier/result.json
 exit 78
}
trap infra_failure ERR
mkdir /logs/verifier/evidence
if [ -f /work/out/evidence.xlsx ]; then
 if /usr/bin/python3 -c 'from openpyxl import load_workbook; load_workbook("/work/out/evidence.xlsx").close()' > /logs/verifier/evidence/package_open.log 2>&1; then
  if /usr/bin/python3 /tests/native.py /work/out/evidence.xlsx /logs/verifier/evidence > /logs/verifier/evidence/native.stdout 2> /logs/verifier/evidence/native.stderr; then
   native_exit=0
  else
   native_exit=$?
  fi
  printf '%s\n' "$native_exit" > /logs/verifier/evidence/native.exit
  /usr/bin/python3 /tests/evidence.py /logs/verifier/evidence
  test "$native_exit" -eq 0
 fi
fi
/usr/bin/python3 /tests/evidence.py /logs/verifier/evidence
/usr/bin/python3 /tests/check.py --input-dir /tests/input --output-dir /work/out --native-dir /logs/verifier/evidence --result /logs/verifier/result.json
