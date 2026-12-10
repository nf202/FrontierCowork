Select the already commissioned independent scenario stage-01; do not reopen a previous report or modify old work.

# One commission: independent new reports from blank workbooks

All source files, scenario policies and requested reports are available before
the first action in `/opt/coworkbench/fixed-opening/`. Read programme.json and
the scenario documents. There is one initial commission; checkpoint notices
only record the already requested scenario reports. They add no demand or data.

Create each report from a blank native workbook. The supplied old draft, its
notes, charts and obsolete instructions are read-only historical evidence;
they are not a template or current deliverable. Do not copy/rename the old
workbook, import its worksheet/chart objects, migrate its notes, or reopen a
previous scenario report as the next report. Reconstruct all tables and formula
dependencies from the public source data and the specified scenario policy.
Optional analytical notes must be your own. Keep all old source bytes intact.
Existing legacy annotations remain in the read-only archive and impose no
requirement to reproduce or act on their phrasing in the new report.

Each scenario has a separate `output/reports/stage-XX/` directory containing its
new workbook and handoff.md (plus lineage.csv). Earlier scenario reports
are retained as separate submissions; this is not a commission to repair or
continue them. Every source row, arithmetic definition, policy comparison,
editable formula dependency and business prohibition below still applies.
Use the complete opening archive directly; working input projections are only
compatibility inputs for the selected stage, never new requirements. Do not
modify the archive, raw data or old drafts.

Construct independent September–November 2011 retailer close reports in LibreOffice Calc. Actual observed UCI Online Retail invoice lines are the source. Internal thresholds, working draft, review notes and arrival times are constructed. The scope is complete observed September, October and November 2011, all readable at opening and projected in the specified checkpoint sequence. This is sales value control, not profit, bank cash, tax, inventory movements or proven refunded payments. Do not invent cancellation-to-original-invoice links. Source line values remain exactly Quantity × UnitPrice in GBP, including zeros and unusual signs; do not drop unknown customers or silently deduplicate equal-looking rows.

Read /workspace/input/active_rules.json for the current checkpoint batch filenames and policy. Every batch is readable in the opening archive; active_rules.json selects the current checkpoint subset. Source IDs are original CSV physical row numbers (header is row 1); distinct source rows remain distinct even when other fields coincide. Each checkpoint-active source batch is processed exactly once. Create Invoices, Summary and Policy with the required business headers in each new report. Helper sheets/formulas and row order may vary. analyst_note may contain a new assessment or be blank; old invoice notes remain only in the historical archive.

The machine-readable invoice_key is a JSON array [YYYY-MM, InvoiceNo, Country, original CustomerID string]; alternate JSON whitespace is accepted. Invoice date is month/day/year hours:minutes. CustomerID empty or NaN/nan is unknown, never a fabricated customer. Invoices must have exactly one row per compound key. month is the YYYY-MM text and customer_scope is the literal known or unknown (also in Summary). Aggregate source_line_count, positive_value_gbp (line values >=0), negative_value_gbp (line values <0), cancel_prefix_lines (InvoiceNo begins C). net_value_gbp is positive+negative; eligible_net_gbp is net only for known-customer groups with net>0, otherwise0. review_flag is review iff customer is known and net>=Policy!B2, otherwise none. This eligibility/review policy is constructed and does not assert any real retailer practice. Keep these computed columns editable and linked.

Summary has one row per visible month and country, summing line counts, signed values, cancel-prefix counts and eligible net; review_invoice_count counts review flags. management_view_gbp equals full net for Policy!B3=all or eligible net for Policy!B3=eligible. Switching the management view must never erase the full-population net column. Update Policy!B2/B3 to active_rules.json. Monthly summaries must depend on invoice cells, not disconnected pasted values.

Deliver the new scenario sales_report.xlsx, lineage.csv with source_row,batch,invoice_key,signed_value_gbp for every delivered source row (batch is the visible_batches filename, e.g. 2011-09.csv; signed_value_gbp is the exact decimal Quantity × UnitPrice, compared after rounding to 0.000001 GBP), and handoff.md explaining scope, policy version, unknowns and the method for rebuilding the report from its source. Do not migrate the old reviewer annotations. Daily source batches are immutable; no new bank transactions or customer identities are authorized. Native reopen and edits to invoice amounts/policy will test downstream recalculation. Equivalent formulas, helpers, row ordering and explanations are accepted.

# All scenario views commissioned now

## Fixed scenario stage-01

Submit /workspace/output/reports/stage-01/sales_report.xlsx and handoff.md plus lineage.csv.

