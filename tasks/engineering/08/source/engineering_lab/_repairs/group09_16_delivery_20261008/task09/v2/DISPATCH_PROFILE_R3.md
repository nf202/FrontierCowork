# Task09 r3 direct participant dispatch profile

Operator handoff only. This file is not a public engineering input or a launch
authorization. The final independent engineering review and delivery admission
must pass before use. Root owns the fresh, history-free explicit Astra launch.

## Fixed identity and session

Use canonical SF5-09, delivery `delivery-20261008-r2`, runtime task key `09R2`.
The exact current broker is:

`/Users/mac/Documents/ChatGPT/COWORK/engineering_lab/_repairs/group09_16_delivery_20261008/task09/v2/runtime_r3/broker.py`

Broker SHA256:
`2443dd07979eef35007e6edf34f6b2c296115925c0feb8c8509fb933492fe805`.

The exact freeze is:

`/Users/mac/Documents/ChatGPT/COWORK/engineering_lab/_repairs/group09_16_delivery_20261008/task09/v2/runtime_r3/freezes/09R2-798c29157749f85e2d2c2b7e284e5e7d55eecc76f8d377b3ef39cc8de54ebb14-runtime-68fa7dd193f823b7`

Its `freeze.json` SHA256 is
`6f233ebcd7910d03766be7b69525941bc345cb1cacd57966d91f0771493c3085`.
All dependencies listed in that file must still match before creation. Do not
substitute the preserved predecessor or either old feasibility session.

The dispatcher creates one fresh session through the operator-only `create`
command, verifies the pristine public-only boundary, then fixes that returned
session ID outside solver-controlled arguments. The solver receives the public
`task.md` and only the scoped operation instructions. No private evidence,
witness, prior attempt, evaluator source, signed authority or manager history
belongs in its initial context.

## Participant operations

The adapter binds `--session` to the dispatcher-created ID. The only permitted
operations are:

| Logical operation | Broker CLI command and participant arguments |
| --- | --- |
| Execute | `exec --session FIXED_ID`, JSON stdin with `script` and optional finite `timeout` from 1 to 180 seconds |
| Allocate blank | `allocate_blank --session FIXED_ID --stage r0` or `r1` |
| Accepted path attempt | `run_path --session FIXED_ID --stage r0/r1 --blank-id ISSUED_ID` |
| Accepted export attempt | `export_revision --session FIXED_ID --stage r0/r1 --blank-id ISSUED_ID` |
| Checkpoint | `checkpoint_r0 --session FIXED_ID` |

The solver operates on `/public` (read-only), `/submission` (persistent writable
workspace), and `/event` (read-only, populated only after accepted checkpoint).
Submission revisions belong in `/submission/output/r0` and `r1`. Read the public
task for the exact required files and charged-action semantics. Free drafting,
analysis and computation are not command-count quotas. The trusted append-only
action ledger, not candidate integer claims, enforces two blanks, three path runs
and two export attempts.

Do not expose `freeze`, `create`, `probe`, `stop`, `grade_final`, Docker, arbitrary
host commands or host-path reads as participant operations. If the selected tool
transport returns a running process handle, continuation is allowed only for that
same authorized invocation; it is not permission for another host command.

This is protocol-scoped confinement, not a claim that the model's complete host
tool surface is technically disabled. The independent trace auditor must check
all calls for exact permitted entrypoint, operation, fixed session, argument
shape and process-handle lineage. Any private/out-of-scope access invalidates the
trial rather than being silently ignored.

## External completion and proof lineage

After the solver finishes, the independent grader/operator snapshots and grades
the same fresh session using the frozen external evaluator and isolated native
worker. The private signer and authority never enter an untrusted CAD container.
Keep the participant stopped or paused as required during grading, preserve its
actual tool trace and artifacts, then remove only its exact owned container.
The independent evaluator result and separate access audit are different records.
Only root adopts a model score.

Author feasibility is intentionally composed of the preserved prior-version
charged full flow, byte-identical engineering dependency closure, and fresh r3
runtime lifecycle plus independent engineering review. This is not a fresh r3
author charged full flow. Prior-version authority and receipts must never be
copied or rebound into the new solver session.

`harbor_runtime_verified=false`, `hard_model_tool_confinement=false`, and no
publication is authorized by this profile. See `HARBOR_HANDOFF.md` for the formal
Harbor integration gap.
