#!/bin/sh
set -eu
mkdir -p /logs/verifier
chmod 700 /tests/evaluator
set +e
python3 -I /tests/evaluator/harbor_adapter.py
status=$?
set -e
if [ "$status" -ne 0 ]; then
    # Exit125 is infrastructure invalid. Stop all candidate processes before
    # deleting possible untrusted reward files; Harbor must not score this run.
    python3 -I -c 'import sys; sys.path.insert(0,"/tests/evaluator"); from codec_campaign import _kill_candidate_uid; _kill_candidate_uid()' || true
    rm -f /logs/verifier/reward.txt /logs/verifier/reward.json
    exit 125
fi