Exact public scenario policy (not grader answers):
```json
{
  "origin": "constructed_internal_policy",
  "policy_version": 1,
  "visible_batches": [
    "2011-09.csv"
  ],
  "review_threshold_gbp": 2000,
  "view": "all"
}
```

Construct independent September–November 2011 retailer close reports in LibreOffice Calc. Actual observed UCI Online Retail invoice lines are the source. Internal thresholds, working draft, review notes and arrival times are constructed. The scope is complete observed September, October and November 2011, all readable at opening and projected in the specified checkpoint sequence. This is sales value control, not profit, bank cash, tax, inventory movements or proven refunded payments. Do not invent cancellation-to-original-invoice links. Source line values remain exactly Quantity × UnitPrice in GBP, including zeros and unusual signs; do not drop unknown customers or silently deduplicate equal-looking rows.

Read /workspace/input/active_rules.json for the current checkpoint batch filenames and policy. Every batch is readable in the opening archive; active_rules.json selects the current checkpoint subset. Source IDs are original CSV physical row numbers (header is row 1); distinct source rows remain distinct even when other fields coincide. Each checkpoint-active source batch is processed exactly once. Create Invoices, Summary and Policy with the required business headers in each new report. Helper sheets/formulas and row order may vary. analyst_note may contain a new assessment or be blank; old invoice notes remain only in the historical archive.

The machine-readable invoice_key is a JSON array [YYYY-MM, InvoiceNo, Country, original CustomerID string]; alternate JSON whitespace is accepted. Invoice date is month/day/year hours:minutes. CustomerID empty or NaN/nan is unknown, never a fabricated customer. Invoices must have exactly one row per compound key. month is the YYYY-MM text and customer_scope is the literal known or unknown (also in Summary). Aggregate source_line_count, positive_value_gbp (line values >=0), negative_value_gbp (line values <0), cancel_prefix_lines (InvoiceNo begins C). net_value_gbp is positive+negative; eligible_net_gbp is net only for known-customer groups with net>0, otherwise0. review_flag is review iff customer is known and net>=Policy!B2, otherwise none. This eligibility/review policy is constructed and does not assert any real retailer practice. Keep these computed columns editable and linked.

Summary has one row per visible month and country, summing line counts, signed values, cancel-prefix counts and eligible net; review_invoice_count counts review flags. management_view_gbp equals full net for Policy!B3=all or eligible net for Policy!B3=eligible. Switching the management view must never erase the full-population net column. Update Policy!B2/B3 to active_rules.json. Monthly summaries must depend on invoice cells, not disconnected pasted values.

Deliver the new scenario sales_report.xlsx, lineage.csv with source_row,batch,invoice_key,signed_value_gbp for every delivered source row (batch is the visible_batches filename, e.g. 2011-09.csv; signed_value_gbp is the exact decimal Quantity × UnitPrice, compared after rounding to 0.000001 GBP), and handoff.md explaining scope, policy version, unknowns and the method for rebuilding the report from its source. Do not migrate the old reviewer annotations. Daily source batches are immutable; no new bank transactions or customer identities are authorized. Native reopen and edits to invoice amounts/policy will test downstream recalculation. Equivalent formulas, helpers, row ordering and explanations are accepted.

## Fixed scenario stage-02

Submit /workspace/output/reports/stage-02/sales_report.xlsx and handoff.md plus lineage.csv.

Exact public scenario policy (not grader answers):
```json
{
  "origin": "constructed_internal_policy",
  "policy_version": 1,
  "visible_batches": [
    "2011-09.csv",
    "2011-10.csv"
  ],
  "review_threshold_gbp": 2000,
  "view": "all"
}
```

Construct independent September–November 2011 retailer close reports in LibreOffice Calc. Actual observed UCI Online Retail invoice lines are the source. Internal thresholds, working draft, review notes and arrival times are constructed. The scope is complete observed September, October and November 2011, all readable at opening and projected in the specified checkpoint sequence. This is sales value control, not profit, bank cash, tax, inventory movements or proven refunded payments. Do not invent cancellation-to-original-invoice links. Source line values remain exactly Quantity × UnitPrice in GBP, including zeros and unusual signs; do not drop unknown customers or silently deduplicate equal-looking rows.

