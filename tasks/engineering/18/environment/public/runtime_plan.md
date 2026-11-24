# Native runtime and replay

Use the fixed broker baseline operation, followed by operator event issuance and
the replay command in task.md. The public runtime does engineering execution;
operator acceptance is outside this public export. Python, native FreeCAD,
netconvert/SUMO/TraCI and FFmpeg/ffprobe are required. The pinned image/version
receipt supplied by the operator is authoritative for this delivery.

The baseline compiles all 70 edges, executes all 1,540 trips across 24 hours,
saves SUMO state at second 19,800, constructs and reopens forty parametric
FreeCAD boxes in the surveyed datum, exports STEP/OBJ and the exact source
survey, and streams 1,800 frames into a lossless FFV1 video. No raw video-frame
directory is created. Native command failure stops execution.

The baseline operation records completion outside the writable participant
workspace. `issue_event` validates that completion and publishes a receipt bound
to the checkpoint and baseline artifact inventory. The event template is public
because the engineering restriction is not secret; its application order is
enforced by the operator receipt. Replay checks the unchanged prefix and loads
the actual SUMO state, applies train022's submitted speed cap and writes only the
late traffic/mask suffix. The 40-feature geometry is rebuilt without datum change
to demonstrate revision consistency. The r0 files are never rewritten.

The evaluator reopens native files and regenerates the two revisions with the
submitted design in a separate operator directory. Native metrics, per-feature
geometry, all frame pixels/timestamps, source hashes and prefix invariance are
recomputed. Reported status strings do not establish acceptance.
