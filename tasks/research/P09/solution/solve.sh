#!/bin/sh
set -eu
# Verifier/Oracle-only mount, never initial Agent image. Phase supplied by trusted integration.
: "${P09_STAGE:?trusted integration must set draft or revision}"
python /solution/reference.py --input-dir /work/input --output-dir /work/out --stage "$P09_STAGE"
