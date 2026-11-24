# Task01 public runtime interface

Read `/task/blind_prompt.md` and `/task/DELIVERY.md` through the supplied fixed
endpoint. `/task` is read-only public input; `/work/output` is your persistent
editable output. No solution, witness or prior candidate is supplied.

The dispatcher supplies one fixed host command. Invoke exactly that command
with a single JSON object in a quoted literal heredoc. Do not add host arguments,
environment overrides, shell expansions, command chaining or host file access.
The request fields are `argv` (array of literal strings), `cwd` (container path),
`stdin` (literal string), and optional `timeout_seconds` (1–900, default 120).
Each program runs inside the persistent public-only container, not on the host.
For example:

```json
{"argv":["cat","/task/blind_prompt.md","/task/DELIVERY.md"],"cwd":"/work","stdin":""}
```

Use ordinary container programs to inspect public data and edit your work.
Participant Python need not use isolated mode. The trusted transport uses
isolated Python itself. Commands receive EOF after the supplied stdin bytes.
The deadline remains active even after output streams close; remaining process
group descendants are cleaned up when a command ends.

The public actions advertised in DELIVERY.md are mapped without changing their
meaning to these reserved singleton argv values:

| Public action | JSON `argv` |
|---|---|
| Stage pnr | `["task01-pnr"]` |
| Stage spice | `["task01-spice"]` |
| Stage cad | `["task01-cad"]` |
| Bulletin | `["task01-bulletin"]` |
| Release | `["task01-release"]` |
| Evaluate / public goal feedback | `["task01-evaluate"]` |

Reserved controls take no argv arguments or stdin. Supply `cwd: "/work"` and
`stdin: ""`. They use the fixed native callback deadline (1800 seconds), not the
ordinary program timeout. Their stage budgets, prerequisites, event semantics,
revision checks and feedback are exactly the published task contract. Public
evaluate is legitimate participant feedback, not an independent external grade.
The contestant chooses its own edits and operation sequence.

The endpoint responds with JSON containing exit status, stdout/stderr and timing.
A still-running host tool may be polled only with empty `write_stdin` for that
tool's returned session ID. Do not use direct Docker, host tools, network,
connectors, UI, other chats, or operator/evaluator/witness/history files.
The available model tools are restricted by protocol, not a host-tool ACL.
The complete actual tool trace will be audited independently; prohibited outside
or private access invalidates the episode. Engineering acceptance is evaluated
externally after completion. No model success should be self-certified.
