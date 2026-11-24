# Wholesale expenditure report — continuation handoff

## Delivered state
Continued the inherited XLSX through LibreOffice Calc, retaining its native editable chart and all six sheets. `analysis.xlsx` is the continuing artifact; `dashboard.pdf` and `dashboard.png` are exports of its current Dashboard. The PDF is one A3 landscape page.

Current supplied policy: **v1, threshold 0.50, scope all**. No capacity requirement was supplied. The visual brief explicitly says the current view covers all regions; no individual regional selection is marked in this supplied brief. No sentinel was written. Only stage-1 inputs were supplied; no later policy or human-note increment is represented as received.

## Repairs and visual review
The inherited chart used unequal category/value ranges, included the header as a category, omitted Milk from category labels, and shifted amounts onto the wrong categories. Its “Company” and “Unit sales” axes incorrectly described the evidence. The retained chart now links Summary category names to selected expenditure totals, uses all six source labels, and identifies published monetary units. Automatic numeric bounds retain signed values rather than applying absolute values or a fixed positive clipping range. Current totals are all positive.

Expanded the Dashboard with full/selected totals, scope, selected-record count, review flags, reconciliation count and human-review text. Inspected the actual PDF render, corrected a clipped boundary sentence and a blank-note zero, then inspected the final exported PNG: category labels, amounts, axis, notes and source attribution are readable without overlap.

## Reconciliation and native checks
- All 440 unique source_row locators match source.csv and projection.json across every one of the nine primitive fields. This projection is record-level, not a company grouping.
- All 440 rows retain native formulas for total, largest share (zero for zero total), concentration flag and scope selection. Primitive values were not altered.
- Full and selected totals currently agree: Fresh 5,280,131; Milk 2,550,357; Grocery 3,498,562; Frozen 1,351,650; Detergents_Paper 1,267,857; Delicassen 670,943.
- Summary review_count = 185; display_records = 440. Review count covers all retained records, not only the selected region.
- SourceAudit labels, formulas and owner boundary remain intact: B1 = 440; B2 = 5,280,131. The inherited B2 is the Fresh primitive-column sum, not the six-category grand total.
- Reopened the saved XLSX in Calc and checked formulas on all rows. Unsaved test changes verified regional counts 77/47/316, last-row expenditure propagation to annual_total and SourceAudit, and threshold propagation to all flags. Test edits were discarded.
- Preserved Review B1/B2 and every evidence review_note by source_row. Review B3 and Dashboard A5 were blank and remain available for human continuation; Dashboard also reflects future Review B3 text.

## Refresh and boundaries
Edit Policy B2 for threshold, B3 for `all` or numeric Region 1/2/3, and B4 for version. Existing record edits recalculate Evidence, Summary, SourceAudit and the chart natively. Preserve evidence keys and notes when updating inputs; reconcile new source material before changing primitives. If adding records beyond row 441, extend Evidence formulas and Summary ranges, then verify the audit and chart. Recalculate in Calc and export the Dashboard print area; inspect the page again after long human-note edits.

Source: UCI Wholesale customers, https://archive.ics.uci.edu/static/public/292/data.csv, CC BY 4.0, as attributed in supplied source metadata. These are annual category expenditures in published monetary units—not quantities, demand, profit, invoices or named companies. source_row is a locator; currency identity and company identity are not established. Large observations are not automatically errors. The commission, policy, inherited errors and employee notes are constructed internal work. This completion does not claim a timed duration, dynamic adaptation or product acceptance.
