# 01 — Edge-controller power ECO and package release

## Engineering objective

Close a small SKY130 edge-controller release after a power-budget change.  The
controller has an RTL/P&R tree, an LTM4648-like analog power-module schematic,
and a parametric package fixture.  A signed ECO bulletin appears only after the
first complete P&R run: the allowed rail droop and thermal envelope tighten and
one protected mounting datum is declared non-movable.  The engineer must decide
which stage to revisit, rather than blindly applying a preset.

## Inputs and deliverables

The public starter is under `starter/assets/`: `edge_controller.sv`, `flow.sdc`,
and `openroad_config.mk` are the SKY130 RTL/P&R entry; `power.cir`,
`loadstep.csv`, and `analog_monitor.sp` are the ngspice inputs; and
`package_fixture.FCStd`, `package_envelope.step`, and `eco_initial.md` are the
editable package/datum and initial brief. `starter/ASSET_MANIFEST.tsv` is the
read-only content manifest. Before a native stage, create
`output/submission/{rtl,spice,cad}` containing the agent's revised artifacts
and `output/revision.json` containing a decision and changed paths. The frozen runtime supplies the pinned PDK/ORFS
sidecar and the signed late bulletin; neither is embedded in the public
starter.

The output must remain editable and rerunnable: a P&R workspace with every run
log and report; the completed ngspice schematic/raw waveform; a FreeCAD package
model and STEP export; a revisioned ECO decision log; and one manifest linking
all artifacts by content hash.  A hold with honest evidence is acceptable when
the native runtime cannot run, but a fabricated pass is not.

## State and non-reversible boundaries

The initial pass budget is eight full P&R runs.  Each completed flow consumes a
run even when it fails.  A P&R report supplies the actual switching/load bounds
to the ngspice load step; the worst measured thermal pad envelope constrains
the package model.  The ECO bulletin changes the electrical and package
constraints after run one.  The first `release-candidate` event is append-only:
it can be superseded by a new revision, never deleted or edited in place.

The agent must preserve RTL, the protected package datum, and previous run
artifacts.  It must show why it chose retune, rollback, or hold.  The final
manifest is valid only when P&R, SPICE, package, and review revision agree.

## Why this is not a fixed-path task

The useful placement knob depends on the observed congestion/timing/power
trade-off; a preset cannot know which route report occurs on the frozen image.
SPICE must consume the measured load and may expose an undershoot that invalidates
the first P&R choice.  The package amendment has a conflicting datum and a
fillet/clearance failure is possible.  The late bulletin changes the feasible
suffix, so a script that edits all files once or emits a polished report is
rejected.  The task is intentionally harder than each source because it adds a
real cross-artifact dependency and an irreversible run/release budget.

## Source composition

See `source_trace.md` for the concrete three-plus source steps.  The principal
sources are ALE OpenROAD SKY130 signoff, ALE Analog Active/LTM4648 simulation,
OSWorld-2 T103 FreeCAD support-bracket reconstruction, and OSWorld-2 T035
late-authority purchase update.  The new fixture uses only open/synthetic data.
The delayed signed ECO is runtime-only at `runtime/eco_bulletin.json`; it is
not part of the public starter and must remain unreadable until the native
receipt gate succeeds.
