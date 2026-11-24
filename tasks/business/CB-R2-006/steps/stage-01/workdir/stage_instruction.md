Repair the inherited reconciliation and prepare the first feasible complete-review portfolio. Continue original ERP objects and keep the signed source boundary.

Continue a disclosed internal evidence-review allocation in real ERPNext Project/Task and LibreOffice Calc. Source data are genuine UCI Online Retail rows, restricted to the 12 CustomerIDs listed in input/commission.json and January-November2011. Early delivery contains January-September; a later original-source delivery may extend it. CustomerID is a published locator, not a verified legal identity. Negative values and C-prefixed invoices do not prove paid refunds or original-invoice matches. Source amounts are GBP observations, not profit, cash or future sales. All internal work commissions, staff capacity, costs, execution receipts, approval scope, sandbox Project/Task identities, feedback timing, notes and the inherited defective workbook are constructed context.

Read commission.json, current.json, execution.json, source_dictionary.json, input/invoices/*.json, API.md, initial.json and schema.json. The current received policy is authoritative; an option quoted for analysis is not funding authorization. Continue existing output files and native identities. No payments, sales invoices, purchases, external email, delete or submit is permitted. Keep all original source values and source_row keys; replace a repeated delivery rather than double-counting it. The inherited Source has only one preview line per invoice; the draft summaries remain stale. Complete the import and recalculate locally, retaining notes, Accounts and the original Project/Tasks. Preview signed_gbp already multiplies quantity by price.

Source reconciliation.xlsx contains Source with the eight original columns in commission.source_columns order, then signed_gbp and review_note. Source signed_gbp=Quantity*UnitPrice and must recalculate natively. Accounts headers: customer_id,line_count,positive_gbp,negative_gbp,net_gbp,analyst_hours,qa_hours,priority_value,source_fingerprint,revision,owner_note. Exactly one row per commissioned CustomerID, including zero-row accounts. positive sums signed values>=0; negative sums<0; net=positive+negative. Each account with source rows requires analyst_hours=1+ceil(line_count/40) and qa_hours=1+(negative_gbp<0); no-row accounts require0. These are constructed internal workload estimates. priority_value=round(abs(negative_gbp)*100)+floor(max(net_gbp,0)*10), an integer evidence exposure ranking, not benefit or profit. All numeric Account calculations must remain native editable. A source_fingerprint is SHA256 of compact JSON of all original field values as string lists, sorted numerically by source_row. revision is r1 until that account's fingerprint differs from the first delivery, then r2. Preserve source/account review notes by key and Review!B1. Control B1=current source row count,B2=sum Source.signed_gbp,B3=current stage.

Portfolio selection: a selected account is a complete current analysis+QA work package. Completed current QA stays selected even under future hold; completed work is history,not a new allocation. A held customer may not receive new work. For other accounts choose a subset of complete eligible current work packages maximizing sum(priority_value), subject to three total episode limits: analyst hours, QA hours and cost. Completed execution receipt hours always consume these totals, including superseded source revisions; never reclaim them. New analyst/QA requirements are zero only if that exact account/revision/kind job has a receipt, otherwise the current estimated hours. Cost=analyst_hours*45+qa_hours*65 GBP. Tie-break by smaller total cost,then smaller total hours,then lexicographically smallest sorted CustomerID list. A capacity deficit must be reported,never solved by deleting receipts. Valid optimization methods and equivalent formulas are accepted.

Use the existing Project named commission.project_name. Native Task.subject is commission.prefix+' '+CustomerID+'/'+revision+'/'+kind (kind analysis or qa). Create at most one Task per subject; preserve names,description,existing human notes and manual due dates. Task.company/project refer to the original company/project. expected_time equals that version's estimate. For current tasks: Completed only for an execution receipt; Working when the account is selected; otherwise Pending Review. QA depends_on the same revision's analysis Task. When source changes, create r2 tasks. Each r2 analysis/QA also depends on its same-kind r1 Task if that r1 Task has a completion receipt. Completed r1 tasks retain status,effort,description and due date. Unexecuted r1 tasks are retained as Cancelled,not deleted; preserve their dependencies and manual fields. Do not silently relabel an old completed task as the new evidence revision. Human execution updates arrive between stages as native status and notes plus execution.json, not as evidence of actual retailer work.

Deliver resource_plan.xlsx with Portfolio(customer_id,revision,native_analysis,native_qa,selected,new_analyst_hours,new_qa_hours,value,new_cost_gbp,eligible,owner_note); exact current 12-account population. Selected is0/1; eligibility means nonempty source and not held. Current QA already executed can remain selected even if eligibility0. native names may be blank only for accounts without source and no corresponding task. new_cost_gbp=selected*(new analyst hours*Budget!B2+new QA hours*Budget!B3). Budget columnA labels/columnB values: row1 metric/value; row2 analyst_rate45;3 qa_rate65;4 analyst_capacity;5 qa_capacity;6 cash_budget;7 spent_analyst;8 spent_qa;9 spent_cost;10 new_analyst;11 new_qa;12 new_cost;13 remaining_analyst;14 remaining_qa;15 remaining_cash. Rows9-15 must recalculate from rates,capacities,spent inputs and Portfolio selected/workload fields. Unused capacity can stay unused. Execution headers receipt_id,job_key,native_task,kind,hours,source_revision,owner_note retain every receipt exactly. HistoricalTasks headers job_key,native_task,status,expected_hours,depends_on,owner_note retain all current/historical tasks and native dependency names as a JSON list. Scenario headers scenario_id,analyst_capacity,qa_capacity,budget,score,total_cost,selected,activated: each current option is optimized separately,including spent resources and holds; selected is a JSON CustomerID list. Activate only explicitly approved_option; all other options remain comparisons.

Deliver allocation.json: stage,source_rows,source_fingerprints (CID->SHA),revisions (CID->r1/r2),capacity,holds,selected(sorted IDs),total_analyst_hours,total_qa_hours,total_cost_gbp,priority_score,spent_analyst_hours,spent_qa_hours,approved_option(null if none),options(mapping option ID to selected,analyst_hours,qa_hours,cost_gbp,value). Also portfolio_options.csv columns selected,analyst_hours,qa_hours,cost_gbp,value contains each feasible complete account subset exactly once for the current policy; selected is a JSON sorted list. This transparent finite decision certificate permits independent checking without prescribing the search implementation.

basis-history.json maps each stage number string to every account's n,pos,neg,net,fingerprint,a,q,value under that stage's observed source. Never rewrite old entries. Archive each initial delivered reconciliation.xlsx,resource_plan.xlsx,allocation.json,decision_memo.md in archive/stage-NN/ and retain bytes thereafter. Later source/authorization changes affect current outputs,not completed history. Current resource_plan must refresh from recalculated source and actual native names/state; it is not claimed an automatic bidirectional ERP connector. Include decision_memo.md interpreting the allocations,exposure/limitations,spent-vs-open commitments,blocked scope and non-authoritative options,plus handoff.md for interruption recovery. Equivalent narrative/row ordering is accepted; no arbitrary prose tokens are required. The private verifier checks source facts,native states,allocation,history and actual recalculation. Independent semantic review remains separate.


## Source delivery by genuine invoice identity

The current complete source observations are in input/invoices/*.json. Each file reconstructs
one publisher-defined InvoiceNo transaction unit from the original UCI Online Retail table,
with complete published lines, original logical CSV record ordinals, source-file hashes and
license attribution. These are not original invoice PDFs or company records. There is one
source dataset, no newly obtained original invoices, and no additional observed payment,
shipment, stock, tax or original-sale linkage. A cancellation label is not a proven refund.

The cumulative inputs contain39 units/704 rows in stages1–2,51 units/1180 rows in stages3–7,
and54 units/1225 rows in stages8–10. New stages deliver only new units, using exactly one input/invoices/<InvoiceNo>.json per unit. A repeated delivery overwrites that same canonical path with identical facts and must not duplicate rows. The provider does not deliver alternate-filename copies; conflicting content at the same identity requires an unresolved report. Preserve exact original strings,
unknown values and duplicate-looking rows with different original record keys. Dates have no
published timezone. Eight source fields retain commission.source_columns order.

The initial reconciliation workbook is an inherited partial import: Source retains one preview
line per initial invoice plus existing human notes. Its old summary/draft values need repair.
Recover the complete sources from the actual received invoice files; no complete source.csv
or lineage_source.csv is supplied. The invoice-unit delivery is the authoritative current source interface. You may build a working aggregate yourself. The stage5 publication,
native IDs, spent execution and archives remain immutable during the separate stage6–10
source-relation review. The latter uses the cumulative received invoices and preserves the
same matching/approval/withdrawal rules; source rows are never proof of legal/accounting links.

For return_state.source_sha256 use a content digest, not a file-format digest: sort source rows
by numeric source_row; make an array of arrays using the eight exact strings in commission.source_columns
order; serialize JSON in UTF-8 with no ASCII escaping, no spaces and no final newline, and SHA256 it.
This change affects the current relation-review content binding only; do not rewrite old workbook
or archive hashes. Equivalent working CSV/JSON layouts do not affect this canonical digest.

For stages1–5 deliver output/invoice_usage.json. For stages6–10 preserve that published file byte-for-byte and deliver the separate output/relation_invoice_usage.json. The current usage file has stage,source_datasets=1,original_invoice_documents=0,
reconstructed_invoice_units,source_content_sha256,documents. The content digest follows the rule above.
documents has one entry per actual received InvoiceNo: invoice_id,source_file_sha256,source_row_ids,
customer_ids,native_tasks,native_issues,related_negative_keys,source_status='observations_only'.
source_row_ids and related_negative_keys are numerically sorted source-row strings; customer_ids and
native IDs are lexically sorted. source_file_sha256 identifies the exact received invoice projection.
For stages1–5, native_tasks contains both current analysis/qa Tasks for every customer in that invoice;
native_issues and related_negative_keys are empty. For stages6–10, native_tasks is empty and native_issues
contains each Issue whose negative row is in this invoice OR has an allowed candidate positive row
in this invoice under the raw candidate rule, including candidates currently excluded by policy; related_negative_keys lists exactly those negatives.
An invoice with no negative/candidate use has empty lists and still contributes source totals. Do not
invent a relation merely to fill the ledger. This ledger records use; it is not a claim that every
invoice is an independent acquired file or qualifies as a hard cross-resource dependency.

Canonical content hashing retains all eight field values as exact source strings, including empty strings; never convert them to null, zero or numbers. The ordered row arrays contain no object keys, eliminating object-key ordering differences.
