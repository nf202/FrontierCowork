# Private authenticated witness flow — source prepared, independent review required

Harness: `operator/private_author_flow.py`, SHA256 `bf4dd40a4581b3e5636e0bbf3056962723da05a93ed46c1faa4f9dc55125b0e9`.
Host gate tests: `operator/test_private_author_flow.py`, SHA256 `48605d1955172858711eceeff7a73396d36f9aefafb8ab6eccf182e28f4087aa`.
Eleven host-only unit cases passed in0.124s. They exercise synthetic authority/baseline/event/runtime bindings and pause-client/restoration failures, not live signing authority, real media/CAD or Docker.

No live flow is prepared or executed yet. Do not run until independent review, actual media publication, frozen public/evaluator/runtime, manager-created private-purpose session and explicit phase leases exist. This harness must never touch a model candidate.

## Manager-owned prerequisites

1. Receive independent retained900media lineage ACK; publish media_v8 through the reviewed prevalidation publisher. Complete the native editable-graph equivalence probe under its separate lease.
2. Freeze the actual public/reference/checker/runtime identities with the separate task16 broker. Retain pristine goal=false evidence on a separate empty test session/output, then create a new persistent **private feasibility** session. Do not checkpoint the author session while empty: even a failed prior checkpoint attempt intentionally prevents `prepare` from reusing that session. Do not dispatch a model into it.
3. Create `runtime/sessions/SESSION/operator/private_author_authorization.json` with exactly `{"session":"SESSION","role":"private_feasibility","no_model_dispatch":true}`. This purpose marker is hashed by the author harness. It is not an event, receipt or signing key.

## Source-only baseline assembly

```sh
python3 operator/private_author_flow.py prepare --session SESSION --revision v1
```

Run with the full path from any directory. The harness takes the existing operator broker lock nonblocking, requires a manager purpose marker, no model-scored flag, no participant exec history, no checkpoint/final attempt, empty event and missing/empty output. It verifies the actual runtime/evaluator/public freeze.

It copies exactly17required baseline files:15CAD/STEP/NC/stock products from CAMv4 r0stocks0–2 plus media_v8 r0inspection.mkv/masks.npz. It never copies prospective P2 or final900candidate products. Actual completed CAM/media/publication reports and all source bytes are bound. Any preparation failure is preserved; use a fresh purpose/session/version rather than resume a partially assembled output.

The prepared private flow retains a separate immutable six-file author snapshot: author_finish.py, make_witness.py, make_inspection.py, author_construction.py, native/target_geometry.py and native/machining.py. These are not added to the four-file external grading worker. It hashes only the six P2priorCAD/STEP files needed from flat `evidence/native_author_probe_v1/stock_3..5`.

## Genuine external checkpoint

The harness emits but does not execute the existing broker command:

```sh
python3 runtime/broker.py checkpoint --session SESSION
```

The manager runs this under a native lease. Require actual external checkpoint_accepted=true, goal=false and no issues after all three CAD/STEP/CAM/stock plus360decodedframes pass. Native workers receive no authority key. The broker alone issues the signed receipt/event and records the accepted grading result.

## Bounded issued-event suffix

```sh
python3 operator/private_author_flow.py suffix --session SESSION --revision v1 --lease ACTUAL_COORDINATOR_LEASE
```

The harness verifies unchanged public/freeze/runtime/evaluator/sixauthor sources and priorCAD. On the host it verifies the actual authority HMAC, exact released receipt bytes, matching session/image/source/runtime/code binding, exact protected baseline, canonical issued event and the actual accepted external result. It does not fabricate or re-sign anything.

While holding the same broker lock it clears prior participant descendants, pauses the private participant and launches one exact labelled sidecar. The sidecar receives only the six author files, public inputs, private packed pixel reference, six P2priorCAD files, genuinely issued event/receipt and output mounts. No signing key/authority or whole witness tree is mounted. The persistent r0 subdirectory is additionally mounted read-only. Native mounted bytes are checked before execution.

`author_finish.py` consumes the actual issued event, reruns P2 NC and stock, regenerates all900maskedframes from source/reference, and renders actual combined outputs. Its private reports are separate from candidate files. All r0bytes must remain identical; required artifacts and release manifest are checked host-side afterward. This does not declare a goal result.

Sidecar: pinned b755 image, nobody65534,1CPU1GiB, networknone, read-only root, no caps/new privileges,256pids, noexec/tmp256MiB. No compiler/executable tmpfs.520-second inner deadline, <=540-second sidecar+owned-cleanup envelope; allow600seconds for the full suffix orchestration including fixed participant cleanup/pause/unpause and host postchecks.2MiB logs. Candidate ceiling is the derived sum391,583,275bytes, not a generic acceptance allowance; the final host named-mask validator enforces96MiBnonmask plus exact validated mask budgets. Private reports get at most32MiB extra by sampled trusted-output monitoring. This is a controlled author harness, not a hostile disk quota.

Exact container label/name is checked before removal; no broad Docker cleanup. Existing same-name containers prohibit launch. The pause attempt itself is inside the restoration guard: even an applied pause whose client times out triggers an unpause attempt. Pause/unpause outcomes and errors are retained separately; unproven restoration blocks. Failures and partial outputs are preserved, and a suffix directory cannot be reused. Manager must close the purpose session on terminal failure. A failed exact-container absence check blocks continuation.

## Full external final

The manager runs the emitted existing broker command under its own lease:

```sh
python3 runtime/broker.py grade_final --session SESSION
```

Only this independent external native result may establish full feasible goal=true. Any final attempt permanently closes author mutation permission. Independent semantic negatives and runtime reset/confinement remain separate gates. No model is dispatched by this flow; root-only Astra remains after registration/admission requirements.
