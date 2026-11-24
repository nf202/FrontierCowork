# Stage 12 — causal rolling19 monitoring after calibration approval

**Approved point method: mean5, unchanged.** Fixed calibration is now human-approved. Causal rolling19 intervals have been added alongside, not in place of, the original fixed March analysis. Monitoring is Working; no calendar-half summary, recommendation or later approval is delivered at this stage.

## Exact approval and immutable records

The applied stage-12 decision identifies job calibration and native Task **TASK-2026-00011**, with exact note:

> Human risk review: calibration completed; preserve this Task and its prior description.

The human completed this Task and revised its due date to **2026-11-25**. Its original description and appended note were preserved without editing. The workbook's human Review text remains exactly:

> Human: calibration review is scoped; preserve prior approvals, source Issues and historical outputs.

Current calibration.json, risk-approved/calibration.json and risk-history/stage-11/calibration.json have identical bytes, SHA256:

`aa602204ff88924627de09235c2cb94f4c9ba6b52f895cf38a020387254e28e2`

Current risk_control.json records calibration_approved true and that hash. Neither approved nor current calibration JSON was rewritten. It remains the fixed historical February factual record: n 19, nearest_rank_no_interpolation; nominal 0.8 ranks 2/18, offsets **-38,231.0 / +15,650.4**; nominal 0.9 ranks 1/19, offsets **-64,340.8 / +60,405.2**, USD millions.

The exact approved point-method selection also remains unchanged, SHA256:

`d4919f150bac3280f6cc0fd8c3ecaec799587a9cb08e320f2e5c957dc60b2e8f`

This is the prior February-selected mean5, not a method chosen using March results. No missing earlier approval has been supplied retroactively.

## Observed March coverage and width tradeoffs — USD millions

| Mode | Nominal | Covered / n | Coverage | Mean width | Mean interval score |
|---|---:|---:|---:|---:|---:|
| fixed | 0.8 | 11 / 21 | 52.380952% | 53,881.4 | 224,338.8285714285 |
| fixed | 0.9 | 18 / 21 | 85.714286% | 124,746.0 | 264,921.2380952381 |
| rolling19 | 0.8 | 15 / 21 | 71.428571% | 91,210.39047619051 | 205,740.86666666667 |
| rolling19 | 0.9 | 19 / 21 | 90.476190% | 167,684.91428571433 | 254,885.67619047617 |

Fixed results are unchanged from stage 11. At each level, rolling19 produced wider bands, more covered targets and a lower mean interval score on these 21 dates. The 0.9 rolling fraction slightly exceeds its nominal label, but this finite observed outcome does not demonstrate a calibrated probability guarantee. The 0.8 rolling fraction is below its nominal label. No mode, level or point method is reselected from March. Scores use different miss penalties by nominal level, so coverage or score alone should not be read as a general endorsement.

## Causal windows and formulas

Residual is **actual minus predicted**, opposite to the original point forecast error. All fixed bands use the 19 February residual targets **2025-02-03 through 2025-02-28**. Each rolling19 window uses the most recent 19 residual observations **strictly before its March target**. It may incorporate earlier March residuals as they become observed, but never its own residual or a future residual. The first March target, **2025-03-03**, has the identical residual window and interval endpoints under fixed and rolling19. Later rolling windows advance by supplied business observations, not calendar days.

Every interval uses one-based nearest ranks CEILING(n*alpha/2) and CEILING(n*(1-alpha/2)), alpha=1-nominal, without interpolation. Rank formulas use exact integer percentage numerators divided by 200 for the commissioned levels; they do not rely on a rounded floating-point alpha at integer boundaries. Bounds add offsets to the current approved-method point prediction. Coverage includes equality; width is upper minus lower. Interval score is width plus (2/alpha) times MAX(lower-actual,0)+MAX(actual-upper,0), so opposite-signed misses cannot cancel.

