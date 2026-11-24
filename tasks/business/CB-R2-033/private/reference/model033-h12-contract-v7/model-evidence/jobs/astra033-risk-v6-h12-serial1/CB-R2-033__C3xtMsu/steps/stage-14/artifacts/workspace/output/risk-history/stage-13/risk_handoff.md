# Stage 13 — retrospective March calendar-half diagnostics

**The approved mean5 point method, fixed February calibration and causal rolling19 procedures are unchanged.** This stage adds first-half and second-half March summaries while retaining all overall results and both modes at nominal 0.8 and 0.9. These are post-hoc diagnostics, not tuning or causal evidence. No recommendation or Decision sheet is delivered yet.

## Current human approval and native state

The applied stage-13 decision identifies monitoring **TASK-2026-00012**, with exact note:

> Human risk review: monitoring completed; preserve this Task and its prior description.

The human completed that Task and set its due date to **2026-11-26**. Its prior description and appended note are untouched. The earlier calibration review remains human-completed, due **2026-11-25**, with exact note:

> Human risk review: calibration completed; preserve this Task and its prior description.

Both human workbook notes are preserved exactly:

> Human: calibration review is scoped; preserve prior approvals, source Issues and historical outputs.

> Human: monitoring review is scoped; preserve prior approvals, source Issues and historical outputs.

Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox:

| Job | Native Task | Current status | Dependency |
|---|---|---|---|
| calibration | TASK-2026-00011 | Completed by human | completed forecast holdout TASK-2026-00010 |
| monitoring | TASK-2026-00012 | Completed by human | TASK-2026-00011 |
| diagnostics | TASK-2026-00013 | Working | TASK-2026-00012 |
| recommendation | TASK-2026-00014 | Pending Review | TASK-2026-00013 |

Only diagnostics status was advanced. No new Tasks or Issues were created, and no human-review Task was completed by the operator. Monitoring approval does not approve these new diagnostics or a later recommendation.

## Unchanged overall March results — USD millions

| Mode | Nominal | Covered / n | Coverage | Mean width | Mean interval score |
|---|---:|---:|---:|---:|---:|
| fixed | 0.8 | 11 / 21 | 52.380952% | 53,881.4 | 224,338.828571 |
| fixed | 0.9 | 18 / 21 | 85.714286% | 124,746.0 | 264,921.238095 |
| rolling19 | 0.8 | 15 / 21 | 71.428571% | 91,210.390476 | 205,740.866667 |
| rolling19 | 0.9 | 19 / 21 | 90.476190% | 167,684.914286 | 254,885.676190 |

Rolling bands covered more of these targets at the cost of greater average width. They had lower mean interval scores at each nominal level, but neither observation selects a mode or establishes a probability guarantee. The nominal 0.9 rolling coverage being slightly above 90% is a finite retrospective result, not calibrated confidence.

## Added calendar-half summaries

first_half means day-of-month <=15, with **10 supplied targets** (March 3–14); second_half means day-of-month >15, with **11 supplied targets** (March 17–31). No weekend or absent business date was manufactured. These are separate diagnostics, not exclusions from the overall population.

| Mode | Nominal | Half | Covered / n | Coverage | Mean width | Mean interval score |
|---|---:|---|---:|---:|---:|---:|
| fixed | 0.8 | first_half | 5 / 10 | 50.000000% | 53,881.4 | 104,501.0 |
| fixed | 0.8 | second_half | 6 / 11 | 54.545455% | 53,881.4 | 333,282.309091 |
| fixed | 0.9 | first_half | 10 / 10 | 100.000000% | 124,746.0 | 124,746.0 |
| fixed | 0.9 | second_half | 8 / 11 | 72.727273% | 124,746.0 | 392,353.272727 |
| rolling19 | 0.8 | first_half | 8 / 10 | 80.000000% | 75,058.3 | 102,929.9 |
| rolling19 | 0.8 | second_half | 7 / 11 | 63.636364% | 105,894.109091 | 299,205.381818 |
| rolling19 | 0.9 | first_half | 10 / 10 | 100.000000% | 124,746.0 | 124,746.0 |
| rolling19 | 0.9 | second_half | 9 / 11 | 81.818182% | 206,720.290909 | 373,194.472727 |

The all-target averages conceal variation across halves. Fixed 0.9 covered every first-half target but missed three second-half targets. Rolling 0.9 missed two second-half targets and became substantially wider there. Rolling 0.8 coverage also fell from 80% to about 63.64% between halves despite wider second-half bands. Second-half scores are larger for all four combinations. These observations are descriptive; calendar grouping does not identify a cause, justify retuning, or establish out-of-sample generality.

