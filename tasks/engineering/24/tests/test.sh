#!/bin/sh
set -eu
mkdir -p /logs/verifier
printf '0.0\n' > /logs/verifier/reward.txt
exec python3 /tests/revision_entry.py
