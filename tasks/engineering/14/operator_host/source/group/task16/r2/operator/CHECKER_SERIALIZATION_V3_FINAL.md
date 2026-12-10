# Final serialization scope — supersedes v2's ZIP-layout restriction

Root clarified that bounded harmless ZIP prefix/suffix bytes are not a scientific or resource-integrity defect. The exploratory strict ZIP envelope function/calls and public no-outside-bytes sentence are removed. Exact experiment sources are retained in `evidence/zip_extent_experiment_preserved/`; their tests remain historical, not the final accepted-format contract.

The final loader accepts equivalent C/F arrays, stored or DEFLATE NPZ, and harmless wrapper bytes within the whole encoded-file bound. It still requires exactly one masks.npy member, correct fixed shape, uint8/bool type, binary payload, exact NPY header/data length and bounded decoding. Prefix/suffix bytes consume the same finite encoded allowance. No arbitrary extra members or decompressed payload receive an exemption.

Final helper `artifact_bounds.py`: `8715dd1c7238a36d7859be2a5d9c17ad1cbc0ef68dd29fcb7f552186e258224a`.
Final native inspection: `77f99b93d1c61649db43b895e22e5be2c52b96b276cb5da695cf1aa062e4a987`.
Both are AST-equivalent to the initially reviewed pre-envelope45b769/120f6fe versions, with extra blank lines from removal only. Geometry compatibility SHA813e2f99, hostevaluate e6aca0d7 and physical target/machining code remain unchanged.

Public task returns exactly `6291597b7a3bccf22096cd21be09580599387211cf5ae27bfead01c24a20f3cf`, declaring resource budgets and C/F/stored/compressed semantics without arbitrary ZIP-envelope restrictions. The 96MiB non-mask allowance and exact separate validated-mask limits83,233,003/207,686,976bytes are unchanged.

Unexecuted media preparations v5,v6,v7 are retained. Final media v8 prepared identity is `e061cf0beddc72be1b6cfe4908da2d9347e57c76b01f43cfc1ecf578acb70187`; controller `7f0e0ecedc423fdf97d3d8ca25c5a9b058dc38db61e29bd1f0b86f42b3f397d5`. Its20snapshotfiles are identical to v6 (2,463,203bytes) and differ from independently ACKedv5 only in public resource prose. No physical generator/renderer/C/target/camera/900-frame predicate changes. No900media has yet been generated.

The native worker contract remains fourcheckerfiles plus NPZ, no author scripts/ELF. Hosthelper is bound by evaluator/broker only. Optional private_author_flow.py remains unfinished/unreviewed and must not run.
