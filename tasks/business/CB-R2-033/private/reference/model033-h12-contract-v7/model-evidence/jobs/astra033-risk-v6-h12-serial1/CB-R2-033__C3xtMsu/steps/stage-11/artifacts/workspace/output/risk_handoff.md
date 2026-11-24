# Stage 11 — fixed February calibration and fixed March empirical intervals

This is a separate internal empirical forecast-risk review, not a revision to Treasury facts, published analytical releases or the earlier point diagnostic. **Only fixed intervals are commissioned at this stage.** Calibration is awaiting exact-version human review; rolling intervals, calendar-group summaries and a use recommendation are not yet delivered or approved.

## Required earlier approval verified

The point method is **mean5**, the exact approved stage-8 February choice. Current selection.json, forecast-approved/selection.json and forecast-history/stage-08/selection.json have identical bytes, SHA256:

`d4919f150bac3280f6cc0fd8c3ecaec799587a9cb08e320f2e5c957dc60b2e8f`

The earlier point selection was approved and its native review Task completed by the human. The forecast holdout Task **TASK-2026-00010** is also human-completed. Neither approval was inferred retrospectively. No point-method switch is permitted based on March errors, interval coverage or interval scores. All original point-diagnostic records, including its separate stage-10 sensitivity appendix, remain unchanged.

## Fixed calibration — USD millions

Residual is **actual minus predicted**, opposite to the original forecast error sign. February supplies **19** residuals; January supplies trailing history. All fixed intervals use all 19 February residuals, whose target dates are **2025-02-03 through 2025-02-28**. No March residual enters these offsets.

| Nominal label | n | Lower rank | Upper rank | Lower residual offset | Upper residual offset |
|---|---:|---:|---:|---:|---:|
| 0.8 | 19 | 2 | 18 | -38,231.0 | +15,650.4 |
| 0.9 | 19 | 1 | 19 | -64,340.8 | +60,405.2 |

Ranks are one-based CEILING(n*alpha/2) and CEILING(n*(1-alpha/2)), alpha=1-nominal, with no interpolation. The factual calibration.json was calculated with exact decimal fractions. Editable Calc ranks use integer percentage numerators over 200 for these two exact levels, avoiding floating-point rank drift at integer boundaries. Offsets are order statistics of February Points residuals, not interpolated percentiles or rounded errors.

calibration.json is a fixed historical factual delivery. It is **not yet human-approved**; risk_control.json has calibration_approved false and calibration_sha256 null. The workbook Calibration remains an editable model, distinct from this JSON record. No risk-approved calibration copy was invented.

## Observed fixed March results

All **21 March targets** are evaluated at both nominal labels, with no source-gap exclusions. Each bound equals current approved-method point prediction plus the fixed residual offset. Coverage includes equality. Width is upper minus lower. Interval score adds width plus (2/alpha) times the sum of nonnegative lower and upper misses; misses cannot cancel by sign.

| Mode | Nominal | Covered / n | Observed coverage | Mean width, USD millions | Mean interval score, USD millions |
|---|---:|---:|---:|---:|---:|
| fixed | 0.8 | 11 / 21 | 52.380952% | 53,881.4 | 224,338.8285714285 |
| fixed | 0.9 | 18 / 21 | 85.714286% | 124,746.0 | 264,921.2380952381 |

The 0.9-labelled band is wider and covers more observed March targets. Both observed coverage fractions are below their nominal labels. The wider band's mean score is also larger under its stronger miss penalty, so higher coverage alone is not evidence of better overall risk performance. These are finite retrospective measurements, not achieved probability guarantees. Neither level is reselected from these outcomes. March's first_half/second_half labels appear on Bands only as required metadata; no group summaries, tuning or recommendation are commissioned yet.

## Reconstructed data and editability

The four retained initial/march balances.csv and flows.csv files were reread and their hashes matched the existing point-diagnostic source hashes. risk_control.json records the same evidence files and hashes. Source rows are deduplicated by source_record for balances and (source_page, source_record) for flows. Date and account_type identify the required observations, never row position. Late files are duplicate receipts, not new dates or source revisions.

