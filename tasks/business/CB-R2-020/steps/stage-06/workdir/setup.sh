#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/spend.csv" /workspace/input/
cp "$HERE/active_rules.json" /workspace/input/
python3 "$HERE/deliver_authority_reply.py"
mkdir -p /workspace/input/months
cp "$HERE/review_scope.json" /workspace/input/
cp "$HERE/label_proposal.json" /workspace/input/
# Harbor uploads workdir files into the solver cwd. Consume the private delivery
# fixtures before control returns to the solver. The local reference-only runner
# mounts /phase read-only; that mount is not a blind-model execution context.
if [ "$HERE" = /workspace ]; then
  rm -f "$HERE/governance.json" "$HERE/scope_request.json" "$HERE/decision_register.json" "$HERE/deliver_authority_reply.py"
fi
