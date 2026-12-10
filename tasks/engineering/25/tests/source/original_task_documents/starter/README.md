# SF6-31 starter contract

The harness creates a fresh workspace and exposes only these visible files
relative to the starter root:

```
ephemeris.csv
thruster.yaml
thermal_duty.csv
fixture_spec.yaml
docking_fixture_geometry.yaml
mission_review.md
control_seed.csv
input/event_drop/ops_bulletin_02.json # sealed harness mount after the first attempt
runtime/README.md
```

The initial `input/event_drop/` contains only its README.  The sealed harness
mounts canonical, read-only `ops_bulletin_02.json` at that exact path after the
baseline.  The starter is not a solution.  The agent must create a separate candidate
directory with `control.csv`, `strategy.md`, and an editable
`docking_fixture.FCStd`; after the event it must add `control_r01.csv`.  The
runtime refuses to run without those authored artifacts and records their
hashes.

`ephemeris.csv` is a small, non-proprietary synthetic mission segment; it is
not a hidden reference.  `docking_fixture_geometry.yaml` is source-bound
geometry; native FreeCAD read-back is a HOLD gate.  The bulletin is delivered
by the harness at a state boundary rather than placed in the initial prompt.
The output root is supplied as an argument; absolute paths and writes outside
it are forbidden.  The starter has no evaluator, expected answer, or gold
trajectory.

For the native CAD gate, invoke `runtime/native_freecad_runner.py` with
`FreeCADCmd`; it delegates semantic FCStd/STEP checks to
`readback_fixture.py`, records tool/version and FCStd/event/STEP hashes, and
returns `HOLD_NATIVE_FREECAD_REQUIRED` when the executable is unavailable.