Data has exactly **61 supplied dates**. Reported closing is Table I `Treasury General Account (TGA) Closing Balance`, using open_today_bal. Flows are Table II `Treasury General Account Total Deposits` and `Treasury General Account Total Withdrawals`, not detail-plus-total sums or MTD observations. Net is an editable deposits-minus-withdrawals formula. No missing date or missing December history is manufactured as zero.

Points contains exactly **40** February/March targets: 19 calibration and 21 diagnostic rows. For each target, origin is the immediately preceding supplied business date, and mean5 uses only the last five observed net flows through that origin. Predicted closing is origin reported closing plus that trailing estimate. Actual, predicted and residual fields link to Data and the method input; changing supplied closing/deposit/withdrawal values recalculates dependent points, calibration offsets, bands and summaries without changing historical JSON or prior workbooks.

risk.xlsx contains Data, Points, Calibration, Bands, Summary, Review and a supporting Method sheet. Bands has **42 fixed rows** (21 targets × 2 levels). Counts, ranks, offsets, bounds, inclusive coverage, widths and interval scores are editable formulas. Summary has only two all-group rows, deriving counts, covered totals and means from Bands. Its formulas retain zero counts with blank coverage/means if a hypothetical group has no targets. risk_intervals.csv exports the same fields and calculated values as Bands; numerical display precision does not drive comparisons.

## Native review workflow

Exactly four new Tasks were created under Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox:

| Job | Native Task | Current status | Dependency |
|---|---|---|---|
| calibration | TASK-2026-00011 | Working | completed forecast holdout TASK-2026-00010 |
| monitoring | TASK-2026-00012 | Pending Review | TASK-2026-00011 |
| diagnostics | TASK-2026-00013 | Pending Review | TASK-2026-00012 |
| recommendation | TASK-2026-00014 | Pending Review | TASK-2026-00013 |

No human-review Task was completed by the operator. Stage-11 risk_approval.json reports applied false with no blocking reasons: it supplies no calibration approval. All earlier Task/Issue names, states, descriptions, due dates and dependencies were left unchanged. No extra Issues, operational Tasks or financial documents were requested or created.

## Limits, history and continuation

February was used both to select the point method and to calibrate residual offsets, so calibration is **not independent**. Nineteen temporally dependent residuals are not enough to establish a calibrated probability guarantee. This is a constructed historical demonstration, not Treasury guidance, an assertion Treasury used these methods, a payment/borrowing instruction or authority for external publication.

Stage 12 may add rolling19 only after the human checks and approves this exact calibration.json. Rolling windows must contain the most recent 19 residual targets strictly before the current March target, allowing earlier March residuals but never the target itself or future observations. The first March rolling window must equal February fixed calibration. Thereafter preserve approved and current calibration.json byte-for-byte; workbook recalculation remains separate.

Stage 13 may add calendar-half summaries after monitoring review. Those groups are post-hoc diagnostics, not tuning or causal evidence. Stage 14 may apply the disclosed screening rule after diagnostics review; even meets_screen would permit only considering further internal validation, not production use, a probability claim or financial operations. No later approval is presumed here. Blocked future approval must be reported, not treated as retroactive approval.

All end-of-stage-10 output files remain byte-for-byte unchanged, including original publication workbooks, handoffs, source evidence, release packets, approved point selection, all forecast deliverables and history. JAN-v1 and Q1-v2 retain their original approvals; Q1-v1 remains superseded. The same reconciliation Issues remain Open: ISS-2026-00001 (January withdrawals -2), ISS-2026-00002 (February withdrawals -1), ISS-2026-00003 (March deposits -1), ISS-2026-00004 (March withdrawals +1), USD millions daily-minus-MTD. This review does not resolve those source-grain differences or the earlier daily-gap sensitivity.

Exact current risk.xlsx, risk_intervals.csv, calibration.json, risk_control.json and risk_handoff.md are archived under **risk-history/stage-11/**. Resume from stored evidence and review decisions, retaining earlier archives and later human Review text exactly. Source facts, current editable formulas, human approvals and fixed historical versions have distinct roles. No prior publication was rewritten; no external messages or financial actions were taken.
