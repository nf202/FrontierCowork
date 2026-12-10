#!/bin/sh
set -eu
python3 /tests/evaluate.py
python3 /tests/focus_verify.py
