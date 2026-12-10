#!/bin/sh
set -eu
python3 /solution/solve.py

/usr/bin/python3 /solution/invoice_inputs.py 10
