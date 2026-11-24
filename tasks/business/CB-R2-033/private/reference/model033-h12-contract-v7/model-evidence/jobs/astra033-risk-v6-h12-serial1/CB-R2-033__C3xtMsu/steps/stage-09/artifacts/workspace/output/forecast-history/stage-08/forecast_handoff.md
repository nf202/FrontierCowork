# Stage 8 — frozen February method decision, awaiting approval

**Frozen selection: mean5.** This is the final stage-8 decision across the full commissioned method set, selected only from February errors. It is not yet human-approved. March is reserved for holdout and was not evaluated or used to choose. This diagnostic is separate from the completed Treasury analytical publication; none of its official source facts, approved packets or prior release rules is revised.

## Full February comparison — USD millions

| Method | Targets | MAE | Signed bias | Maximum absolute error |
|---|---:|---:|---:|---:|
| lastnet | 19 | 23,054.684210526317 | -2,905.947368421053 | 76,762.0 |
| mean10 | 19 | 16,538.610526315788 | +9,675.989473684210 | 71,476.8 |
| **mean5** | **19** | **16,316.221052631580** | **+3,158.873684210526** | **64,340.8** |
| median5 | 19 | 19,222.421052631580 | +8,902.0 | 69,107.0 |

The selection criterion is minimum February MAE, then lexicographically smallest method ID on an exact tie. Comparisons use unrounded errors; displayed precision is not the comparison rule. Adding median5 and lastnet does not change the winner from the provisional stage-7 decision. selection.json freezes the exact current decision fields, including sorted method IDs `[lastnet, mean10, mean5, median5]`, selection_period `2025-02`, criterion `mae`, and selection_n **19**.

## Human development review and native state

The applied stage-8 development approval names **TASK-2026-00008** and states exactly:

> Human forecast review: development completed; preserve this exact task and its prior description.

Its human-completed status, prior description, appended note and revised due date **2026-11-18** were preserved. The workbook's exact human note is retained in Review:

> Human: February chooses the method; March is never selection evidence.

Current Tasks in Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox:

- Development **TASK-2026-00008**: **Completed by the human**, expected time 1, depends on original Q1-v2 release **TASK-2026-00007**.
- Selection **TASK-2026-00009**: **Working**, expected time 2, depends on development. Only status was advanced; description and other protected fields remain intact.
- Holdout **TASK-2026-00010**: **Pending Review**, expected time 1, depends on selection. No holdout work has been commissioned yet.

No additional Tasks or financial documents were created. No review Task was completed by the operator. Development approval is not selection approval. forecast_control.json therefore has selection_is_approved **false** and selection_approval_sha256 **null**. No exact-version approved selection file was invented.

## Source population and workbook method

The four exact retained initial/march balances.csv and flows.csv files remain the basis; their SHA256 values are recorded in forecast_control.json. Source facts were reloaded and deduplicated by source_record for balances and (source_page, source_record) for flows. Joins use date and account_type, not file row positions. Late January–February receipts are duplicates, not new observations; March remains retained.

Data contains exactly **61 supplied business dates** with Table I reported TGA closing from open_today_bal and Table II published Total Deposits/Total Withdrawals. Net recalculates as deposits minus withdrawals. Detail rows are never added to total rows, MTD amounts are never substituted, missing dates are never invented, and missing December history is not treated as zero.

Forecasts contains exactly **76 selection rows** (19 February targets × 4 commissioned methods). For each target, the origin is its immediately preceding supplied business date. Forecast closing is origin reported closing plus trailing forecast net: last observation for lastnet, five-observation mean for mean5, ten-observation mean for mean10, and five-observation median for median5. Full windows end at origin; window dates are actual included source dates. No target-date or later flow is used. January supplies history. March rows are retained in Data only; there are no March Forecasts or Metrics rows.

All numerical forecasts and metrics are editable Calc formulas linked to Data and method. Signed error equals predicted minus actual closing, retaining bias sign. Metrics derive n, MAE, bias and maximum absolute error from Forecasts. forecast.csv exports the same values without display rounding. Review retains the exact human note while updating the author-written scope and decision notes.

## Frozen record and resumption

The exact five current diagnostic files are archived under **forecast-history/stage-08/**. Stage-07 files remain unchanged. Both are development records; stage-08 selection.json is the frozen decision awaiting review, not a retrospectively approved result.

At stage 9, inspect input/forecast_approval.json and the real selection Task. If approved, the human copies this exact stage-8 selection.json to output/forecast-approved/selection.json. Preserve that approved copy and keep current selection.json byte-for-byte identical thereafter. Verify its hash before evaluating commissioned March targets. March performance cannot change the method. If approval is blocked, report its field-level reasons; corrected work is not retrospectively approved. Human notes and native descriptions/due dates must survive subsequent work.

Use stored evidence and decision archives to resume even if temporary inputs are removed. Any later sensitivity appendix is a separate descriptive analysis, not a replacement for the full holdout and not a new method-selection exercise.

## Preserved releases, unresolved Issues and limitations

All stage-6 outputs remain unchanged: source evidence, original workbooks, publication.csv, native-map.json, handoff.md, packets and approved records. JAN-v1 retains its historical January approval; Q1-v2 remains released; Q1-v1 remains superseded, with its release Cancelled and evidence Pending Review. All original native identities, descriptions, due dates, statuses and dependencies were preserved.

The same four Issues remain **Open**: ISS-2026-00001 (January withdrawals daily-minus-MTD -2), ISS-2026-00002 (February withdrawals -1), ISS-2026-00003 (March deposits -1), and ISS-2026-00004 (March withdrawals +1), all USD millions. February deposit FYTD-change-minus-MTD remains -1 in the original grain analysis. Diagnostic review does not resolve these analytical differences, source rounding or authorize financial records.

This is a constructed historical demonstration, not Treasury guidance, a calibrated probability interval, an instruction to borrow/pay, or an assertion that Treasury used these methods. Historical MAE is descriptive, not promised future accuracy. No external messages or financial-document actions were taken.
