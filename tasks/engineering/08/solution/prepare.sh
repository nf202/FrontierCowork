#!/bin/sh
set -eu
# Create editable candidate-owned directories before the private author inputs
# are uploaded. The upload transport runs as root and preserves input modes.
mkdir -p /workspace/output/r0 /workspace/output/r1
test -w /workspace/output
