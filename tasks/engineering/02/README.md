# 02 — authorized native EV-depot grading reconstruction

Original synthetic starter bytes and actual SUMO/EnergyPlus utilities are
preserved. The old package did not recover a version-bound correctness scorer;
this is a new authorized grading revision and does not inherit historical PASS.
Luna/Astra remain pending. The reference uses editable historical evidence as
seed inputs, not copied old outputs or scores; every native phase reruns fresh.

The revised image bundles the original EnergyPlus22.1 x86-64 distribution and
loader/libs alongside native ARM64 SUMO1.15. An explicitly documented narrow
compatibility bridge accepts only original T02 legacy launch command forms and
translates them to real local binaries. It exposes no daemon/socket, performs
no image pull and fabricates no Docker success/version response. Old receipt
image strings are binary provenance, not the actual new container digest.

The verifier independently replays traffic/thermal and both policy programs.
Candidate Python is dropped to UID/GID65534, with read-only observed input
copies, empty environment, no network, CPU/address-space/file/process limits,
captured output and process-group timeout. It cannot read/write the trusted
private replay directory or verifier log/reward. Native failure and model
failure are distinguished; no fixed rewards or operation-count criteria exist.

R3 also corrects a causal defect: the old suffix replay recomputed historical
thermal feedback under a different native auxiliary load and then demanded
unchanged old actions. Historical evidence compensated using fractional bus
counts; those are not inherited. A public r3 adapter carries immutable observed
baseline feedback forward and derives only the affected suffix from the new
native run. Source demand/arrivals/tariff/constraints/reservations stay pinned.
The true scope is a native hybrid diagnostic replay, not EnergyPlus memory-state
restart. Both policies must produce distinct feasible actions.

Authored data are synthetic CC0/open; EnergyPlus is BSD-3-Clause, SUMO EPL-2.0,
Python PSF; original native image distribution notices remain in image layers.
Source/binary/revision hashes are in SOURCE_PROVENANCE.json.

R4 (2026-10-30) is a scientific acceptance/grader correction, not merely a
transport change: controller and capacity data must be finite physical numbers.
NaN/Infinity, empty or wrong-type/unit values cannot bypass numerical bounds.
Original solver/source inputs and finite equivalent solutions are preserved.
See GRADER_REVISION_R4.json; prior control results are historical, not inherited.
