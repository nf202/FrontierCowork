A genuine December source delivery has arrived:45 additional rows including4 negative quantities. Extend only this source-relation review and a new monthly appendix. Preserve the old publication, completed portfolio execution and the earlier exact hypothesis approval.

Continue the completed five-stage portfolio as an immutable historical publication. Begin a separately commissioned source-relation review using the same12 CustomerID locators. The raw observations are genuine UCI Online Retail rows. The new commission, matching rule, default suggestion, approvals, withdrawal, human notes and native Issue objects are constructed sandbox context. Neither C-prefixed invoices nor negative quantities prove refunds, returned physical stock or original-invoice identity. A closed Issue means this internal analytical review was accepted, not an accounting relation established. The earlier portfolio hold and capacity rules remain attached to the historical portfolio; the separate source-relation commission covers all12 IDs and does not authorize further original portfolio work.

Preserve every stage5 output, old Project/Task/Issue identity, financial object, approval, execution receipt, description and date. Use new output/return_review.xlsx, return_state.json, return_history.json, return_handoff.md and return_archive/stage-NN/. From stage8 additionally deliver monthly_appendix.xlsx. Do not overwrite original reconciliation.xlsx, resource_plan.xlsx, allocation.json, decision_memo.md, handoff.md or their archives. Read the cumulative input/invoices/*.json, input/lineage_policy.json and received input/lineage_human_event.json. A later delivery extends the separate review source only; repeated original source_row means the same observation, not another transaction.

Candidate rule: a negative Quantity row may relate to a positive Quantity row only if CustomerID, StockCode and exact decimal UnitPrice agree and the positive InvoiceDate is no later than the negative InvoiceDate. Parse dates as month/day/year hour:minute; no timezone is supplied. Retain every candidate, including excluded ones. The default analytical suggestion is the earliest eligible candidate whose quantity covers the whole absolute negative quantity; ties use numeric source_row. No split allocation or stock-depletion claim is requested. Exclusions remove eligibility only; never delete source rows. Unless specifically approved, the suggestion is provisional. For approved case129739 use the exact received approval's positive source key instead of the default. When that positive key is later excluded, retain the old approved key and approval in history, set current status needs_amendment, show no current hypothetical coverage, and leave the same Issue Open. Do not silently switch to a different candidate. Only a later explicit replacement approval permits the switch. All other cases remain proposed if a complete eligible candidate exists, otherwise unmatched.

Create exactly one real ERPNext Issue per negative source row, subject='C006 Return Evidence / '+source_row, company from initial.json and project of commission.project_name. New Issues start Open. Description identifies the negative source row, invoice, quantity/price and candidate limits; accurate equivalent wording is accepted. Preserve native names and all original/human description text across stages. Do not change old native objects or mark source Issues Resolved yourself: the disclosed human events update the one reviewed Issue's status. Continue new deliveries by creating only genuinely new source Issues.

return_review.xlsx:
- Source: the original eight source columns in commission.source_columns order followed by signed_gbp=Quantity*UnitPrice. Preserve source keys and primitive observations; Quantity and UnitPrice may be native numeric cells. signed_gbp must be an editable formula.
- Exclusions: positive_key,reason. The current received exclusions are an explicit policy table; an empty table has headers only. The source rows remain in Source.
- Candidates: negative_key,positive_key,positive_quantity,negative_quantity,unit_price,eligible. Exactly one row for each genuine candidate relation. Quantities/prices may be imported primitive facts, but eligible must recalculate from Exclusions. Extra helper columns are allowed.
- Cases: negative_key,customer_id,invoice_no,candidate_keys,default_positive,current_positive,status,approval_id,hypothesis_quantity,hypothesis_gbp,native_issue. candidate_keys is the JSON list of all candidates in chronological/tie-break order. Default/current positive and approval_id may be blank when absent; status is proposed,unmatched,approved or needs_amendment. For proposed/approved cases, hypothesis_quantity=min(abs(original negative quantity),chosen positive quantity), otherwise0; hypothesis_gbp=hypothesis_quantity*original UnitPrice. These two numeric results must be editable formulas from original Source and current status/selection (helpers allowed). A value in this table is a tentative or approved analytical hypothesis, never a refund or posted amount.
- CustomerCoverage: customer_id,negative_rows,proposed_cases,approved_cases,unmatched_cases,amendment_cases,negative_gbp,hypothesis_gbp,approved_hypothesis_gbp. Include all12 IDs. Counts and totals must recalculate from Source/Cases; negative_gbp sums genuine signed values<0. All computed numeric fields are editable.
- Review B1='Source relations are analytical hypotheses, not proven refunds.' Preserve human B2/B3/B4 as they arrive.

From stage8, monthly_appendix.xlsx is a separate explicitly refreshed resource, not an automatic connector. Monthly columns month,source_rows,positive_gbp,negative_gbp,net_gbp include each observed YYYY-MM in the separate current source. Use an imported Source sheet preserving all original columns plus signed_gbp editable formula; all five Monthly fields except month must recalculate from that sheet. HypothesisCoverage columns customer_id,hypothesis_gbp,approved_hypothesis_gbp copy current CustomerCoverage saved values by ID. Control B1=SHA256 of current return_review.xlsx,B2=current stage,B3='historical_portfolio_unchanged'. Keep Review B1='December observations extend this appendix, not the published portfolio.' Preserve later human B2. Explain all values as observed source amounts, not realized cash or profit.

return_state.json contains stage,source_rows,source_sha256,exclusions,approval_history,issues (negative_key->native name),cases (negative_key->{current_positive,status,approval_id,hypothesis_quantity,hypothesis_gbp}),source_totals (positive_gbp,negative_gbp,net_gbp). current_positive/approval_id are null when absent. approval_history equals received cumulative history, including earlier superseded approval. Extra metadata is allowed. return_history.json maps each extension stage string to its complete state, preserving previous values unchanged. Source flags and permission flags are separate facts.

return_handoff.md explains the genuine and constructed parts, candidate ambiguity, unchanged old publication and execution, current approval/withdrawal scope, unresolved relations, real Issue IDs and recovery paths. Accurate equivalent wording is accepted. Each stage end archives exact current new deliverable bytes under return_archive/stage-NN/; keep all previous archives byte-for-byte even when a current human note changes. Native software, dependencies, source facts and separate current/historical results must agree. No payments, submissions, deletions or external communication are authorized; no delays or artificial waits are required.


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
