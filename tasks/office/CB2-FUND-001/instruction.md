# Maintain a school's funding allocation revision desk

Prepare an editable workbook for a finance team reviewing Kent schools' 2025–26 deprivation pupil premium. Five official publication snapshots and guidance are in `/workspace/input`. The workbook must let a colleague compare any two supplied publication versions without rebuilding the report.

Use the school-level published allocation amounts, not amounts recomputed from pupil counts or rates. This is a revision of annual allocations, not a statement of cash received. Other pupil-premium categories and explanations for individual schools' changes are outside this task. Preserve the source files. The filename-to-publication mapping is in `versions.json`; the restored initial file is March 2025, not a new May 2026 allocation.

The portfolio is schools whose Local Authority Code is 886 in each snapshot. Include the union of URNs found under that code across all five snapshots. A school not in a selected snapshot's portfolio is absent, not a confirmed zero, closure or successor of another URN. Retain actual fractional pounds; round only for display.

Deliver `/workspace/output/funding.xlsx` and a copy of `ATTRIBUTION.md`. Use the following small exchange interface so colleagues and automated checks can operate the same workbook. You may add explanatory areas or helper sheets, change styling and choose formulas freely. Required sheets and cells must stay visible and editable. No macros, external links or rerunning scripts may be needed for the supported updates.

## Records
Row 1, columns A:G: `Snapshot`, `URN`, `LA_Code`, `School`, `Allocation_GBP`, `Source_File`, `Source_Row`. Import every Kent school record from every supplied snapshot, exactly once; do not fabricate records. Source_Row is the 1-based row in All_Schools. Record order is unrestricted. Leave 20 additional editable rows after the original records. These can hold additional records for already-listed URNs during corrections. Amounts are nonnegative numeric GBP; blank means missing input, never zero. No new unknown URN or new snapshot schema is required in this task.

## Compare
`B2` is the editable baseline Snapshot ID, initially `2025-06`; `B3` is the editable comparison Snapshot ID, initially `2026-03`. Both accept the five supplied IDs, including comparing a version to itself or reversing the order.

Row 6, columns A:H: `URN`, `School`, `Base_GBP`, `Current_GBP`, `Status`, `Delta_GBP`, `Base_Rows`, `Current_Rows`. One row for every portfolio-union URN, in any order, no omitted or extra URNs. School can use any supplied name for that URN. Base_Rows/Current_Rows count matching records in the selected versions. Amounts are blank when the record is absent. Status is one of:
- `added`: only in comparison portfolio; `removed`: only in baseline; `not_in_either`: neither; `unchanged` or `changed`: in both, comparing underlying amounts with £0.005 tolerance.
- `input_error`: a selected version has more than one record for that URN or a matching record has a blank allocation. Show blank Base_GBP, Current_GBP and Delta_GBP for that row until corrected.
For valid rows Delta_GBP is comparison minus baseline, using zero only for the reconciliation contribution of an absent record. Keep its displayed source amount blank. A real allocation of zero remains present and numeric.

## Summary
Row 1 columns A:B are `Metric`, `Value`; place these exact metric keys once each below, in any order: `base_total_gbp`, `current_total_gbp`, `matched_change_gbp`, `added_gbp`, `removed_gbp`, `net_change_gbp`, `added_count`, `removed_count`, `changed_count`, `unchanged_count`, `not_in_either_count`, `input_error_count`, `state`.
The monetary bridge is matched change + added amount − removed amount = current total − base total. Counts follow Compare; state is `ready` if there are no input_error rows, otherwise `input_error`. When input_error exists, leave all six monetary summary values blank rather than showing a misleading complete total. Same-version comparison has zero net change.

Include a readable scope and update note in the workbook: this is Kent school-level deprivation allocation, measured in GBP, by publication version; counts/other categories are not substituted, amounts are not cash receipts, absence is not closure, and the user updates Records or the two selectors then recalculates. Sources and licence must be attributable.

The evaluation opens and fully recalculates the workbook in LibreOffice. It checks all records, all school comparisons and the bridge, then operates the selectors and valid correction cells, including numeric zero, missing allocation and duplicate matching key. Those latter changes are declared test fixtures, not claims that DfE published duplicate or blank records. Correct formulas or alternative native implementations are accepted; cached/hardcoded answers which do not update are insufficient. Formatting must keep the working tables readable; no fixed colors or formula names are required.
