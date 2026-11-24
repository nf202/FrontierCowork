#!/usr/bin/env bash
set -euo pipefail

# Task-facing native wrapper for the auxiliary EnergyPlus image.  run_study.py
# passes absolute host paths; mounting each path at the same absolute location
# keeps its output hashes and provenance meaningful inside the container.
image='nrel/energyplus:22.1.0@sha256:f5049166677456ca9d7aa88c514119b4ff893b92be7e10c0c30e53eea4d3494b'
image_digest='sha256:f5049166677456ca9d7aa88c514119b4ff893b92be7e10c0c30e53eea4d3494b'
if [[ "${1:-}" == "--version" ]]; then
  exec docker run --rm --platform linux/amd64 "$image" energyplus --version
fi
command -v docker >/dev/null 2>&1 || { echo 'HOLD_RUNTIME: docker is unavailable' >&2; exit 125; }
# The reference is digest-qualified. Inspecting the local image before the
# run prevents an unpinned tag or a stale local alias from masquerading as the
# declared native runtime.
local_digest="$(docker image inspect "$image" --format '{{index .RepoDigests 0}}' 2>/dev/null || true)"
[[ "$local_digest" == *"@$image_digest" ]] || {
  echo "HOLD_RUNTIME: pinned EnergyPlus image is unavailable ($image_digest)" >&2
  exit 125
}
args=("$@")
weather=''; outdir=''; idf=''; previous=''
for arg in "${args[@]}"; do
  if [[ "$previous" == '-w' ]]; then weather="$arg"; fi
  if [[ "$previous" == '-d' ]]; then outdir="$arg"; fi
  if [[ "$arg" == *.idf ]]; then idf="$arg"; fi
  previous="$arg"
done
[[ -n "$weather" && -f "$weather" ]] || { echo 'HOLD: EnergyPlus weather path is missing' >&2; exit 125; }
[[ -n "$outdir" ]] || { echo 'HOLD: EnergyPlus output directory is missing' >&2; exit 125; }
[[ -n "$idf" && -f "$idf" ]] || { echo 'HOLD: EnergyPlus IDF path is missing' >&2; exit 125; }
mkdir -p "$outdir"
exec docker run --rm --platform linux/amd64 \
  -v "$weather:$weather:ro" -v "$idf:$idf:ro" -v "$outdir:$outdir:rw" \
  "$image" energyplus "${args[@]}"
