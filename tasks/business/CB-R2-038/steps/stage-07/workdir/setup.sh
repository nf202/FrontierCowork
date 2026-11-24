#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
mkdir -p /workspace/input/events /workspace/output
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/policy.json" /workspace/input/policy.json
cp "$HERE/operations.json" /workspace/input/operations.json
cp "$HERE/ownership_register.json" /workspace/input/ownership_register.json
cp "$HERE/approval_register.json" /workspace/input/approval_register.json
cp "$HERE/event.json" /workspace/input/events/event-07.json
cp "$HERE/delivery.csv" /workspace/input/deliveries/delivery-07.csv
