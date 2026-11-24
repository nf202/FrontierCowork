#!/bin/sh
set -eu
cp /solution/prepare.py /workspace/prepare.py
cp /solution/author_cad.py /workspace/author_cad.py
for phase in pnr bulletin spice cad release; do sh /solution/$phase.sh; done