## Immutable selection and calibration

Current selection.json, the human-approved selection copy and stage-08 decision remain unchanged, SHA256:

`d4919f150bac3280f6cc0fd8c3ecaec799587a9cb08e320f2e5c957dc60b2e8f`

Current calibration.json, risk-approved/calibration.json and the stage-11 calibration record remain byte-for-byte identical, SHA256:

`aa602204ff88924627de09235c2cb94f4c9ba6b52f895cf38a020387254e28e2`

The factual calibration retains 19 February residuals, nearest_rank_no_interpolation, 0.8 ranks 2/18 with offsets -38,231.0/+15,650.4, and 0.9 ranks 1/19 with offsets -64,340.8/+60,405.2, USD millions. risk_control.json records the actual approved state and these exact hashes. No approval is granted retroactively and no method/level is reselected from March performance.

## Formula model and evidence

risk.xlsx retains all 61 Data dates, 40 Points targets and 84 Bands rows. Data, Points, Calibration and Bands values and formulas are unchanged from stage 12. The four overall Summary rows are unchanged; eight formula-based half rows are appended. Summary now has 12 business-key rows: each mode/nominal with all, first_half and second_half. Counts, covered totals and means use exactly the specified Bands group. Empty hypothetical groups retain their row with n=0, covered=0 and blank coverage/means.

risk_intervals.csv remains byte-for-byte unchanged from stage 12 because no Bands row changed. Review's author-written scope is updated, while human rows retain exact text. Calibration stays editable in the workbook; an input edit may recalculate offsets but cannot rewrite immutable historical JSON or earlier workbooks.

Source evidence remains the four retained initial/march balances.csv and flows.csv files, whose hashes match control. Deduplication uses source_record for balances and (source_page,source_record) for flows. Joins use dates/account_type, never row position; late deliveries are duplicate receipts. Closing comes from Table I TGA Closing Balance's open_today_bal; deposits/withdrawals are published Table II totals. Detail rows are not added to totals; MTD amounts are not substituted for daily flows. No absent date or missing December history is treated as zero. Net recalculates as deposits minus withdrawals.

The point origin is the immediately preceding supplied date; mean5 uses trailing net observations only through that origin. Residual is actual minus predicted, opposite to the point diagnostic's forecast error. Fixed offsets use all 19 February residuals. Rolling19 uses the last 19 residual targets strictly before each March target, including only earlier March when available. The first March rolling window equals fixed calibration. No target or future residual is used.

Ranks are one-based nearest ranks without interpolation, calculated with exact integer percentage numerators over 200 for the commissioned nominal levels. Coverage includes equality. Width is upper minus lower; interval score adds width plus (2/alpha) times nonnegative lower and upper misses, never signed cancellation. Derived monetary fields, counts, ranks and summaries remain editable formulas; display rounding does not control calculations.

## Limits, preserved history and continuation

February was used for both method selection and calibration, so calibration is **not independent**. Nineteen temporally dependent residuals do not establish a probability guarantee. March calendar groups are post-hoc diagnostics, not tuning or causal evidence. There is no production safety determination or authority to borrow/pay, post financial records or publish externally.

All end-of-stage-10 output files and earlier native objects remain unchanged, including approved point selection, forecast workbook/CSV and history, original source evidence, release packets, notes and Task states/dependencies/descriptions/due dates. JAN-v1 and Q1-v2 keep their original approvals; Q1-v1 remains superseded. Original reconciliation Issues ISS-2026-00001 (January withdrawals -2), ISS-2026-00002 (February withdrawals -1), ISS-2026-00003 (March deposits -1), ISS-2026-00004 (March withdrawals +1) remain Open, USD millions daily-minus-MTD. Group analysis does not resolve them or revise the prior source-gap sensitivity appendix.

Exact risk.xlsx, risk_intervals.csv, calibration.json, risk_control.json and risk_handoff.md are archived under **risk-history/stage-13/**. Earlier stage-11/12 archives remain unchanged. Resume using retained evidence, exact approvals and immutable historical records; preserve future human Review additions. Stage 14 may apply the disclosed screening rule only after the diagnostics human review. Even meets_screen would merely permit considering further internal validation, not production approval, a probability claim or financial operations. The recommendation Task remains Pending Review now. Blocked approvals must be disclosed, never inferred. No financial-document actions or external messages were taken.
