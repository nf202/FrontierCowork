# Pre-freeze checker serialization revision v2

Root authorized these narrow public-contract compatibility corrections before any16R2 admission/model run. No geometry, datum, machining, physical mask, frame, time or event threshold changes. No native execution or publication is claimed here.

Exact previous versions are retained under `evidence/checker_serialization_v1_preserved/`:

- geometry_check.py: `5d558d21cc484911b4e7ba9ed745c6c003693b8d524940f31fece3ecefe56fec`
- inspection_check.py: `34c135342229e4fed5009636be766c187615ef5b4529aa8c3b8d1319389b7109`
- evaluate.py: `00217d9dcbb2c7735d8ed953f64b28ddd1f32fb9ca440d6ec167755726476226`

## Changed checker semantics

`geometry_check.py` now accepts either public boolean final form, Cut or MultiFuse. It explicitly counts unique reachable Box/Cylinder primitives against the public minimum10; boolean padding and duplicate references cannot satisfy that obligation. Valid single solid, CAD/nominal symmetric difference, source placement, independent STEP, stock replay, contact interfaces and canonical exports are unchanged.

`inspection_check.py` accepts equivalent C/F layouts and stored/DEFLATE NPZ. Exactly one masks.npy member, one-byte uint8/bool type, correct fixed shape, binary values and exact header-plus-array payload remain required. Encryption, special members, extra arrays and excess decoded data are rejected. The encoded bound derives from declared array bytes, bounded NPY/ZIP overhead, and the conservative [zlib1.2.13 compressBound formula](https://raw.githubusercontent.com/madler/zlib/v1.2.13/compress.c). Actual frame/mask/pixel/PTS predicates are unchanged.

The NumPy-free host `artifact_bounds.py` applies the same bounds and streams all binary payload bytes. `evaluate.inventory(..., candidate=True)` uses this candidate policy; default/public inventories retain the previous96MiB bound. The manager's separate broker uses the same helper before snapshot/hash operations and binds its hash; no helper is mounted in the native worker.

Budget applies only to the two exact mask paths:

| Scope | Encoded bound, bytes |
| --- | ---: |
| All non-mask files together | 100,663,296 |
| r0/masks.npz,360frames | 83,233,003 |
| masks.npz,900frames | 207,686,976 |

The sum391,583,275 is not a blanket allowance for arbitrary files. Each mask exception requires its own full structural/binary validation; otherwise the candidate fails. The public resource paragraph declares these serialization and resource limits prospectively.

## Exact revised closure

- geometry_check.py: `813e2f99dd76fc74058aa8e24a7d066172091ea4d6f6258fc04ad4f931e44996`
- inspection_check.py: `120f6fe85d66a14605ef3355b07844d277c3183b4e5288223ce0beebeb90aba7`
- artifact_bounds.py: `45b76912c27c8ebfa4b37a9c67f291b36f0b49dd2bb22e2ceb9f06b1a3c9e88b`
- evaluate.py: `e6aca0d747285754b70ee56bb3ef0ce3b3c68cae91006073ac714b8cf5823124`
- public/task.md: `6291597b7a3bccf22096cd21be09580599387211cf5ae27bfead01c24a20f3cf`

The four-file native worker contract is unchanged: two checker implementations changed, while native target_geometry.py and machining.py are byte-identical. No author generator enters that contract.

## New media preparation, no duplicated generation

The old unexecuted media_v5 preparation is retained but stale because its public/task.md differs. The new `evidence/author_v6/prepared_media_c.json` is SHA256 `61d733f7161ad5da5c11d4105e712f5382b84595f6356503e3a0809bd2b3b221`; controller `run_author_stage.py` is `1be1c30c9c4566c3103e882fbc64844fb8bd7febe3fba427e4d583b6a6354db4` (only v6 CLI version added).

The20-file v6 snapshot has2,463,203bytes. Its only content difference from v5 is the public resource paragraph. Private generator/C/wrapper, full-precision native target constructor, drawing, camera, raster, welds,900frames, FFV1 flags and all source-quality thresholds are unchanged. Neither changed checker is mounted by media generation. No900media run has occurred yet; there is nothing to repeat.

Proposed command, requiring explicit coordinator START:

```sh
python3 engineering_lab/_repairs/group09_16_delivery_20261008/task16/r2/operator/run_author_stage.py --stage media_c --revision v6 --cam-evidence-dir engineering_lab/_repairs/group09_16_delivery_20261008/task16/r2/evidence/author_v4
```

Container `task16r2-author-media_c-v6`; same pinned b755 image, nobody, one CPU,1GiB,580s inner/600s inclusive,128MiB monitored output and2MiB logs. Only trusted author /compile16MiB is exec; /tmp256MiB is noexec. No participant/grader compile mount is added.

Independent contract reviewer has reported19/19 actual host mask cases and10/10 AST/mock graph cases on these two native source hashes. Native solid equivalence remains a separate minimal leased probe, not established by mocks. Aggregate host/broker tests and the narrow v6 input delta review are pending. Optional private_author_flow.py remains an unfinished, unreviewed draft and is not an executable handoff.
