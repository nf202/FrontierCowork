# Task 09 delivery-20261008-r2 operator runtime

This is a separate, not-yet-admitted repair of the task's original two-blank,
three-path-run and two-export-attempt contract. The v1 public freeze, runtime,
evaluator and native witness remain unchanged. No model result is recorded here.

The operator fixes one session. Participant operations are `execute(script,
timeout)`, `allocate_blank(stage)`, `run_path(stage, blank_id)`,
`export_revision(stage, blank_id)`, and `checkpoint_r0()`. The session identifier
is not participant-selectable. Freeze/create/stop/final grading, host execution,
Docker access and authority files are operator-only protocol actions. This is
not a claim of hard model-tool confinement: a dispatch environment must enforce
or independently audit the available tool surface.

Ordinary participant computation is free of manufacturing quotas. Its outputs
are drafts; successful signed operator receipts are required for goal acceptance.
Accepted path and export invocations are charged append-only before any native
manufacturing or release verification starts. Schema/security preflight may
reject without charging. No-op work after commit is charged. Infrastructure
failure after commit is charged and leaves a hold; no automatic refund or replay
can turn the same receipt into a new action. The private ledger is authoritative,
not candidate integer counts. See the frozen public resource contract for the
complete retry, scrap, stage and export rules.

The participant container has only frozen public read-only, persistent submission
read/write and initially empty late-event read-only mounts. It uses the exact
local arm64 image, nobody65534, one CPU, one GiB, no network, read-only root,
no capabilities, no-new-privileges and bounded ephemeral mounts. The unmodified
v1 bounded executor is a hash-bound dependency. Participant files persist between
calls; processes cannot survive a call. A new session gets fresh files and ledger.

Charged actions pause the participant and snapshot a fixed stage. The host commits
the ledger charge, then launches a separate bounded native worker with only public,
the submitted revision, late event, private geometry checker and owned output.
Neither ledger keys nor author/witness constructors enter that worker. Only the
ledger-approved public artifact map is published after a successful path. Existing
native draft artifacts are preserved in that action's operator evidence directory.
Export verification is computational replay of the charged path, not a second
physical path run. The successful release binds the exact export inputs/evidence.

Checkpoint/final evaluation is host-controlled with isolated native readback. The
checkpoint binds the trusted ledger prefix and immutable r0 artifacts before
releasing the bulletin; final evaluation verifies receipts, resource totals,
immutable physical/release artifact bindings, the checkpoint and native predicates.
Authority and native runtime code hashes are part of session bindings.

Each native worker first hashes the actual mounted public/revision/checker/event
bytes and AST-checks trusted Python before native execution. The stdlib verifier
is passed inline, not loaded from the checked bind. This is a pre-native byte
snapshot check, not a claim that later native filesystem reads are cryptographically
intercepted. A mismatch fails closed as charged infrastructure HOLD. Transport logs
are kept outside public-native outputs so the published artifact graph stays closed.

Status: integration in progress. Native affected-flow, independent ledger/boundary
negatives, persistence/reset review, dependency-closure evidence and final admission
remain required. Creating a freeze or passing static tests is not task admission.
