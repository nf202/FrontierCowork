#!/bin/sh
set -eu
HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
cp "$HERE/stage_instruction.md" /workspace/instruction.md
cp "$HERE/regional_policy.json" "$HERE/delegations.json" "$HERE/revocations.json" "$HERE/holds.json" /workspace/input/
mkdir -p /workspace/input/attestations
cp "$HERE"/attestations/*.csv /workspace/input/attestations/
mkdir -p /workspace/input/authorities
cp "$HERE"/authorities/* /workspace/input/authorities/
cp "$HERE/source_publications.json" "$HERE/REGIONAL_ATTRIBUTION.md" /workspace/input/
