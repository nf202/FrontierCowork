# MTD process change-set rollback and control-route review

A fictional process-improvement office is preparing a historical training and migration handover using the supplied HMRC research process map. The original figure and accompanying discussion are real historical research, not current filing law. All change requests, approvals, query tickets, receipts, quotes, capacity and entity records are authored. No real filing, tax advice, system change or communication is authorized.

Prepare `/workspace/output/review.xlsx` and `/workspace/output/decision-note.docx`. Source PDF excerpt, figure PNG and full original extracted excerpt text are in `/workspace/input`, alongside the authored case.json and starter.xlsx. No external lookup, actual filing or messaging is required.

## Rules

1. Resolve each item to the highest APPROVED numeric revision effective on or before Settings cutoff. Each record fully replaces the earlier record. Proposed and future-effective records remain visible and do not apply. The source is a dated snapshot, not a live directory.

2. Process items in the listed priority order. Source answers must reflect the original visible chart; retain original accessible text/alternate descriptions and distinguish unsupported relations. Public codes in the source questions are ingestion values.

3. Derived workbook outputs must remain live when an approved numeric operational value changes or the cutoff advances to day 25. Each change is tested independently against the submitted baseline. These changes do not modify the historical publication.

4. Only implement a selected change when Implement approved change=1 and Change window<=1. Otherwise retain the actual original source edge. Desired edge present is Boolean 1/0. All source questions refer to direct directed connectors; do not infer a shortcut from a multi-step route. Required final edge is a separately authored migration policy, not a source fact.

5. If implemented edge differs from required final edge, choose the cheapest available quote A/B from Quotes to restore the required connector. Available=1 means that restoration quote is approved; ties choose A. No other combination can satisfy a missing direct required connector. If neither quote is available, mark BLOCKED. If no difference mark KEEP with zero rollback hours/cost. The record Change window is an integer 0 or 1; other nonnegative values mean outside this implementation window.

6. Quotes are labor costs in USD, not times. Restoring a connector takes one working hour regardless of quote cost. Record original state, implemented state, chosen correction, final state and cost. A workstream releases only if every final edge equals its required state. Preserve manual control loops even where a proposed change removes one direction. Never use the historical map as current tax-filing guidance.

## Native delivery contract

Use the starter Source, Records, Items, Settings, Decisions and Summary sheet names, IDs and row order. Preserve all original input columns and any Quotes/Queries/Receipts input columns. Helpers are permitted, including the optional Resolved sheet. Complete every requested Source observation from the original diagram and accompanying discussion. Original accessible text remains available; no perception tool is mandated. Fill the published Decisions/Summary columns using native formulas that update after an approved numeric field or cutoff change. Exact public status codes are ingestion values. Do not infer a direct edge from an indirect path or erase a conflicting representation.

The output workbook must be self-contained, without macros or external links. Numeric fields are numbers, not strings. Hours denote contiguous simulated working-hour units. Zero on a held timeline or cost means unscheduled/unpayable, not physically zero work. No source statement constitutes current legal or tax advice.

The editable Word note must provide a title, at least 70 words describing decisions, unresolved matters, genuine source context and authored operational records, plus two native tables under the exact Decisions and Summary public headers from case.json. Match baseline workbook data by unique IDs; row order and decimal formatting may vary. Preserve at least six significant digits where needed. Free prose is presence-checked and may use any clear wording; no hidden literal source quotation is required. The verifier checks factual observations, structured results, Word agreement, and native recalculation under two independent input continuations. File/API interactions only; no GUI or particular modality-use claim.

Source publication permits attributed reuse under OGL v3, with nonmisleading historical context. See SOURCE_ATTRIBUTION.md and the retained copyright page. These simulated records are not a real customer's tax return or a published government assignment.
