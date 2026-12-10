#!/bin/sh
set -eu
/usr/bin/python3 -B /solution/legacy.py
/usr/bin/python3 -B /solution/solve.py
/usr/bin/python3 -B /solution/finish.py
