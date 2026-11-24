# Agent and board loop closure with two-resource forecast

A fictional process-improvement office is preparing a historical training and migration handover using the supplied HMRC research process map. The original figure and accompanying discussion are real historical research, not current filing law. All change requests, approvals, query tickets, receipts, quotes, capacity and entity records are authored. No real filing, tax advice, system change or communication is authorized.

Prepare `/workspace/output/review.xlsx` and `/workspace/output/decision-note.docx`. Source PDF excerpt, figure PNG and full original extracted excerpt text are in `/workspace/input`, alongside the authored case.json and starter.xlsx. No external lookup, actual filing or messaging is required.

## Rules

1. Resolve each item to the highest APPROVED numeric revision effective on or before Settings cutoff. Each record fully replaces the earlier record. Proposed and future-effective records remain visible and do not apply. The source is a dated snapshot, not a live directory.

2. Process items in the listed priority order. Source answers must reflect the original visible chart; retain original accessible text/alternate descriptions and distinguish unsupported relations. Public codes in the source questions are ingestion values.

3. Derived workbook outputs must remain live when an approved numeric operational value changes or the cutoff advances to day 25. Each change is tested independently against the submitted baseline. These changes do not modify the historical publication.

4. Resolve each query independently by greatest APPROVED revision effective by cutoff. A query status CLOSED is evidence of closure; agreement in principle does not close it. Count OPEN queries at the stage attached to the original agent loop and separately at the board loop. Source stage 1 quarterly applicability is conditional: add a 1-hour quarterly preparation task only for entities whose Quarterly regime=1.

5. An entity is PACK HOLD if Pack approved<>1, then QUERY HOLD if any current agent/board query is open. Held entities reserve no resources. Otherwise schedule agent review on the single agent resource: start=max(Ready hour+applicable quarterly preparation, previous scheduled agent finish). Agent finish=start+Agent review hours. Then board review uses a separate single board resource for 2 hours: board start=max(agent finish, previous board finish), board finish=start+2. Mark LATE if board finish exceeds deadline else READY. Held rows have zero finish/cost.

6. Cost uses the chart legend for the agent and board review stages: external labor is 140/hour; in-house labor is 90/hour. Quarterly preparation costs 90 if applicable and scheduled. Submission and payment are distinct later stages and are neither scheduled nor counted as completed in this forecast. Show both open-loop counts, both finish times and readiness in the workbook and handover.

## Native delivery contract

Use the starter Source, Records, Items, Settings, Decisions and Summary sheet names, IDs and row order. Preserve all original input columns and any Quotes/Queries/Receipts input columns. Helpers are permitted, including the optional Resolved sheet. Complete every requested Source observation from the original diagram and accompanying discussion. Original accessible text remains available; no perception tool is mandated. Fill the published Decisions/Summary columns using native formulas that update after an approved numeric field or cutoff change. Exact public status codes are ingestion values. Do not infer a direct edge from an indirect path or erase a conflicting representation.

The output workbook must be self-contained, without macros or external links. Numeric fields are numbers, not strings. Hours denote contiguous simulated working-hour units. Zero on a held timeline or cost means unscheduled/unpayable, not physically zero work. No source statement constitutes current legal or tax advice.

The editable Word note must provide a title, at least 70 words describing decisions, unresolved matters, genuine source context and authored operational records, plus two native tables under the exact Decisions and Summary public headers from case.json. Match baseline workbook data by unique IDs; row order and decimal formatting may vary. Preserve at least six significant digits where needed. Free prose is presence-checked and may use any clear wording; no hidden literal source quotation is required. The verifier checks factual observations, structured results, Word agreement, and native recalculation under two independent input continuations. File/API interactions only; no GUI or particular modality-use claim.

Source publication permits attributed reuse under OGL v3, with nonmisleading historical context. See SOURCE_ATTRIBUTION.md and the retained copyright page. These simulated records are not a real customer's tax return or a published government assignment.
