# Private media handoff v5 — prepared, not executed

No task16 native launch is authorized during the active task09 model/grade lane. Both commands below require the manager's explicit serial handoff and a fresh coordinator resource gate. Nothing here is an acceptance or full-workflow claim.

## 1. Remaining exact-array comparisons

Run from the workspace root:

```sh
python3 engineering_lab/_repairs/group09_16_delivery_20261008/task16/r2/operator/run_raster_probe.py --revision v9
```

Container: `task16r2-raster-benchmark-v9`.
Prepared argv: `evidence/raster_benchmark_v9/prepared.json`, SHA256 `f7a4079ca3cd2383aceb2f797e69501343c97e0585bf2958fb68a434b7280e8b`.
Controller SHA256 `8795515ee545845f0de2d3458bb7f7d12532530b8a2b2aaef7e36c3eb9f40efc`.
Benchmark SHA256 `a1f62b46332a785c0f537820a40a8604335d6497b987b348bfa80d23c49418fa`.

The independent optimizer ACK is `engineering_lab/_repairs/task21_render_schedule_optimizer_20261008/TASK16_REMAINING_PAIRS_V9_ACK.md`. This run completes the missing original-versus-C array pairs: elevation, axon, frames 0, 163, 359, 481 and 899. It compares RGB, exact float64 depth and object owners, plus bead RGB and both masks for the five moving frames. The prior v8 plan and frame360 comparisons remain preserved. The serialized OBJ is only a renderer-equivalence fixture; it is not the full-precision source for final media generation.

Bounds: 60 seconds inclusive, 48-second inner watchdog, one CPU, 1 GiB, less than 1 MiB retained output, at most 12 single-frame FFV1 samples. No CAD/CAM rebuild, no 900-frame run, no public mutation. Timeout or any false comparison remains a failure/partial result.

## 2. Full private generation, only after step 1 passes

```sh
python3 engineering_lab/_repairs/group09_16_delivery_20261008/task16/r2/operator/run_author_stage.py --stage media_c --revision v5 --cam-evidence-dir engineering_lab/_repairs/group09_16_delivery_20261008/task16/r2/evidence/author_v4
```

Container: `task16r2-author-media_c-v5`.
Prepared argv: `evidence/author_v5/prepared_media_c.json`, SHA256 `0a67e46066ccc8ffffd6add79a33e115e33dee4cab83d878f4e441f6611346eb`.
Controller SHA256 `49bfd39f9b1970b8c302987f3242ec2a2c0cc009e9703ca9548a28803830923e`.
The 20-file read-only snapshot is `evidence/author_v5_media_c_inputs` (2,462,219 bytes). Previous v4 proposals and snapshots are preserved.

The prior six-stock CAM report is hashed as `a5906ce07beb72999597127ab9ae9e7ca5e16a08e7da8fce7758104f13b2325e`; its directory is neither mounted nor modified. This media output is separate from the CAM products. Later candidate size must count their union, not just media output.

Bounds: 600 seconds inclusive with 580-second inner watchdog, one CPU, 1 GiB, 128 MiB output-tree monitor, 2 MiB combined logs. Monitoring is a bounded trusted author harness, not a hostile filesystem quota. Sampled Docker memory statistics are not an exact peak or proof of no swap.

The private entry constructs all six meshes directly with native `expected_shape(...).tessellate(1.2)`; no OBJ coordinate rounding enters the source clip. It streams 900 source frames, 900 final masked frames and 360 prefix frames through three single-threaded FFV1 encoders. Packed truth and final-mask compression stay bounded; no full RGB clip is accumulated. All original camera, scene, target, occlusion and quality predicates are unchanged. Actual full-900 visibility/active-interval occlusion, encoder completion, memory, duration and output size remain unproven until this run.

Both containers use pinned image `sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8`, nobody65534, network none, read-only root, no capabilities, no new privileges, pids256. `/tmp` is explicitly noexec and 256 MiB. Only trusted author `/compile` is exec, 16 MiB, nosuid/nodev, private mode0700. No install, pull, external key or participant-controlled source is present. This exception is not added to participant or grading workers.

## Frozen private provenance and unchanged grading surface

Private generator SHA256 `12fd7a7f3e499f58e83e83fa621e9e095ebf6cc587d3d02a0531601c499ce03b`.
Private C SHA256 `5f1944014ceacbfe456fb63f6538b5d40bb54c9dc05a9109064d3ddf680e23da`.
Private wrapper SHA256 `b6bbd1d916d077036933678d3941a683dfeabfc57386f6f6a5c4346616739106`.
Original generator SHA256 `3181acbb25906c784d64491af5d71cda9a44b3579eac4ab1b74fb07a36cee860` remains unchanged.

The compiler binary path/hash/version/flags, ELF header/machine/hash/size and full-precision mesh provenance are recorded in the reference metadata. The actual generated ELF is retained privately. Neither solver nor grader imports it, compiles it, or receives it in the native mount contract.

Public raster SHA256 remains `30ffd4b49daee2c38600379ec0f20da82ddf30b0a7dfe7394158a21d422de1a4`. All four native checker hashes remain unchanged:

| File | SHA256 |
| --- | --- |
| geometry_check.py | 5d558d21cc484911b4e7ba9ed745c6c003693b8d524940f31fece3ecefe56fec |
| inspection_check.py | 34c135342229e4fed5009636be766c187615ef5b4529aa8c3b8d1319389b7109 |
| machining.py | e005f0bda99ee8e75c3ce4df2b7a156fb7932dc913fbab0bfd0ed4ce5fb89ecc |
| target_geometry.py | 59fe5df24f3fa19089163edc9295166d782b59a0041995be137561b1c958492a |

Host evaluator SHA256 `00217d9dcbb2c7735d8ed953f64b28ddd1f32fb9ca440d6ec167755726476226`; parent-owned runtime broker SHA256 `9df60ff5760e88e4d9077409ccc8be3d61c77bbbc4bdd86a7cca86f87dfbfb5a`. Both bind the extra private provenance files, while the native worker contract still mounts only the four checker files and private NPZ.

## Publication boundary

Publisher SHA256 `dd2d0ee66771039ee642fd2c3cac04770bbb847dd83eefd5fcc650aec9f3375d` validates the complete staged reference against the proposed actual source hash and current frozen public hashes before creating any destination. It then preflights all four destinations for equality/no overwrite. Invalid metadata/ELF/provenance/NPZ or a destination conflict cannot trigger an earlier public copy. Publication is not reported complete if a subsequent copy fails.

Five host-only ordering regressions pass in `operator/test_publication_boundary.py` (SHA256 `c92345df4445722d2124439e882e9e42d909e4e86ccb0fa69c0cb0dabc664b5f`). These small synthetic tests do not prove actual 900-frame NPZ/media validity. Their first failure exposed Python3.9's missing `int.bit_count`; the exact 256-entry lookup now uses `bin(value).count('1')`. Initial evidence is retained in `evidence/publication_boundary_first_check.json`.

After media success and independent lineage ACK, publication adds only the source clip to public inputs; NPZ, metadata and ELF stay private. Authentic external checkpoint, issued-event P2 rerun, full native final grading, genuine independent negatives, runtime reset/confinement, separate R2 registration and root-only Astra admission all remain required.
