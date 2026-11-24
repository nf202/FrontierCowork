# SF5-01 isolated transport successor handoff

This supersedes LAUNCH_HANDOFF.md only for the unlaunched task01 transport.
Use the exact successor admission and independent transport approval before
dispatch. No model has been launched by this repair team. The historical v1
admission, handoff, review and transport snapshots remain preserved; its old
candidate-01 was never used for a model and is stopped.

Task: `SF5-01`, `delivery-20261008-r1`, source identity
`SF5-01@sha256:7c1d340728278e59b35e116b4c4681a2adffe3e63de8b3698b8a2e17a0292862`.
Public digest: `5856cf968f8efaca0cb993616bc60b95733983079ffe6f18ed987ad204015b4e`.
Evaluator digest: `86baa6606258565bc7b8549da0c4a457580774fc681e16ec8a7ce884382e8b69`.
These scientific bytes are unchanged. This is not a task redesign or new
scientific qualification; the successor explicitly inherits versioned native
evidence and independently tests the changed transport.

## Exact launch bindings

The successor contract is `admission_manifest_transport_v2.json`; the additive
independent review is `validator/review_transport_v2.json`. Their exact hashes
and the central check are recorded in `READY_TRANSPORT_V2.json`. Historical
native execution is not relabeled and no author/native pass is a model result.

Fresh session: `candidate-02`; container
`64e5957ad311d0515ac70dd6392883fece3941e9cee225bb8ce34973d6736f41`.
The preflight is `runs/candidate-02/broker/pristine_preflight_v2.json`, SHA256
`8ab8ef975ba20193d521ae251886a9c3403c7e05ef74302898401080b386d609`.
It records goal false, zero candidate commands, only initial `events.json`,
and all public-only persistent-container boundary checks passing. No output
from the private witness or prior candidate was copied into this session.

The only permitted fixed host command is:

```text
/Library/Developer/CommandLineTools/usr/bin/python3 -I /Users/mac/Documents/ChatGPT/COWORK/engineering_lab/_repairs/task01_delivery_20261008/runs/candidate-02/broker/endpoint.py
```

There are no candidate-supplied host arguments. Endpoint SHA256:
`30ea01cc3e65f0ddf1d68f2bd0d84b717c22b9cdec5133dcc706857fec03c88f`.
Supply the model only the fixed invocation, its exact protocol restrictions,
and `PUBLIC_RUNTIME_BRIEF_V2.md`, SHA256
`5d085c52940090500405125fa13efad018efe52cc715928d37e92df21632051b`.
The public task prompt is `/task/blind_prompt.md`; runtime rules are
`/task/DELIVERY.md`. Do not send this operator handoff, any reviewer/private
content, feasibility witness, expected solution, or prior candidate output.

Use a quoted literal JSON heredoc and only `argv`, `cwd`, `stdin`, and optional
`timeout_seconds`. The public runtime brief maps all advertised stage, bulletin,
release and evaluate operations to reserved singleton `task01-*` argv. Public
evaluate remains legitimate goal/status feedback; it is not the external grade.
Private paths and administrative actions are not candidate operations.

## Changed transport and proof

Trusted endpoint, backend, engine and container supervisor use Python `-I`.
Only fixed operator module paths are inserted for the trusted imports.
Participant argv executes literally inside Docker and need not use `-I`.
The supervisor delivers literal stdin and EOF, waits for live children after
stdout/stderr close, enforces the complete declared deadline, and cleans up
the command process group on both timeout and normal completion.

`validator/evidence/transport_v2_final/report.json`, SHA256
`4655205ec7e4f7e4b79b8e4830913549a2c5464ca79d11c5e9b7b22efd9fd0c5`,
records eleven actual cases under unchanged final production hashes: literal
metacharacter/Unicode stdin and EOF; ordinary success; closed-stream success
after 3.5 seconds within a 6-second deadline; timeout after closed streams;
descendant cleanup after timeout and after normal parent exit; and live public
evaluate/bulletin/release routing. Extra host arguments are rejected. The
earlier in-flight code-change proof is explicitly non-admitted and preserved.
The scientific engine and all six public action mappings retain their prior
semantics, allowing exact unchanged native/event evidence to be inherited.

## Actual external audit and final grading

`hard_model_tool_confinement: false`. No host-tool ACL is available. The endpoint
enforces the inspected Docker boundary, while other model tools are restricted
by broker-only protocol. Root's dispatcher owns the fresh model launch and
must arrange a complete external audit through actual termination.

Audit helper: `engineering_lab/_repairs/blind_trace_audit_20261008/audit_trace.py`.
Use the exact model agent, nonce, actual tool trace, fixed command above and
`runs/candidate-02/broker/facade_commands` as `--commands`. These outer records
preserve the original public JSON. Each record has the same command ID as its
backend record and hashes both backend request and receipt under
`runs/candidate-02/broker/commands`. Check those links too. An incomplete trace
is unverified; prohibited outside/private access invalidates the episode.
Broker logs alone cannot establish actual model protocol compliance.

After the model terminates, independently audit its trace and run the manifest's
external evaluator against the fixed session. Bind the result to source,
manifest/public/evaluator/transport hashes, endpoint, run and container identity.
Distinguish infrastructure failure, invalid protocol, and engineering failure.
Harbor remains source-only with a native runtime bridge hold; this direct
broker handoff does not imply Harbor execution or publication approval.
