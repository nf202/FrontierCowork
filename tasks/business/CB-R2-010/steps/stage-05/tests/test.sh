#!/bin/sh
set -eu
cd /tests
sha256sum --check context.sha256
python3 /tests/evaluate.py
python3 /tests/evaluate_comparison.py
python3 /tests/delivered_pdf.py
python3 /tests/visual_layout.py
