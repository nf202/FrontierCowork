# Riverbend operator integration

Use the exact image IDs in `RUNTIME.json`; do not mount this task root or any `private`/`tests` directory into a solver. `private/session.py create --session ID --owner OWNER` makes a fresh owned session under `reviews/20/sessions/ID` and returns the full CID. The only host binds are `public` to `/public:ro` and the empty candidate workspace to `/workspace:rw`. The participant runs as 60020:60020 with one CPU, 1536 MiB memory and swap, PID cap128, network none, read-only root, no capabilities and no-new-privileges. `/tmp` is a 256 MiB scratch tmpfs; `/run/riverbend-authority` is a 1 MiB root-owned tmpfs for a released certificate.

The batch dispatcher's existing signed lifecycle owns the 3600-second active solve clock, 900-second dormant-ready cap, request serialization, resource grant, exact-container stop and terminal event. No clock is started by task preparation and no model is started by this task package. Bind the first actual task exposure and first token/tool separately. The task-specific callbacks do not reset clocks.

Public fixed callbacks (host-only argv, never disclosed as host filesystem access to the solver):

```
/usr/bin/python3 TASK/private/operator_hooks.py baseline --session SESSION/session.json
/usr/bin/python3 TASK/private/operator_hooks.py issue --session SESSION/session.json
```

`baseline` has a 660-second outer bound (native subprocess600) and exposes only JSON `completed`, `checkpoint`, `checkpoint_sha256`. `issue` has a60-second bound and exposes only `issued`, `path`, `checkpoint_sha256`. Callbacks validate full CID, exact configured immutable image, session/owner labels and exact allowed mounts before work. Issuance validates a host-owned native completion proof, every committed native artifact, source and design binding. It writes the already-public receipt into the protected container path `/run/riverbend-authority/authority.json`; no evaluator, answer or unreleased event is mounted. The dispatcher serializes callbacks with finalization and stops any in-flight callback before sealing.

After the dispatcher stops the exact CID, call:

```
/usr/bin/python3 TASK/private/session.py quiesce --session ID --owner OWNER
/usr/bin/python3 TASK/private/session.py seal --session ID --owner OWNER
```

Their outer bounds are30 and120seconds. `seal` requires the container stopped and the native state STOPPED, copies the same workspace submission and original host issuance authority to `SESSION/sealed`, rejects symlinks and records hashes in `SESSION/seal.json`. It never repairs a candidate. Use `private/session.py grade --session ID --owner OWNER` for a separate1800-second native verifier, or the equivalent Harbor artifact paths below. `cleanup` removes only the stopped exact owned CID after a valid seal and has a30-second bound. Grading works after cleanup: it consumes the hash-verified seal bound to the original CID/session/owner and never requires a live participant. No shared image or unrelated container is modified.

Harbor0.24/schema1.4 uses `environment/Dockerfile`, `tests/Dockerfile` and actual `tests/test.sh`. Both compose overrides enforce Docker `network_mode: none` and `linux/amd64`; Harbor's provider capability field is `public` because its Docker provider rejects `no-network` at capability validation. The compose override is the real enforcement. Artifact sources `/workspace/submission` and `/run/riverbend-authority` are restored at those same source paths in the separate verifier. `tests/test.sh` writes native `result.json`, `reward.txt` and `verification_receipt.json` to `/logs/verifier` and never exits125 as a placeholder.

The fixed checkpoint/issuance service is an explicit host adapter, not a service automatically invented by stock Harbor. Stock Harbor nop qualification tests its real startup, artifact collection, verifier startup and reward path. The positive seeded-transport probe imports `private/riverbend_harbor.py:SeededReference` only as an operator diagnostic: it uploads the already sealed native reference and protected issuance certificate, then Harbor collects them and the separate private verifier independently reruns all engines. It is not a model trial or a new authored reference and must be labelled that way. Use absolute `--jobs-dir` paths to avoid Docker Compose relative-copy ambiguity.

New data generation is independent of the old benchmark folder: `python3 build.py` regenerates the new input data, preserving packaged implementation scripts. Compile the original node/edge XML with the exact `netconvert` argv in `ORIGINAL_ASSETS.json`. `CODE_REUSE.json` documents implementation-only reuse. The candidate never receives builder scripts, reference probes, private fixtures, qualification scores or historical outcomes.
