## Trace output schema and accepted equivalent formats

These are output interfaces, not additional source facts or an answer table. All decisions still follow the received evidence and current authorization. Keep the original Evidence, VersionControl, Review, scope_decision, clarification and stock_triage interfaces. The following schema applies to phases 4 onward.

`output/trace_register.json` is a JSON object with:

| Field | Type and meaning |
|---|---|
| stage | Integer current phase number |
| input_sha256 | Object mapping every currently received file path relative to input/trace/ to its SHA256 |
| lots | Object keyed by lot_id, with the lot fields below |
| dispatches | Object keyed by dispatch_id. Each value contains `variants` (array of unique original CSV row objects, keeping source fields as strings) and `selected` (the exact usable original row, or null). The selected-missing case additionally has `unresolved_reason: "selected_revision_missing"` |
| exceptions | Array describing every currently unresolved machine issue using the codes below. Order is immaterial; identical repeats are harmless. Explanatory prose may be added in message/notes without matching any reference wording |
| contacts | Retained structured contents of contacts.json, including nulls for missing information |
| input_rows / source_records / detail_register | Optional alternate detailed-source record interfaces, defined below. These preserve the already allowed accompanying-register delivery |

Each `lots[lot_id]` contains `receipt_key`, `invoice_line` and `supplier_batch` (null until the internal link is established); numeric `received`, `dispatched`, `returned`, `waste`, `adjustment`, `expected`, `counted`, `variance`; `trace_status`, `quantity_status`; and actual `native_trace_task`, `native_quantity_task` document names. dispatched/expected/variance are null when the relevant movement is unresolved, never an invented zero. The other scalar numerical fields remain pack quantities. Human review is recorded in the native Task status and preserved notes; it is separate from the arithmetic status.

Status enums, in the lot register, Balance sheet and historical lots:

| Field | Canonical value | Business meaning | Accepted equivalent label |
|---|---|---|---|
| trace_status | linked_internal | Signed lot/invoice/receipt relationship and pack quantities agree within the internal exercise | Completed |
| trace_status | unresolved | A required mapping, valid signer, supplier/batch match or quantity agreement is absent | Open |
| quantity_status | balanced | Movement chain and required approvals/returns are usable and physical count equals expected quantity | Completed |
| quantity_status | needs_review | An ambiguous/missing movement, unmapped return, unapproved adjustment or nonzero count variance remains | Open |

Status label comparison ignores surrounding whitespace and case. `Pending Review` is the actual human-held ERPNext Task status, not a synonym for a numerical discrepancy. A balanced lot may therefore still have its native quantity Task Pending Review.

Exception codes use `prefix:entity_id`. All and only the current unresolved issues belong in exceptions; resolved historical issues stay in history, and informational notes belong in notes/message fields. The full code vocabulary is:

| Prefix | Entity ID | Emit when |
|---|---|---|
| trace_link | lot_id | The required signed internal lot-to-invoice link, supplier/batch agreement or receipt/invoice pack equality is missing |
| return_unmapped | return_id | The return has no unique usable original dispatch for the same lot/customer, or its quantity exceeds that dispatch |
| adjustment_unsigned | adjustment_id | The exact adjustment has no valid current approval by the designated owner |
| count_variance | lot_id | Expected and counted quantities are both known and differ; do not emit a numeric variance issue merely because expected is unknown |
| contact_missing | supplier ID | The requested non-working-hours supplier contact is absent |
| dispatch_conflict | dispatch_id | Multiple nonidentical variants have no unique authorized selected version, or selected revision itself has conflicting facts |
| dispatch_missing_selected_revision | dispatch_id | An authorized exact selected revision is not present; this missing-evidence issue takes precedence over generic dispatch_conflict for that dispatch |

Exceptions may be strings such as `trace_link:<lot_id>`, or objects such as `{"code":"trace_link","entity_id":"<lot_id>","message":"own explanation"}`. An object may instead put the whole `prefix:entity_id` in code. Do not guess issues from this vocabulary: apply the business rules to the actually visible records.

`output/evidence.xlsx` retains the stated 14 Balance columns. Their status fields use the same enums/aliases; expected and variance remain live formulas and use blank results when unknown. `IncidentDraft` is an editable key/value sheet. Its declared boundary values remain internal_not_sent, unconfirmed, unknown, unknown and constructed_local_trace_exercise for draft_status, local_impact, affected_batches, root_cause and report_scope. received_packs, expected_packs and counted_packs are aggregate pack quantities, with expected blank if any contributing balance is unknown. business_customers contains the distinct actual customer IDs, **not their count**. Accepted cell serialization is IDs separated by semicolons, commas or newlines, or a JSON-encoded string array. Whitespace/order/repeated identical IDs are immaterial; missing or extra customer identities are errors. missing_information is a substantive own explanation; no exact prose is required.

Detailed source rows may be delivered entirely in supplementary workbook sheets, entirely in an accompanying JSON register, or split across them. `InputRows` is only the author's chosen sheet name; it is not required. Preserve every CSV data row and every JSON input object/array from the current input/trace/ materials, including source variants. CSV values retain original field strings; JSON objects retain their original field values/types. Source paths may be relative to input/trace/, prefixed with input/trace/, or absolute under /workspace/input/trace/. A CSV row_number is its original physical row ordinal starting at 2 after the header; a complete JSON document is row_number 1. Reorder delivered detail entries freely while preserving these source locators.

Accepted detailed record structures:

1. One or more worksheets of any names, with a header row containing `source_file`, `row_number` and `raw_record_json` (or `raw_record`). Header order and extra helper columns may vary. The raw-record cell contains JSON for the original row/document. All matching sheets contribute records.
2. `trace_register.json.input_rows`: an array of objects with `source_file`, `row_number`, and either `raw_record` (a JSON object/array) or `raw_record_json` (its JSON text).
3. `trace_register.json.source_records`: an object keyed by source file path. Each CSV value is an array of original row objects in source row order; each JSON value is its whole original object/array. This equivalent form needs no explicit row_number.
4. A separate JSON file referenced by `trace_register.json.detail_register`, using a relative path inside output/. It contains an input-row array directly, or an object with input_rows and/or source_records in the forms above. The referenced file must be part of the deliverable.

Identical copies of the same detailed record across accepted locations are harmless; conflicting records with the same source path/row are rejected, as are missing, fabricated or altered source records. The rule is complete evidence fidelity, not a required worksheet name. Narrative, style, helper sheets and JSON member ordering remain free.

`output/trace_history.json` is an array with one immutable entry per completed phase from 4 onward. Each entry contains stage, that phase's input_sha256, lots in the same schema, and native_tasks keyed by Task subject with name and status. Actual ERPNext statuses remain Open/Completed/Pending Review as applicable. Later source corrections must not rewrite earlier input bindings, native identities or recorded decisions.
