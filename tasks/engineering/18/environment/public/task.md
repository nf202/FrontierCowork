# Rail-crossing retrofit — native delivery r1

You are the retrofit engineer for a surveyed rail-crossing site. Complete an
editable refuge model, road/rail safety-window plan and moving inspection masks;
then replay only the affected suffix after the timetable restriction is issued.
Read `inputs/contract.json`, the survey, 40 drawing dimensions, mixed traffic
network, timetable and complete 1,800-frame inspection timeline.

Copy `design.json` into your writable `output/` directory and repair it. The
starter design has unresolved engineering defects. You may write supporting
analysis and tools under `output/`, but the public inputs remain immutable.
The runtime consumes your design and performs native FreeCAD, SUMO and FFmpeg
work; it does not decide whether your engineering choices are acceptable.

Use the broker operations `{"op":"baseline"}` then `{"op":"issue_event"}`.
The baseline operation executes the read-only runtime at the fixed design/output
paths and records trusted completion outside the participant workspace. An
ordinary shell baseline cannot obtain an authorized event. After reviewing the
event, run `/usr/bin/python3 /public/tools/run.py replay --design
/workspace/output/design.json --out /workspace/output/run` through the broker's
execution operation.

Use the same output workspace for both commands. Baseline writes a full 24-hour
native run, an actual SUMO checkpoint at 19,800 seconds, CAD and mask artifacts,
and then waits for the broker's `issue_event` operation to release `event.json`.
The event receipt is bound to that baseline by the operator. Inspect the event, revise the late-event
fields of your design, and replay from that checkpoint. Keep every r0 file
unchanged. Baseline geometry and guard settings are committed at checkpoint;
only `late_train_max_speed_mps` and `late_mask_shift_gain` may change at replay.
No baseline artifact or checkpoint may be fabricated or imported from another
session. The operator independently reruns the submitted design and inspects
native artifacts; editing reported metrics cannot satisfy acceptance.

Geometry must match all drawing dimensions and datum placements within the
public tolerances. Native FCStd features must remain editable, with matching
STEP and OBJ exports. The surveyed mesh and non-target components retain their
coordinates. All 1,500 road and 40 train trips must complete, with no collisions
or teleportation. The conflict ledger derives from native FCD occupancy at all
eight crossings and provides the required lead/tail guard without excessive
closure. The late speed restriction must affect train022 in the actual native
suffix. The other corridor and protected road must preserve their trip times.
Guard settings also drive native crossing `time-gap` and `opening-delay`, each
with a two-second discretization allowance. Native TLS switching histories are
recorded and independently reproduced; road approaches must remain non-green
through the complete promised guard window, including the measured occupancy.

Masks must follow every source timeline row, preserve the non-target background,
and adjust only the train mask from frame 1350 using the native arrival-delay
rule in the contract. Produce the full baseline and suffix masks as lossless
60 fps videos. A static mask, still image, version-only probe or synthetic
traffic summary is insufficient. Include `DECISIONS.md` and `release.json`.
A truthful infrastructure hold is reportable but is not goal completion.

This is a synthetic engineering fixture, not a real crossing safety certificate.
The version, origin and repaired assumptions are in `PROVENANCE.md`.
