# SF6-31 runtime plan

Current original-runtime revision replaces the legacy helpers below. Native
development now uses the explicit Python/FreeCAD-module entry documented in
starter/README.md, not the FreeCADCmd legacy CLI. Both actual FCStd opening and
real Part STEP export/reimport remain mandatory. No host-only mock proves them.
The original private native evaluator/worker remains unchanged and new role image
identities/ABI/source readback require separate approval before any real attempt.

Pinned runtime: `sf5-native-arm64-plus:20261007@sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088`.

The visible stage is a relocatable starter root. The operations bulletin is
mounted only after the baseline under `input/event_drop/`; it is not a visible
answer or evaluator fixture. The runner accepts an explicit output root,
refuses overwrite, records relative input hashes, and requires a previous
baseline receipt for the suffix. It also requires an agent-authored candidate
directory (`control.csv`, `control_r01.csv`, `strategy.md`, and
`docking_fixture.FCStd`); the visible `control_seed.csv` is never executed as
the submission. FreeCAD native read-back is a hard HOLD gate, not replaced by
a text parser or arbitrary-solid check.

**Preferred image:** Debian bookworm amd64 with Python 3.11, NumPy 1.26,
SciPy 1.11 and FreeCAD 0.20.x.  Pin the image digest before any blind run.

**Native smoke:** run `python -m compileall`, integrate an authored candidate
trajectory from a temporary output root, then invoke
`runtime/native_freecad_runner.py` (which selects `FreeCADCmd`) to open and
read back the authored FCStd with `fixture_spec.yaml` and
`docking_fixture_geometry.yaml`; for the post-bulletin suffix pass the sealed
`input/event_drop/ops_bulletin_02.json` so the native keep-out property is bound
to the late radius.  The helper exports STEP and re-imports it in the native
process, then records executable version, receipt, FCStd/event/STEP hashes.
The event is mounted read-only only after r00; the baseline starter has no
event payload.

**Clean rerun:** run r00 twice in distinct temporary roots, mount the exact
event bytes at the sealed path, then run r01 twice from the corresponding
baseline roots.  Reconcile input, candidate, event, trajectory, receipt and
STEP hashes against the frozen export manifest.  The r00 prefix and checkpoint
must remain byte-identical across both suffix runs.

**HOLD conditions:** no FreeCAD executable, failed STEP read-back, missing
SciPy, or an integration that cannot reproduce from a fresh output root.  A
HOLD is infrastructure evidence and is never converted into a model failure.

**Forbidden shortcuts:** shipping only JSON, replacing the FCStd with a mesh,
using a precomputed trajectory, or treating the bulletin as a prompt string.
