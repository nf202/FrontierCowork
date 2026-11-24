# SF5-01 launch handoff

**READY for root's explicit fresh-model launch through the direct broker.**
The central admission checker returned READY with no missing gates on the
frozen delivery and independent review; a pristine candidate session is live.
Root alone dispatches the fresh model. No author run or runtime smoke is a model
result. Formal Harbor runtime remains a separate hold.

The task is `SF5-01`, version `delivery-20261008-r1`, source identity
`SF5-01@sha256:7c1d340728278e59b35e116b4c4681a2adffe3e63de8b3698b8a2e17a0292862`.
The append-only identity registries r4 and r5 include this source. The actual frozen
public digest and evaluator hashes come from `runtime_config.json` and
`admission_manifest.json`; do not infer them from the task number.

## Fixed contestant transport

Fresh candidate session `candidate-01` is created. Its container is
`85dd230b2dcd676cad004547fb126a3c08fbc925ef717e6eb09fa6b034b14df7`,
user `65534:65534`, public digest
`5856cf968f8efaca0cb993616bc60b95733983079ffe6f18ed987ad204015b4e`.
Its initial goal is false, its command log is empty, and no model has been
started. The exact fixed host invocation is:

```text
/Library/Developer/CommandLineTools/usr/bin/python3 -B /Users/mac/Documents/ChatGPT/COWORK/engineering_lab/_repairs/task01_delivery_20261008/operator/candidate.py --run-id candidate-01
```

Supply this argv from `runs/candidate-01/broker/state.json`. The model may use only that broker command
with a single literal JSON object on stdin. Permitted forms are:

```json
{"action":"exec","argv":["cat","/task/blind_prompt.md","/task/DELIVERY.md"],"cwd":"/work","timeout_seconds":120}
{"action":"stage","stage":"pnr"}
{"action":"bulletin"}
{"action":"stage","stage":"spice"}
{"action":"stage","stage":"cad"}
{"action":"release"}
{"action":"evaluate"}
```

These describe available operations, not a solution or predetermined revision.
The contestant chooses its edits and responses to native feedback. It can write
files or invoke native authoring tools only inside `/work/output/` through
`exec`, including container Python/shell argv with literal stdin. Each native
stage records the snapshot, outputs and attempt cost. Source assets at `/task`
are protected. Original attempts and events must stay intact.

The host command must contain only the fixed broker invocation plus a quoted
heredoc carrying JSON. No host file reads, shell expansions, command chaining,
Docker commands, environment overrides, arbitrary host paths, UI tools,
connectors, other chats or direct model coordination are permitted. The
contestant must not inspect operator/evaluator/witness/history material. A
broker tool process still running may be polled with an empty `write_stdin`
request only for that process's returned session ID.

## Actual confinement and independent audit

`hard_model_tool_confinement: false`. The collaboration API cannot impose a
host-tool ACL. The broker enforces its candidate Docker filesystem/resource
boundary, while the contestant's other tools remain restricted by protocol.
Root must arrange a complete external audit of the actual identified model
tool trace through termination. Any prohibited outside/private read invalidates
the trial. Broker logs alone cannot establish compliance.

The existing audit helper is
`engineering_lab/_repairs/blind_trace_audit_20261008/audit_trace.py`. Supply the
exact agent name, unique nonce, actual trace path, fixed broker command and
the corresponding `runs/<run-id>/broker/commands` directory. It supports the
literal quoted-heredoc request form used here. A final audit must include
termination and every broker record. An incomplete trace is unverified, not
protocol-conforming. Do not expose author outputs while collecting audit data.

## Lifecycle and final result

Operator lifecycle is `operator/runtime.py start|status|stop --run-id <fixed>`.
Start refuses existing sessions, verifies hashes and exact installed image,
and requires the coordinator's runtime lease and >=4 GB free disk under the
documented task01 resource exception. Stop
preserves the container and all files. The fresh candidate session contains
the pristine public export and initial event only, with goal false.

After the contestant stops, root verifies the external trace and runs the
operator evaluator against its fixed session. The exact command is stored in
the delivery manifest; candidate-authored output JSON is not the result. Bind
the outcome to source identity, public/evaluator/runtime hashes, run ID,
container identity and complete trace. Keep infrastructure errors, invalid
protocol and legitimate engineering failures distinct.

Formal Harbor execution and publication remain separate from this direct
broker run. See `harbor/CONTRACT.md` for the unverified two-image lifecycle
bridge and source-policy limits.
