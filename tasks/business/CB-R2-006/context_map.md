# Context map

Real UCI row -> signed native ledger -> account exposure/work estimate -> approved finite portfolio -> native analysis/QA dependencies -> execution receipt consumes resources -> new source revision supersedes only unexecuted work -> nonauthoritative funding scenarios -> partial release and final resource plan. Commission,resources,receipts,notes,roles and native objects are constructed; no real retailer payment/refund is claimed.
Separate source-relation audit preserves published portfolio. Exact internal choice overrides earliest default; real December additions extend onlynew audit; withdrawal preserves historical choice pending explicit replacement, even when amounts coincide.

## Genuine invoice identity input replacement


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
