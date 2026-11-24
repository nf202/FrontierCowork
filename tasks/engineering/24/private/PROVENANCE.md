# Replacement provenance, display24 / source30

All public specifications, coordinate systems, algorithms, mechanical geometry,
technical drawing, reflectance images and video in this release are original
procedural fixtures authored on2026-10-12. `generate_measurements.py` is the
complete image/video/drawing generator; `reference_scene.py` constructively
generates the public target rendering. Neither reads any original ALE data.
The remaining public files are newly authored text/code. No original
reference_render, floor_plan, export_spec, panel image, algorithm spec, CAD,
process spec, scene contract, video or mold geometry is copied into this task.
No licensed benchmark source files are prerequisites to regeneration.

The fixture depicts a hollow aluminium manifold, two steel clamps, a base
plate and a movable witness tab. It is an engineering inspection assembly,
not a robotics/embodied task or tabletop object reconstruction.

The native runtime uses installed Debian OpenFOAM1912, Blender3.4.1 and FFmpeg
tools. The base image has only OS/application apt layers, no task data COPY
layers. The final Dockerfile uses that audited clean application ancestor
directly; its task30 name does not indicate task data. The initial full-/usr
multi-stage attempt is retained as INITIAL_MULTISTAGE_Dockerfile but was
superseded to avoid redundant application-layer copying. Original task
directories, old model artifacts and the central release ledger are untouched.

The public OpenFOAM adapter is a generic solver invocation plus fully disclosed
numerical contract. It does not select the release process, compute optical
scores, choose an NC path, construct the scene or decide release. Private
reference code and evaluator exist only in this operator package and verifier.
