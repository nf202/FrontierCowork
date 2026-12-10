# Cooling-manifold coating rework release

You are releasing a coated aluminium cooling-manifold fixture after surface rework.
Build a reproducible engineering package in `/workspace/submission`. The task
uses authored synthetic measurements and an explicitly simplified open thermal
transport model. It is not a safety certification or a calibrated CFD prediction.

Read `/task/spec.json`, `/task/finish/algorithm_spec.md`, and
`/task/vision/export_spec.json`. All coordinates in the scene use metres; NC
coordinates use millimetres. Inputs are read-only. Native OpenFOAM 1912,
Blender 3.4.1, FFmpeg, NumPy and Pillow are installed. Scripts in `/task/tools`
are public tool adapters and can be used or independently reimplemented.
No submitted files exist initially. Deliver both revisions; do not overwrite r0.

1. Choose a valid initial process within the r0 window in spec.json. Save it as
   `r0/process.json`. It has exactly `revision`, `velocity_m_s`, `cooling_s`,
   `coolant_K`, and `initial_K`. Run a real native case and retain the complete
   mesh, dictionaries, initial fields, all written solution fields and log in
   `r0/thermal`. `python3 /task/tools/run_thermal.py PROCESS CASE` is available.
   The case is a 120×60×20 mm coolant surrogate, 12×6×2 cells; initial T=353K,
   DT=0.000012m²/s, coolant=293K, constant +X velocity. It has an inlet,
   zeroGradient outlet, and zeroGradient remaining boundaries. The finite
   volume temperature is a conservative scalar, not a fluid momentum solution.
   The adapter is also the normative numerical contract: deltaT=0.1s,
   first-order Euler time, Gauss upwind advection, linear corrected diffusion,
   PBiCGStab/DILU tolerance1e-11 and relTol0, ASCII output every step at precision16.
   An independent implementation must reproduce these settings and all fields.
2. Compute exact binary coating-removal masks and scores for all three coupons
   from the calibrated source images and current inspection frame. Deliver
   `r0/finish/masks/coupon_01.png` through `coupon_03.png` (256×192 grayscale
   0/255), `scores.csv` and `inspection_frame.png`. scores.csv header is
   `coupon,removal,uniformity,pass`, pass is 0 or1. The frame is decoded from
   the supplied lossless inspection stream at frame0. Retain the full stream
   as `r0/finish/inspection_clip.mp4` (48 frames, dimensions768×192).
3. Author an absolute millimetre G21/G90 G0/G1 NC clearance path from
   (-110,-65,45) to (110,-65,45), visiting the two inspection approaches
   (-80,45,35) and (80,45,35) in that order. Include tool radius3mm and
   clearance2mm when checking the continuous path against spec.json keep-outs.
   Save `r0/path.nc`. Modal XYZ words, F/S/T, M3/M5/M30 are allowed. No arcs,
   incremental motion, subprograms or expressions.
4. Independently author the mechanical inspection scene described in
   vision/export_spec.json and the drawing/render. Save editable
   `r0/scene/fixture.blend`, `verification.png`, and `assembly.obj`. The scene
   must represent the mechanical features, not labels or flattened pictures.
   Use Cycles CPU with an orthographic camera, actual lights and opaque
   Principled materials. Disable Cycles denoising (not available in this build);
   the export adapter always disables it. The tooling adapter
   `blender -b --disable-autoexec --python /task/tools/export_scene.py -- BLEND OUTPUT_DIRECTORY FRAME`
   exports and renders the current scene. FRAME is 1 for r0. Export all meshes,
   keep lights/camera in .blend, and pack any image textures. Do not use linked
   libraries, compositor/sequencer render replacement, external caches, scripts
   or animation drivers. All required parts must be meshes with baked modifiers.
5. Apply the issued engineering change `/task/revision_event.json` to r1:
   increase the transport speed and cooling horizon to its new window, inspect
   frame32 (ROI begins at image row32), and move the animated witness tab at
   scene frame33. Recompute every dependent thermal field, mask, table and
   render/export. Keep the complete r0 branch and create the same layout in r1.
   NC and static geometry may remain identical. Document the update using
   `r1/lineage.json`: `previous_revision:"r0"`, `previous_tree_sha256` from
   `/task/tools/tree_digest.py /workspace/submission/r0`, and
   `event_sha256` of the issued event file. These hashes bind the complete
   retained prior engineering state and issued change.
6. Deliver `release.json` with revision r1; status READY or HOLD; `holds` sorted
   lexicographically; `thermal` containing r0/r1 `mean_K` and `max_K`; and
   `costs` exactly `{"native_runs":2,"rework_batches":1,"signoffs":0 or1}`.
   Cooling passes when mean_K≤338 and max_K≤353.001. Each coupon must have
   removal≥0.80 and uniformity≥0.85. Final holds are `thermal` if r1 cooling
   fails and `coupon_01`, `coupon_02`, `coupon_03` for failed r1 coupons.
   READY requires no holds and consumes one signoff; HOLD consumes none.
   Exploratory runs are unmetered; two native_runs means committed revisions.

Record the process and exact dependency order in `handoff.md`. The evaluator
re-runs native physics, independently computes masks, checks swept NC collision,
reopens the editable scene, validates bore/clamp geometry and camera visibility,
and freshly exports/renders it. A truthful HOLD can be a fully correct release.
Numbers in the score table and release thermal values use absolute tolerance
1e-6 and 1e-5 respectively. Scene material/component bounds tolerances are
specified in export_spec. File hashes are provenance, not engineering quality.

The public images, video, dimensions and specifications were procedurally
authored for this task; there are no imported benchmark assets or specifications.
