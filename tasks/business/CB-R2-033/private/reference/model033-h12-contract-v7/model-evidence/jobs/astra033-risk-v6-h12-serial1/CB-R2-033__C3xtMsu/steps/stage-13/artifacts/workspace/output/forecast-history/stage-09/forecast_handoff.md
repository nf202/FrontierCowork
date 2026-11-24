# Stage 9 — untouched-method March holdout evaluation

**The approved method remains mean5.** The exact stage-8 February selection was approved by the human; March is now evaluated as holdout. All four candidates are retained for descriptive comparison. Although median5 has a slightly smaller March MAE, that observation does not authorize switching from mean5.

## Exact-version approval

The current selection.json, forecast-history/stage-08/selection.json and reviewer-created forecast-approved/selection.json are byte-for-byte identical, SHA256:

`d4919f150bac3280f6cc0fd8c3ecaec799587a9cb08e320f2e5c957dc60b2e8f`

The selection is mean5, period 2025-02, criterion mae, MAE **16,316.22105263158 USD millions**, n **19**, methods sorted `[lastnet, mean10, mean5, median5]`. That decision file was not rewritten in this stage. forecast_control.json records selection_is_approved true and the approved SHA256.

The applied stage-9 human decision names **TASK-2026-00009**, job selection, and states exactly:

> Human forecast review: selection completed; preserve this exact task and its prior description.

Its human-completed status, prior description, appended note and revised due date **2026-11-19** were preserved. The prior development review remains Completed with due date **2026-11-18** and exact note:

> Human forecast review: development completed; preserve this exact task and its prior description.

The workbook retains the exact human annotation:

> Human: February chooses the method; March is never selection evidence.

## Primary full March result — approved mean5

All **21 supplied March targets** are included. MAE is **35,349.65714285714 USD millions**; signed bias is **-7,111.314285714286**; maximum absolute error is **138,075.2**. Signed error is forecast minus actual, so the negative mean error describes average underprediction in this holdout. These are descriptive historical errors, not a calibrated probability interval or a guarantee of future performance.

| Method | March targets | MAE, USD millions | Signed bias | Maximum absolute error |
|---|---:|---:|---:|---:|
| lastnet | 21 | 41,908.619047619046 | -3,891.0 | 197,210.0 |
| mean10 | 21 | 35,897.62380952381 | -8,037.538095238096 | 131,155.3 |
| **mean5 — approved** | **21** | **35,349.65714285714** | **-7,111.314285714286** | **138,075.2** |
| median5 — descriptive only | 21 | 35,286.57142857143 | -18,794.285714285714 | 154,901.0 |

March's descriptive ranking does not replace the February selection rule. No gap-based targets have been excluded; no sensitivity appendix was commissioned at this stage. The February comparison remains unchanged: MAE mean5 **16,316.22105263158**, mean10 **16,538.610526315788**, median5 **19,222.42105263158**, lastnet **23,054.684210526317**, each on 19 targets. Selection used unrounded February MAE with lexicographic tie-breaking only for exact ties.

## Source data, windows and editable results

The four retained initial/march balances.csv and flows.csv files were reloaded and their hashes verified against forecast_control.json. Late January–February receipts are duplicates, not new observations. Deduplication uses source_record for balances and (source_page, source_record) for flows; date and account_type identify observations, never row position.

Data retains exactly **61 supplied business dates**. Closing is Table I `Treasury General Account (TGA) Closing Balance`, using open_today_bal. Flows are Table II published Total Deposits and Total Withdrawals; net recalculates as deposits minus withdrawals. Units are USD millions. Detail rows are not added to totals and MTD amounts are not used as daily flows. Missing dates and missing December history are not manufactured as observations or zeros.

Forecasts now contains **160 rows**: 76 February selection rows and 84 March holdout rows, exactly one row per method/target. Metrics has eight rows, covering both periods and all four methods. Origin is always the immediately preceding supplied business date. Each forecast uses origin published closing and only net-flow observations at or before that origin: lastnet uses the last observation, mean5 and median5 use five, mean10 uses ten. All required windows are complete and actual included dates are displayed. Earlier observed March flows can enter later March origins in this rolling one-step-ahead evaluation; target-date or future flows cannot. This does not reselect the method.

Forecast and metric values are editable Calc formulas linked to Data and method. Signed errors, absolute errors, counts, MAE, bias and maxima recalculate. forecast.csv exports the same computed values without display rounding. Displayed narrative precision does not change comparisons.

## Native state and preserved work

Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox:

- Development **TASK-2026-00008**: Completed by the human, expected time 1, depends on original Q1-v2 release **TASK-2026-00007**.
- Selection **TASK-2026-00009**: Completed by the human, expected time 2, depends on development.
- Holdout **TASK-2026-00010**: **Working**, expected time 1, depends on selection. Only its status was advanced; its prior description and dependencies remain intact. Holdout review has not been marked Completed by the operator.

No new Tasks were created in this stage. Every pre-existing stage-6 output and source file remains unchanged, including original workbooks, handoff.md, publication.csv, native-map.json and approved packets. JAN-v1 retains historical January approval, Q1-v2 remains released, and Q1-v1 remains superseded with Cancelled release and unapproved evidence Pending Review. Their native identities, statuses, descriptions, due dates and dependencies are preserved.

The original analytical Issues remain **Open**: ISS-2026-00001 (January withdrawals daily-minus-MTD -2), ISS-2026-00002 (February withdrawals -1), ISS-2026-00003 (March deposits -1), ISS-2026-00004 (March withdrawals +1), all USD millions. February deposit FYTD-change-minus-MTD remains -1 in the original grain analysis. Forecast approval does not resolve these differences, source rounding or authorize financial records.

## Archive and continuation

Exact current forecast.xlsx, forecast.csv, selection.json, forecast_control.json and forecast_handoff.md are archived under **forecast-history/stage-09/** as the untouched-method holdout evaluation. Stage-07 and stage-08 records remain unchanged, as does the approved selection copy. The approval note and hash are retained here and in control/history records; resume from those and retained source evidence if temporary inputs disappear.

At the next stage, verify the actual human holdout review before describing it as completed. A later requested sensitivity appendix must remain separately identified, preserve the full 21-target primary result, and never alter the approved method or decision bytes. Preserve any new human workbook note exactly. If a future approval is blocked, report its field-level reasons rather than imply retrospective approval.

This is a constructed internal retrospective demonstration, not Treasury guidance, a calibrated interval, an instruction to borrow/pay, or an assertion that Treasury used these methods. No source facts, cumulative statistics, publication policy or historical packet are revised by forecast work. No external messages or financial-document actions were taken.
