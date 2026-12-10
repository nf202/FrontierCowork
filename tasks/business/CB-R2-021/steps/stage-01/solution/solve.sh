#!/bin/sh
set -eu
python3 /solution/resolve_scope.py
python3 /solution/solve.py
python3 /solution/solve_scope_extension.py

python3 /solution/portfolio_extension.py
