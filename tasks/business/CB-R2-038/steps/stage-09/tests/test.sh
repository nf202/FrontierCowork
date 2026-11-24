#!/bin/sh
set -eu
cd /tests
sha256sum -c context.sha256
/usr/bin/python3 /tests/verify.py
/usr/bin/python3 /tests/evaluate_extension.py
/usr/bin/python3 /tests/quarter038_verify.py
