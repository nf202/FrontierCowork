#!/bin/sh
set -eu
cd /tests
sha256sum --check context.sha256
/usr/bin/python3 /tests/verify.py
