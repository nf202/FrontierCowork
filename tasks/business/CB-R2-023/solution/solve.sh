#!/bin/sh
set -eu
/usr/bin/python3 /solution/solve.py
/usr/bin/python3 /solution/reference_extension.py --stage 1
