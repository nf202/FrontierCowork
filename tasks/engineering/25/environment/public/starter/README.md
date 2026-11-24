# SF6-31 starter contract

New original-inputs/runtime revision: the seven small source files are newly
generated fictional data/configuration/prose; the six runtime helpers are newly
authored implementations. No real spacecraft measurements or supplied native CAD
asset is claimed. The unchanged mission_r3.json and its explicit private RK4
construction retain the current physical commission, not the inconsistent old
four-row ephemeris. Client thrust/dimensions/threshold facts are preserved, not
falsely called newly invented. JSON syntax in .yaml is valid YAML.

The new public run_pipeline.py takes --starter/--candidate/--output and optional
--phase suffix --checkpoint/--event. It combines transparent live two-body control
propagation and actual native FCStd/STEP readback; it cannot issue an operator
commitment or task reward. The official baseline/suffix API and private DOP853
grader remain unchanged. Neither a public tool status nor prose can add credit.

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

For native CAD development use Python with `runtime/native_freecad_runner.py`
and the explicit fixture/spec/geometry/output paths plus optional issued event.
It launches the actual supplied FreeCAD Python module and new readback helper;
it still opens native FCStd and exports/reimports real STEP. Missing native
dependencies produce HOLD_RUNTIME, never a text/mesh fallback or task success.
