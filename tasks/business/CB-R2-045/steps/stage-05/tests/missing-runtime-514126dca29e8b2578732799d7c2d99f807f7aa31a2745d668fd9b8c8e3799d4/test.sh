#!/bin/sh
set -eu
cd /tests
sha256sum --check context.sha256
set +e
/usr/bin/python3 /tests/missing_submission.py
submission_status=$?
set -e
if [ "$submission_status" -eq 0 ]; then exit 0; fi
if [ "$submission_status" -ne 10 ]; then exit "$submission_status"; fi
cd /tests
sha256sum --check context.sha256
/usr/bin/python3 /tests/verify.py
