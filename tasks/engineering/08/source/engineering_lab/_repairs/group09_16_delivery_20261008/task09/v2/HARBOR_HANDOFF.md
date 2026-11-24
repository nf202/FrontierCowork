# Task 09 v2: direct runtime and Harbor integration boundary

The direct confined runtime is implemented. Its affected native flow passed with
trusted usage 2 blanks / 2 path runs / 2 export attempts, a false pristine goal,
accepted r0 checkpoint and true final engineering goal. This is author feasibility
evidence, not a model score. That engineering flow ran under the preserved
predecessor runtime. Independent review subsequently found a detached child that
survived its cleanup. The separate r3 runtime repairs that process-lifecycle defect
and passed actual two-session lifecycle review; independent engineering negatives
remain a separate gate. Exact unchanged public/evaluator/ledger/native-worker bytes
support root-authorized prior-version engineering proof reuse, not old receipt or
session rebinding.

`harbor_runtime_verified=false` and `publication_admitted=false`. No Harbor run or
publication is implied by the direct Docker execution evidence.

## Exact direct-runtime profile

- Task identity: SF5-09, original canonical prompt SHA
  `a9c7e5b9ca91c3139e55edca73e9bc4e15d750786d73ba76b5d139eb010b6fe1`.
- Delivery: `delivery-20261008-r2`; participant runtime task key `09R2` is a version,
  not an additional distinct canonical task.
- Public digest: `798c29157749f85e2d2c2b7e284e5e7d55eecc76f8d377b3ef39cc8de54ebb14`.
- Current participant broker: `runtime_r3/broker.py`.
- Current runtime-bound freeze: `runtime_r3/freezes/09R2-798c29157749f85e2d2c2b7e284e5e7d55eecc76f8d377b3ef39cc8de54ebb14-runtime-68fa7dd193f823b7`.
- Preserved engineering-proof freeze: `runtime/freezes/09R2-798c29157749f85e2d2c2b7e284e5e7d55eecc76f8d377b3ef39cc8de54ebb14-runtime-1fb670ba9bdfb54c` (not suitable for new participant dispatch after its cleanup failure).
- Image: `sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8`,
  Linux arm64, already local; no image pull/build is needed.
- Participant mounts: `/public` read-only, persistent `/submission` read/write,
  and late-event `/event` read-only. One CPU, one GiB, nobody65534, no network,
  read-only root, dropped capabilities, bounded tmpfs and private PID namespace.

The operator creates exactly one fresh session and fixes its ID outside participant
arguments. Expose only these session-bound operations:

| Participant operation | Arguments | Boundary |
| --- | --- | --- |
| `execute` | script, finite timeout 1–180 seconds | Free drafting/computation in persistent participant container |
| `allocate_blank` | stage r0 or r1 | Append-only physical blank charge |
| `run_path` | stage, issued blank ID | Charge path before isolated native execution |
| `export_revision` | stage, issued blank ID | Charge export attempt before native release verification |
| `checkpoint_r0` | none | Independent accepted r0 release required before event issuance |

Do not expose freeze/create/stop/grade-final, Docker, host paths, evaluator/witness
code, signing keys, or authority directories as participant tools. The dispatch
protocol must independently audit or constrain available tools; this package does
not claim hard confinement of the model's complete host tool surface.

The private final verifier uses the exact host evaluator and isolated worker,
checks signed resource/event/artifact bindings and emits `goal: true` only when
all native predicates pass. A reward adapter must fail closed for process failure,
missing/malformed output, non-boolean results, exceptions and infrastructure HOLD.
Every new solver session must use the current r3 freeze and fresh private authority;
the old feasibility session is evidence only and must never be delivered or reused.

## Harbor gap (not silently waived)

The installed local schema reference is Harbor0.24.0. The existing conservative
adapter at `harbor_adapter_delivery_20261008/harbor_delivery.py` explicitly rejects
multi-step tasks and MCP/host-env injection. Its source-package validation cannot
represent this private charged-action/checkpoint lifecycle. Its reference venv is
not a complete, runtime-tested Harbor CLI installation.

A formal Harbor profile must provide a separately reviewed operator action bridge
to the fixed session, keep signer/evaluator execution outside the participant,
preserve the same persistent workspace/event boundary, collect only candidate
artifacts, and invoke final grading outside the contestant environment. It must
not solve the bridge by mounting authority keys or a Docker socket in the agent.
Actual Harbor environment/reset/security execution is required before setting
`harbor_runtime_verified=true`; parser acceptance or a source export is insufficient.

Preserve all prior task versions and the unexecuted earlier v2 runtime freeze.
Only root may launch the requested fresh gpt-6-astra solver; no author witness,
operator artifacts, earlier attempts or historical accepted results belong in its
public context.
