#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
task="${1:-01}"
printf 'task=%s root=%s\n' "$task" "$root"
test -s "$root/ASSET_MANIFEST.tsv"
case "$task" in
  01) command -v ngspice >/dev/null 2>&1 && command -v openroad >/dev/null 2>&1 && ngspice -b "$root/assets/power.cir" -o "$root/smoke_power.log" || { echo 'HOLD: ngspice or openroad unavailable'; exit 125; } ;;
  02) command -v netconvert >/dev/null 2>&1 && netconvert --node-files "$root/assets/nodes.nod.xml" --edge-files "$root/assets/edges.edg.xml" --output-file "$root/smoke.net.xml" || { echo 'HOLD: netconvert unavailable'; exit 125; } ;;
  03) python3 -c 'import scipy, mujoco' 2>/dev/null || { echo 'HOLD: SciPy or MuJoCo unavailable'; exit 125; }; python3 - "$root/assets/measurements.csv" <<'PY'
import csv, pathlib, sys
p=pathlib.Path(sys.argv[1])
with p.open() as f: rows=list(csv.reader(f))
assert len(rows)>1 and len(rows[0])>=3
print('measurement_rows',len(rows)-1)
PY
    ;;
  04) test -s "$root/assets/fixture.stl" && (command -v freecad >/dev/null 2>&1 || command -v FreeCAD >/dev/null 2>&1) || { echo 'HOLD: FreeCAD or mesh input unavailable'; exit 125; } ;;
  05) test -s "$root/assets/navboard.kicad_pcb" || { echo 'HOLD: KiCad board missing'; exit 125; }; command -v kicad-cli >/dev/null 2>&1 && command -v ngspice >/dev/null 2>&1 || { echo 'HOLD: kicad-cli or ngspice unavailable'; exit 125; } ;;
  06) command -v blender >/dev/null 2>&1 || { echo 'HOLD: Blender unavailable'; exit 125; }; python3 -c 'import mujoco' 2>/dev/null || { echo 'HOLD: MuJoCo Python unavailable'; exit 125; }; python3 - "$root/assets/robot_skeleton.urdf" <<'PY'
import sys, xml.etree.ElementTree as ET
root=ET.parse(sys.argv[1]).getroot(); assert root.tag=='robot'; print('links',len(root.findall('link')),'joints',len(root.findall('joint')))
PY
    ;;
  07)
    command -v python3 >/dev/null 2>&1 || { echo 'HOLD_RUNTIME: Python orchestration runtime unavailable'; exit 125; }
    energyplus_bin="${ENERGYPLUS_BIN:-$root/tools/energyplus_container.sh}"
    test -x "$energyplus_bin" || { echo 'HOLD_RUNTIME: pinned EnergyPlus wrapper unavailable'; exit 125; }
    "$energyplus_bin" --version | grep -F 'EnergyPlus, Version 22.1.0' >/dev/null || { echo 'HOLD_RUNTIME: pinned EnergyPlus image/version unavailable'; exit 125; }
    submission="${SF07_SUBMISSION:-}"
    test -n "$submission" && test -d "$submission" || { echo 'HOLD: set SF07_SUBMISSION to an agent-owned submission directory'; exit 125; }
    restoration_submission="${SF07_RESTORATION_SUBMISSION:-$submission}"
    test -d "$restoration_submission" || { echo 'HOLD: SF07_RESTORATION_SUBMISSION is not a directory'; exit 125; }
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp"' EXIT
    export ENERGYPLUS_BIN="$energyplus_bin"
    export SF07_FROZEN_MANIFEST="${SF07_FROZEN_MANIFEST:-$root/../runtime/frozen_source_manifests/07.json}"
    python3 "$root/tools/run_study.py" --root "$root" --workspace "$tmp" --phase reset
    test ! -e "$tmp/state/protection_bulletin.json"
    python3 "$root/tools/run_study.py" --root "$root" --workspace "$tmp" --phase baseline --submission "$submission"
    test -s "$tmp/state/protection_bulletin.json"
    python3 "$root/tools/run_study.py" --root "$root" --workspace "$tmp" --phase restoration --submission "$restoration_submission"
    test -s "$tmp/artifacts/reliability_baseline.json"
    test -s "$tmp/artifacts/reliability_restoration.json"
    test -s "$tmp/artifacts/reconciliation.csv"
    test "$(grep -c 'baseline_committed' "$tmp/state/ledger.jsonl")" -eq 1
    test "$(grep -c 'bulletin_released' "$tmp/state/ledger.jsonl")" -eq 1
    test "$(grep -c 'restoration_committed' "$tmp/state/ledger.jsonl")" -eq 1
    python3 - "$root/assets/feeder.xml" "$root/assets/topology.svg" <<'PY'
import sys, xml.etree.ElementTree as ET
f=ET.parse(sys.argv[1]).getroot(); s={x.attrib['id'] for x in f.findall('section')}
g=ET.parse(sys.argv[2]).getroot(); q={x.attrib['data-section'] for x in g.findall('{http://www.w3.org/2000/svg}line') if 'data-section' in x.attrib}
assert s == q, (s, q)
print('feeder_svg_sections', len(s))
PY
    echo 'smoke_ok: XML/SVG, state gate, baseline, bulletin, restoration ledger'
    ;;
  08) command -v netconvert >/dev/null 2>&1 && (command -v freecad >/dev/null 2>&1 || command -v FreeCAD >/dev/null 2>&1) && netconvert --node-files "$root/assets/nodes.nod.xml" --edge-files "$root/assets/edges.edg.xml" --output-file "$root/smoke.net.xml" || { echo 'HOLD: netconvert or FreeCAD unavailable'; exit 125; } ;;
  09) test -s "$root/assets/part_mesh.stl" && command -v ffprobe >/dev/null 2>&1 || { echo 'HOLD: mesh or ffprobe unavailable'; exit 125; } ;;
  10) command -v ngspice >/dev/null 2>&1 && command -v openroad >/dev/null 2>&1 && command -v yosys >/dev/null 2>&1 && ngspice -b "$root/assets/converter.cir" -o "$root/smoke_converter.log" || { echo 'HOLD: ngspice/openroad/yosys unavailable'; exit 125; } ;;
esac
echo "smoke input checks complete; native output is required for release"
