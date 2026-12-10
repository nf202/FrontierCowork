# Task24 build and evaluation

Run from this task directory. No benchmark download is used. The native-tools
donor is audited app-only image
`sha256:59328d3e2d71c87e2966d75402193fa2e8d9b6a7263c59e5f49ce513eb0380c9`;
it contains only Debian/Blender/apt application layers, no benchmark material,
seeded solution or private task data. The final Dockerfile uses it directly.
An earlier clean-Debian multi-stage copy attempt is archived in
environment/INITIAL_MULTISTAGE_Dockerfile; it was superseded because copying
and recompressing identical installed applications caused redundant I/O.
Runtime images are frozen in runtime/images.json after qualification.

Build main using `docker build --pull=false --network none -f environment/Dockerfile -t replacement24-main:20261012-final .`.
Build verifier using `docker build --pull=false --network none --build-arg MAIN_IMAGE=replacement24-main:20261012-final -f environment/Verifier.Dockerfile -t replacement24-verifier:20261012-final .`.

The standard Harbor0.24 task has schema1.4, instruction.md, task.toml,
environment/Dockerfile, solution/solve.sh and tests/test.sh. The main image
uses an empty entrypoint and an unprivileged default user. This local Harbor
Docker provider does not implement its abstract no-network policy, so schema
network_mode is public while both native Compose overlays explicitly enforce
network_mode:none; the blind-session launcher also uses Docker --network none.
The main image
contains only public assets and generic native adapters. The reference is
uploaded only by Harbor's oracle protocol; it is never seeded into an agent
image. Artifacts are transferred from /workspace/submission into a fresh
separate verifier with the private evaluator. The evaluator writes
/logs/verifier/result.json and reward.txt. No exit125 or no-op test is used.

For independent artifact grading, run the frozen verifier image with exactly
one read-only bind of a sealed candidate to /workspace/submission and a fresh
writable evidence directory to /logs/verifier; invoke `sh /tests/test.sh`.
The report's evaluation_status must be `scored` before strict_pass is a
scientific result. Infrastructure failures have a null scientific outcome.
The operator primitives in runtime/session_ops.py bind session, owner and full
container ID; the shared dispatcher owns model exposure, solve clock and
terminal transition. No alternate timer is created by this task.

All original benchmark materials and prior model runs remain at their original
locations, outside this package. Public targets were newly authored; provenance
and exact raw-asset exclusion are recorded in private/PROVENANCE.md and the
independent review directory. Historical model scores are not inherited.
