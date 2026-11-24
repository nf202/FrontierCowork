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

## Phase 2 continuation — current state (supersedes phase-1 policy above)
Read the persistent contract and newly delivered visual brief. The delivered PNG is identical to the previous brief: it states “Current selected view covers all regions,” and highlights the unit axis and category-to-value mapping. No individual region is marked. Retained **all** scope, consistent with the supplied stage-2 policy; updated Policy B2 to **0.65** and B4 to **v2**. The current results are **76 concentration flags and 440 selected records**. All six full and selected category totals remain unchanged.

Continued output/analysis.xlsx, including the human changes, rather than returning to the inherited input workbook. Preserved Review B1/B2, the new Review B3 handoff (“Human handoff: keep the prior work and verify only affected downstream resources.”), Dashboard A5 reviewer instruction, and the human-owner decision for source_row 2. Every other evidence review_note was retained by key. The prior handoff narrative above is retained as phase history.

Reverified all 440 unique keys and nine primitive fields against both projection and source; checked native formulas and recalculated totals, shares and flags for every row. SourceAudit still yields 440 and 5,280,131 with its original owner boundary. Retained the native chart and verified its six-category selected-total bindings and monetary-unit axis. No source value or unrelated sheet was rewritten.

Refreshed dashboard.pdf and dashboard.png from the current Dashboard and visually inspected the actual exported page. The one-page A3 landscape export displays the v2 threshold, correct category mapping, complete source labels and both human Dashboard notes without overlap or clipping. All source totals are positive; the chart retains automatic signed numeric bounds. No stage-3 inputs have yet been supplied in this continuation.

## Phase 3 — final policy and marked scope (current state)
The new visual brief circles **Region 2, 47 observations**, and instructs retaining full totals. Resolved `read_visual_brief` to the actual numeric source Region value **2** in Policy B3; the sentinel is not stored. Policy B2 remains **0.65** and B4 is now **v3**. Dashboard explicitly identifies Region 2; its chart continues to use selected-category amounts. The 76 concentration flags cover all 440 retained records, now explicitly labelled “Flags (all records)” on the Dashboard.

| Source category | Full amount, unchanged | Region 2 amount |
|---|---:|---:|
| Fresh | 5,280,131 | 464,721 |
| Milk | 2,550,357 | 239,144 |
| Grocery | 3,498,562 | 433,274 |
| Frozen | 1,351,650 | 190,132 |
| Detergents_Paper | 1,267,857 | 173,311 |
| Delicassen | 670,943 | 54,506 |

Verified all primitive fields and unique keys against the current source.csv and projection.json, all 440 native calculation/selection formulas, and each selected total against raw Region 2 observations. Summary display_records is 47. SourceAudit remains 440 retained rows and 5,280,131 for its inherited Fresh-column primitive audit; labels and owner boundary are unchanged.

The highlighted chart problems remain corrected: six category labels map to the corresponding selected values, the axes identify source category and published monetary units, and automatic numeric bounds accommodate the current view without clipping. The current Region 2 chart maximum is 500,000; the largest bar is Fresh at 464,721. No absolute-value transformation or invented currency/company identity is used.

Preserved all Evidence notes by key, including the human-owner decision at source_row 2; Review B1/B2/B3 and Dashboard A5 remain verbatim. Continued the existing output workbook and appended this handoff rather than rewriting previous history. The previous all-region policy statements above are historical, superseded by this section.

Re-exported the current Dashboard to one A3 landscape PDF page and PNG, and visually inspected the rendered page for category labels, monetary axis ticks, full/selected totals, Region 2 identity and human notes. No clipping or overlapping labels remained. The workbook retains its editable native chart and formulas for future policy/scope changes. This completes the disclosed scheduled phases, without claiming dynamic adaptation or timed/product acceptance.