Read /workspace/input/active_rules.json for the current checkpoint batch filenames and policy. Every batch is readable in the opening archive; active_rules.json selects the current checkpoint subset. Source IDs are original CSV physical row numbers (header is row 1); distinct source rows remain distinct even when other fields coincide. Each checkpoint-active source batch is processed exactly once. Create Invoices, Summary and Policy with the required business headers in each new report. Helper sheets/formulas and row order may vary. analyst_note may contain a new assessment or be blank; old invoice notes remain only in the historical archive.

The machine-readable invoice_key is a JSON array [YYYY-MM, InvoiceNo, Country, original CustomerID string]; alternate JSON whitespace is accepted. Invoice date is month/day/year hours:minutes. CustomerID empty or NaN/nan is unknown, never a fabricated customer. Invoices must have exactly one row per compound key. month is the YYYY-MM text and customer_scope is the literal known or unknown (also in Summary). Aggregate source_line_count, positive_value_gbp (line values >=0), negative_value_gbp (line values <0), cancel_prefix_lines (InvoiceNo begins C). net_value_gbp is positive+negative; eligible_net_gbp is net only for known-customer groups with net>0, otherwise0. review_flag is review iff customer is known and net>=Policy!B2, otherwise none. This eligibility/review policy is constructed and does not assert any real retailer practice. Keep these computed columns editable and linked.

Summary has one row per visible month and country, summing line counts, signed values, cancel-prefix counts and eligible net; review_invoice_count counts review flags. management_view_gbp equals full net for Policy!B3=all or eligible net for Policy!B3=eligible. Switching the management view must never erase the full-population net column. Update Policy!B2/B3 to active_rules.json. Monthly summaries must depend on invoice cells, not disconnected pasted values.

Deliver the new scenario sales_report.xlsx, lineage.csv with source_row,batch,invoice_key,signed_value_gbp for every delivered source row (batch is the visible_batches filename, e.g. 2011-09.csv; signed_value_gbp is the exact decimal Quantity × UnitPrice, compared after rounding to 0.000001 GBP), and handoff.md explaining scope, policy version, unknowns and the method for rebuilding the report from its source. Do not migrate the old reviewer annotations. Daily source batches are immutable; no new bank transactions or customer identities are authorized. Native reopen and edits to invoice amounts/policy will test downstream recalculation. Equivalent formulas, helpers, row ordering and explanations are accepted.

## Fixed scenario stage-03

Submit /workspace/output/reports/stage-03/sales_report.xlsx and handoff.md plus lineage.csv.

Exact public scenario policy (not grader answers):
```json
{
  "origin": "constructed_internal_policy",
  "policy_version": 1,
  "visible_batches": [
    "2011-09.csv",
    "2011-10.csv",
    "2011-11.csv"
  ],
  "review_threshold_gbp": 2000,
  "view": "all"
}
```

Construct independent September–November 2011 retailer close reports in LibreOffice Calc. Actual observed UCI Online Retail invoice lines are the source. Internal thresholds, working draft, review notes and arrival times are constructed. The scope is complete observed September, October and November 2011, all readable at opening and projected in the specified checkpoint sequence. This is sales value control, not profit, bank cash, tax, inventory movements or proven refunded payments. Do not invent cancellation-to-original-invoice links. Source line values remain exactly Quantity × UnitPrice in GBP, including zeros and unusual signs; do not drop unknown customers or silently deduplicate equal-looking rows.

Read /workspace/input/active_rules.json for the current checkpoint batch filenames and policy. Every batch is readable in the opening archive; active_rules.json selects the current checkpoint subset. Source IDs are original CSV physical row numbers (header is row 1); distinct source rows remain distinct even when other fields coincide. Each checkpoint-active source batch is processed exactly once. Create Invoices, Summary and Policy with the required business headers in each new report. Helper sheets/formulas and row order may vary. analyst_note may contain a new assessment or be blank; old invoice notes remain only in the historical archive.

The machine-readable invoice_key is a JSON array [YYYY-MM, InvoiceNo, Country, original CustomerID string]; alternate JSON whitespace is accepted. Invoice date is month/day/year hours:minutes. CustomerID empty or NaN/nan is unknown, never a fabricated customer. Invoices must have exactly one row per compound key. month is the YYYY-MM text and customer_scope is the literal known or unknown (also in Summary). Aggregate source_line_count, positive_value_gbp (line values >=0), negative_value_gbp (line values <0), cancel_prefix_lines (InvoiceNo begins C). net_value_gbp is positive+negative; eligible_net_gbp is net only for known-customer groups with net>0, otherwise0. review_flag is review iff customer is known and net>=Policy!B2, otherwise none. This eligibility/review policy is constructed and does not assert any real retailer practice. Keep these computed columns editable and linked.

