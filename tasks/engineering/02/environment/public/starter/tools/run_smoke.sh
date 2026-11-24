#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
owned_work=0
if [ -n "${SMOKE_OUTPUT_DIR:-}" ]; then
  work="$SMOKE_OUTPUT_DIR"
else
  work="$(mktemp -d)"
  owned_work=1
fi
mkdir -p "$work"
if [ "$owned_work" -eq 1 ]; then
  trap 'rm -rf "$work"' EXIT
fi
task="${1:-01}"
printf 'task=%s root=%s\n' "$task" "$root"
test -s "$root/ASSET_MANIFEST.tsv"
case "$task" in
  01) command -v ngspice >/dev/null 2>&1 && command -v openroad >/dev/null 2>&1 && ngspice -b "$root/assets/power.cir" -o "$root/smoke_power.log" || { echo 'HOLD: ngspice or openroad unavailable'; exit 125; } ;;
  02)
    command -v netconvert >/dev/null 2>&1 || { echo 'HOLD: netconvert unavailable'; exit 125; }
    netconvert --node-files "$root/assets/nodes.nod.xml" --edge-files "$root/assets/edges.edg.xml" --output-file "$work/smoke.net.xml" >/dev/null 2>"$work/netconvert.log" || { echo 'HOLD: netconvert failed'; exit 125; }
    python3 - "$root/assets/edges.edg.xml" "$root/assets/demand.rou.xml" "$root/assets/detectors.add.xml" "$work/smoke.net.xml" <<'PY'
import sys,xml.etree.ElementTree as ET
edges={e.attrib['id'] for e in ET.parse(sys.argv[1]).getroot().findall('edge')}
for route in ET.parse(sys.argv[2]).getroot().findall('route'):
    unknown=set(route.attrib.get('edges','').split())-edges
    assert not unknown, f'route references unknown edges: {sorted(unknown)}'
network=ET.parse(sys.argv[4]).getroot()
lane_ids={l.attrib['id'] for e in network.findall('.//edge') for l in e.findall('lane')}
for det in ET.parse(sys.argv[3]).getroot().findall('inductionLoop'):
    assert det.attrib['lane'] in lane_ids, f'detector lane missing: {det.attrib["lane"]}'
print('sumo_smoke routes and detector lanes verified')
PY
    ;;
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
  07) command -v energyplus >/dev/null 2>&1 || { echo 'HOLD: EnergyPlus unavailable'; exit 125; }; python3 - "$root/assets/feeder.xml" <<'PY'
import sys, xml.etree.ElementTree as ET
r=ET.parse(sys.argv[1]).getroot(); print('feeder_root',r.tag)
PY
    ;;
  08) command -v netconvert >/dev/null 2>&1 && (command -v freecad >/dev/null 2>&1 || command -v FreeCAD >/dev/null 2>&1) && netconvert --node-files "$root/assets/nodes.nod.xml" --edge-files "$root/assets/edges.edg.xml" --output-file "$root/smoke.net.xml" || { echo 'HOLD: netconvert or FreeCAD unavailable'; exit 125; } ;;
  09) test -s "$root/assets/part_mesh.stl" && command -v ffprobe >/dev/null 2>&1 || { echo 'HOLD: mesh or ffprobe unavailable'; exit 125; } ;;
  10) command -v ngspice >/dev/null 2>&1 && command -v openroad >/dev/null 2>&1 && command -v yosys >/dev/null 2>&1 && ngspice -b "$root/assets/converter.cir" -o "$root/smoke_converter.log" || { echo 'HOLD: ngspice/openroad/yosys unavailable'; exit 125; } ;;
esac
echo "smoke input checks complete; native output is required for release"
