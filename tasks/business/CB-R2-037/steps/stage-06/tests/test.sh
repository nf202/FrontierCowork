#!/bin/sh
set -eu
cd /tests
sha256sum --check context.sha256
if /usr/bin/python3 -B /tests/output_presence.py; then
  :
else
  presence_rc=$?
  if [ "$presence_rc" -eq 10 ]; then exit 0; fi
  exit "$presence_rc"
fi
/usr/bin/python3 -B /tests/legacy_verify.py
/usr/bin/python3 -B /tests/verify.py
/usr/bin/python3 -B /tests/new_verify.py
