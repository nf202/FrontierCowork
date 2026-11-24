#!/bin/sh
# Run after candidate termination; mount this tests directory read-only.
set -eu
exec python3 -I "$(dirname "$0")/infra_envelope.py" "$@"
