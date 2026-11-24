#!/bin/sh
set -eu
SF5_AUTHOR_CAD_OUT=/workspace/output/submission/cad /usr/bin/freecadcmd /workspace/author_cad.py
python3 /opt/cowork/operator.py run --arguments '{"stage":"cad"}'