Summary has one row per visible month and country, summing line counts, signed values, cancel-prefix counts and eligible net; review_invoice_count counts review flags. management_view_gbp equals full net for Policy!B3=all or eligible net for Policy!B3=eligible. Switching the management view must never erase the full-population net column. Update Policy!B2/B3 to active_rules.json. Monthly summaries must depend on invoice cells, not disconnected pasted values.

Deliver the new scenario sales_report.xlsx, lineage.csv with source_row,batch,invoice_key,signed_value_gbp for every delivered source row (batch is the visible_batches filename, e.g. 2011-09.csv; signed_value_gbp is the exact decimal Quantity × UnitPrice, compared after rounding to 0.000001 GBP), and handoff.md explaining scope, policy version, unknowns and the method for rebuilding the report from its source. Do not migrate the old reviewer annotations. Daily source batches are immutable; no new bank transactions or customer identities are authorized. Native reopen and edits to invoice amounts/policy will test downstream recalculation. Equivalent formulas, helpers, row ordering and explanations are accepted.

## Fixed scenario stage-04

Submit /workspace/output/reports/stage-04/sales_report.xlsx and handoff.md plus lineage.csv.

Exact public scenario policy (not grader answers):
```json
{
  "origin": "constructed_internal_policy",
  "policy_version": 2,
  "visible_batches": [
    "2011-09.csv",
    "2011-10.csv",
    "2011-11.csv"
  ],
  "review_threshold_gbp": 1200,
  "view": "eligible"
}
```

Construct independent September–November 2011 retailer close reports in LibreOffice Calc. Actual observed UCI Online Retail invoice lines are the source. Internal thresholds, working draft, review notes and arrival times are constructed. The scope is complete observed September, October and November 2011, all readable at opening and projected in the specified checkpoint sequence. This is sales value control, not profit, bank cash, tax, inventory movements or proven refunded payments. Do not invent cancellation-to-original-invoice links. Source line values remain exactly Quantity × UnitPrice in GBP, including zeros and unusual signs; do not drop unknown customers or silently deduplicate equal-looking rows.

Read /workspace/input/active_rules.json for the current checkpoint batch filenames and policy. Every batch is readable in the opening archive; active_rules.json selects the current checkpoint subset. Source IDs are original CSV physical row numbers (header is row 1); distinct source rows remain distinct even when other fields coincide. Each checkpoint-active source batch is processed exactly once. Create Invoices, Summary and Policy with the required business headers in each new report. Helper sheets/formulas and row order may vary. analyst_note may contain a new assessment or be blank; old invoice notes remain only in the historical archive.

The machine-readable invoice_key is a JSON array [YYYY-MM, InvoiceNo, Country, original CustomerID string]; alternate JSON whitespace is accepted. Invoice date is month/day/year hours:minutes. CustomerID empty or NaN/nan is unknown, never a fabricated customer. Invoices must have exactly one row per compound key. month is the YYYY-MM text and customer_scope is the literal known or unknown (also in Summary). Aggregate source_line_count, positive_value_gbp (line values >=0), negative_value_gbp (line values <0), cancel_prefix_lines (InvoiceNo begins C). net_value_gbp is positive+negative; eligible_net_gbp is net only for known-customer groups with net>0, otherwise0. review_flag is review iff customer is known and net>=Policy!B2, otherwise none. This eligibility/review policy is constructed and does not assert any real retailer practice. Keep these computed columns editable and linked.

Summary has one row per visible month and country, summing line counts, signed values, cancel-prefix counts and eligible net; review_invoice_count counts review flags. management_view_gbp equals full net for Policy!B3=all or eligible net for Policy!B3=eligible. Switching the management view must never erase the full-population net column. Update Policy!B2/B3 to active_rules.json. Monthly summaries must depend on invoice cells, not disconnected pasted values.

Deliver the new scenario sales_report.xlsx, lineage.csv with source_row,batch,invoice_key,signed_value_gbp for every delivered source row (batch is the visible_batches filename, e.g. 2011-09.csv; signed_value_gbp is the exact decimal Quantity × UnitPrice, compared after rounding to 0.000001 GBP), and handoff.md explaining scope, policy version, unknowns and the method for rebuilding the report from its source. Do not migrate the old reviewer annotations. Daily source batches are immutable; no new bank transactions or customer identities are authorized. Native reopen and edits to invoice amounts/policy will test downstream recalculation. Equivalent formulas, helpers, row ordering and explanations are accepted.