risk.xlsx retains exactly 61 Data dates and 40 Points targets (19 February calibration, 21 March diagnostic). All Data, Points and Calibration values/formulas are unchanged from stage 11. Bands now has **84** rows: 42 original fixed rows plus 42 rolling19 rows, one per mode/level/March date. Fixed Bands rows are unchanged. Computed window dates, counts, ranks, offsets, predictions, bounds, coverage, widths, scores and calendar labels are editable formulas linked to Points/Data. Calibration remains editable despite its historical approved JSON being immutable.

Summary has four all-group rows. Counts, coverage and means derive from the correct Bands population; empty hypothetical groups retain zero n/covered with blank coverage and means. Calendar labels are metadata only at this stage: first_half when day<=15, otherwise second_half. Group summaries are reserved for stage 13. No Decision sheet or recommendation is delivered yet.

risk_intervals.csv exports all 84 Bands rows, keeping the original fixed rows unchanged and adding rolling observations. Display precision does not drive comparisons. Workbook edits to a supplied closing/deposit/withdrawal propagate through net, point residuals, calibration and applicable rolling windows; hypothetical recalculation must not rewrite approved JSON or historical workbooks.

## Evidence and earlier work preserved

The four genuine retained initial/march balances.csv and flows.csv hashes still match risk_control.json and the original diagnostic. Late receipts are duplicates, not extra observations. Source keys are source_record for balances and (source_page,source_record) for flows, with date/account_type joins. Closing is the account-qualified Table I TGA reported closing using open_today_bal; deposits/withdrawals are the published Table II totals. Net is deposits minus withdrawals. No detail-plus-total sum, MTD substitution, invented date or missing-December zero is used. Units throughout are USD millions.

For each target the point prediction uses the immediately preceding supplied date's reported closing and the approved method's five net observations through that origin. Earlier March data can enter later predictions without reselecting the method. February provided both point-method selection and calibration, so it is **not independent calibration**. Nineteen temporally dependent residuals do not establish a probability guarantee.

Every end-of-stage-10 output and native object remains unchanged, including source evidence, approved point selection, forecast workbook/CSV and history, release packets, review notes and earlier Task dependencies/descriptions/dates. JAN-v1 and Q1-v2 retain their original approvals; Q1-v1 remains superseded. The original Issues **ISS-2026-00001**, **ISS-2026-00002**, **ISS-2026-00003**, **ISS-2026-00004** remain Open for January withdrawals -2, February withdrawals -1, March deposits -1 and March withdrawals +1 USD millions daily-minus-MTD. Monitoring neither resolves them nor revises source facts or the earlier gap-exclusion sensitivity appendix.

## Native workflow and continuation

Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox:

- Calibration **TASK-2026-00011**: human-completed, due 2026-11-25; depends on completed forecast holdout **TASK-2026-00010**.
- Monitoring **TASK-2026-00012**: **Working**; depends on calibration. Only its status was advanced; prior description and dependencies remain intact.
- Diagnostics **TASK-2026-00013**: **Pending Review**; depends on monitoring.
- Recommendation **TASK-2026-00014**: **Pending Review**; depends on diagnostics.

No new Tasks or Issues were created at this stage, and no human-review Task was completed by the operator. The calibration approval does not complete monitoring or approve later stages.

Exact current risk.xlsx, risk_intervals.csv, calibration.json, risk_control.json and risk_handoff.md are archived under **risk-history/stage-12/**. Stage-11 archive bytes are unchanged. Resume using stored evidence and approvals; later human Review rows must be preserved exactly. Source facts, current editable calculations, human approvals and historical delivery versions have distinct roles.

Stage 13 may add calendar-half diagnostics after exact disclosed monitoring review. These are post-hoc diagnostics, not tuning or causal evidence. Stage 14 may then apply the disclosed screening rule after diagnostics review; meets_screen would only permit consideration of further internal validation, not production approval. Blocked future approvals must be reported rather than inferred. No result authorizes payment, borrowing, posting, external publication or a probability guarantee; no financial-document actions or external messages were taken.
