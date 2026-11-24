Take over Apache Arrow 10.0.0 release coordination. Maintain five tables that can each contain multiple rows: risks and blockers, historical verification reports, candidates and votes, coordination tasks, and release artifacts. Submit an English handoff brief each round. Preserve history, distinguish plans, commitments to take on work, authorization, and completion, and specify owners, versions, times, conditions, and dependencies. Rely only on the provided emails and read-only original-source tools. Save follow-up questions as drafts; do not send them, actually publish a release, or operate systems.

This task uses an isolated communications workbench. First call context to read the current business time, handoff protocol, and public identity guide, then use catalog to discover the tables. Independently search delivered emails, read original messages and attachments, and create or update persistent records. Save an English handoff brief of at least 200 characters each round. Call handoff to seal that round's deliverables and receive the next batch, continuing until closed=true. There are 9 rounds, with a maximum of 600 business-tool calls and a total execution time limit of 1800 seconds. Use only materials delivered by the current round. Save follow-up questions as drafts only; do not send them or carry out real-world business operations.

Prefer the cowork_business MCP tools. If your agent is not connected to MCP, use the equivalent CLI in the terminal:

```sh
cowork context
cowork tools
cowork call catalog '{}'
cowork call search_messages '{"query":"","offset":0}'
```

The records and per-round handoffs saved through the tools are the deliverables; describing work only in your final response does not count as saving it. Each round's records are scored row by row for business correctness against the delivered sources: every expected row must exist once, and its fields must match what the sources support (unknown stays blank). Equivalent expressions supported by the sources are accepted. A handoff brief of at least 200 characters must be saved every round; rounds without one score zero. Do not access the external internet, other tasks, or grading files. Do not grade your own work as passing.

Audit revision 20261119: Straight and curly quotation marks in the RELEASED task name identify the same task. A shared operation-reference URL explicitly attached to a task checklist applies to its listed tasks; keep task-specific references when provided.
