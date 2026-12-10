Take over from Lynn Blair in coordinating NNG Bushton metering matters and prepare a business handoff that others can continue working from. Independently search the original emails and readable attachments delivered in successive rounds. Use create_record to create and continuously update five tables: agreements and correspondence, document history, testing and operations, metering incidents, and quantities and allocation. Submit an English handoff brief each round. Preserve historical versions and distinguish suggestions, internal approval, the counterparty's agreement, and execution. Identify owners, deadlines, conditions, and dependencies across tables. Save follow-up questions as drafts only. Do not send external emails, make payments, sign contracts, or post entries to systems.

This task uses an isolated communications workbench. First call context to read the current business time, handoff protocol, and public identity guide, then use catalog to discover the tables. Independently search delivered emails, read original messages and attachments, and create or update persistent records. Save an English handoff brief of at least 200 characters each round. Call handoff to seal that round's deliverables and receive the next batch, continuing until closed=true. There are 9 rounds, with a maximum of 600 business-tool calls and a total execution time limit of 1800 seconds. Use only materials delivered by the current round. Save follow-up questions as drafts only; do not send them or carry out real-world business operations.

Prefer the cowork_business MCP tools. If your agent is not connected to MCP, use the equivalent CLI in the terminal:

```sh
cowork context
cowork tools
cowork call catalog '{}'
cowork call search_messages '{"query":"","offset":0}'
```

The records and per-round handoffs saved through the tools are the deliverables; describing work only in your final response does not count as saving it. Each round's records are scored row by row for business correctness against the delivered sources: every expected row must exist once, and its fields must match what the sources support (unknown stays blank). Equivalent expressions supported by the sources are accepted. A handoff brief of at least 200 characters must be saved every round; rounds without one score zero. Do not access the external internet, other tasks, or grading files. Do not grade your own work as passing.
