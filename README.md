# FrontierCowork

FrontierCowork is a benchmark of 120 tasks for evaluating LLM agents on real-world professional work.
Each task asks the agent to turn a commission and authentic materials into native deliverables (spreadsheets, documents, structured records, engineering artifacts, or design projects), and every task is distributed as a [Harbor](https://github.com/harbor-framework/harbor) task package.

## Contents

| Domain | Tasks | Task forms |
|---|---|---|
| Office | 22 | Decision analysis (11); Template completion (4); Document revision (4); Report construction (3) |
| Communication | 26 | Deal coordination (15); Release coordination (7); Commitment tracking (4) |
| Research | 16 | Claim auditing (6); Rule-based analysis (4); Record linkage (3); Pipeline migration (3) |
| Engineering | 16 | Design closure (6); Control tuning (5); System repair (5) |
| Business | 20 | Reconciliation and audit (7); Approval decisions (5); Dashboard revision (4); Capacity planning (4) |
| Media | 20 | Film production (13); Publication layout (3); Design revision (4) |

- `tasks/<domain>/<task_id>/`: one Harbor task package per task (`task.toml`, `instruction.md`, `environment/`, `tests/`, and, where available, `solution/`; multi-stage tasks additionally contain `steps/<stage>/`).
- `tasks.csv`: task index with domain, task form, number of stages or rounds, and the six challenge annotations (1 = the task exhibits the challenge).

## Scoring

Office, research, and engineering tasks are scored by programmatic verifiers; communication tasks by row-level matching of structured records; business tasks stage by stage, with the task score equal to the mean of the stage scores; media tasks by an independent rubric-based model reviewer, using the commission, rubric, and assessment contract shipped in each media package (media packages contain no reference solution).
Verifiers run in a separate container and are hidden from the agent.

## Running the tasks

Packages follow the standard Harbor layout and can be run with any Harbor-compatible runner.
Note the following before running:

- **Container images.** Business, engineering, and media tasks use prebuilt runtime images referenced by content digest under the placeholder registry `registry.example.com/frontiercowork/`.
  All **245 prebuilt images** (170 business, 55 engineering, 20 media — including all agent, per-stage verifier, and compose service images; 20.94 GiB deduplicated) are publicly available as a lossless Docker Registry V2 mirror on ModelScope: **[nf2026/FrontierCowork](https://www.modelscope.cn/datasets/nf2026/FrontierCowork)**.
  Office, research, and communication tasks build their environment from the Dockerfiles in each package and need no prebuilt image.
  Because the ModelScope release preserves the exact original Docker V2 Schema 2 manifest bytes (rather than `docker save` OCI archives), serving them locally with `reproduction/images/serve_registry.py` or mirroring them into your own registry with `reproduction/images/push_to_registry.py` keeps every `@sha256:` digest unchanged; only the `registry.example.com/frontiercowork` prefix needs to be replaced. See `REPRODUCTION.md` for step-by-step instructions.
- **Model relay.** Tasks without internet access reach the model through a restricted relay configured in `environment/model-relay/`. The allowlist in `allowed-hosts.json` uses placeholder addresses (`192.0.2.x`) and the evaluation endpoint uses `llm-gateway.example.com`; set them to your own model gateway.
- **Hidden material.** `tests/`, `solution/`, and `private/` directories contain verifiers, reference solutions, and construction records. Do not expose them to the evaluated agent.

## Reproduction

`REPRODUCTION.md` states what runs directly from this repository, what needs the prebuilt images, and how the four scoring paths work.
`reproduction/media_review/` contains the independent review procedure and a script that scores a media deliverable with any OpenAI Responses-compatible model; the task-specific rubric, art guidance and assessment contract ship inside each media package.

## Release notes

This release is identical to the packages used in our evaluation except for infrastructure configuration: internal registry addresses, gateway addresses, and local paths were replaced by placeholders, and the hashes recorded in provenance manifests were updated accordingly. No requirement, input material, verifier logic, or reference solution was changed.
