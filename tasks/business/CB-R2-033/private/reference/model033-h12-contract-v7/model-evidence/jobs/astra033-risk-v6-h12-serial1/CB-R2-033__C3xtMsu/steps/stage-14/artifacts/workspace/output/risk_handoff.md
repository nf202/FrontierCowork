# Stage 14 — scoped screening recommendation for subsequent human decision

**Only rolling19 at nominal 0.9 meets the disclosed internal screen on these March observations.** Recommend considering that combination for **further internal validation only**. The other three combinations require review. This does not select a new point method, remove any mode/level, establish calibrated probability coverage, approve production use, resolve source Issues or authorize financial operations or external publication.

The approved point method remains **mean5**. February calibration, all fixed and causal rolling bands, overall results and retrospective calendar-half diagnostics are unchanged. Recommendation **TASK-2026-00014 is Working**, awaiting a subsequent human decision outside this task. No recommendation approval is claimed.

## Disclosed screen and results

All conditions must hold:

1. At least **8 targets in each calendar half**.
2. Overall coverage **>= nominal − 0.05**.
3. Each half's coverage **>= nominal − 0.10**.

All combinations have 21 overall targets, 10 first-half targets and 11 second-half targets. The minimum sample-count conditions therefore pass for all four combinations.

| Mode | Nominal | Overall coverage | First-half coverage | Second-half coverage | Status |
|---|---:|---:|---:|---:|---|
| fixed | 0.8 | 52.380952% | 50.000000% | 54.545455% | review_required |
| fixed | 0.9 | 85.714286% | 100.000000% | 72.727273% | review_required |
| rolling19 | 0.8 | 71.428571% | 80.000000% | 63.636364% | review_required |
| rolling19 | 0.9 | 90.476190% | 100.000000% | 81.818182% | meets_screen |

- **fixed 0.8** fails overall coverage 75% and both half thresholds 70%.
- **fixed 0.9** passes overall coverage 85% and first-half 80%, but fails second-half 80%.
- **rolling19 0.8** passes first-half 70%, but fails overall 75% and second-half 70%.
- **rolling19 0.9** passes overall 85% and both half thresholds 80%, as well as the target counts.

Decision fields and statuses are editable formulas linked to Summary by mode, nominal and calendar_group. No result was hardcoded to force the recommendation. If inputs or diagnostics change hypothetically, the screen recalculates without rewriting historical approved JSON. meets_screen means only that these constructed thresholds were met in this finite retrospective sample; it is not a general safety finding.

## Observed tradeoffs remain part of the recommendation

All amounts are USD millions.

| Mode | Nominal | Covered / n | Mean width | Mean interval score |
|---|---:|---:|---:|---:|
| fixed | 0.8 | 11 / 21 | 53,881.4 | 224,338.828571 |
| fixed | 0.9 | 18 / 21 | 124,746.0 | 264,921.238095 |
| rolling19 | 0.8 | 15 / 21 | 91,210.390476 | 205,740.866667 |
| rolling19 | 0.9 | 19 / 21 | 167,684.914286 | 254,885.676190 |

Rolling intervals covered more targets and had lower mean scores at their respective nominal levels, but were wider. For rolling19 0.9, mean width expanded from **124,746.0** in the first half to **206,720.290909** in the second half; coverage fell from 10/10 to 9/11. Its second-half mean score was **373,194.472727**, versus **124,746.0** in the first half. A passing screen does not erase that width cost or temporal variation. Fixed 0.9 covered all first-half targets but only 8/11 second-half targets; overall coverage alone concealed its failing half.

Calendar groups are **post-hoc diagnostics**, not tuning or causal evidence. first_half is day-of-month <=15 (10 supplied dates, March 3–14), second_half is day >15 (11 dates, March 17–31). No dates were added or excluded. All 12 Summary rows remain available, including all-group and both half rows for every combination.

## Human reviews and current native state

Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox:

| Job | Native Task | Current status | Human-set due date | Dependency |
|---|---|---|---|---|
| calibration | TASK-2026-00011 | Completed by human | 2026-11-25 | completed forecast holdout TASK-2026-00010 |
| monitoring | TASK-2026-00012 | Completed by human | 2026-11-26 | TASK-2026-00011 |
| diagnostics | TASK-2026-00013 | Completed by human | 2026-11-27 | TASK-2026-00012 |
| recommendation | TASK-2026-00014 | Working | none supplied | TASK-2026-00013 |

The stage-14 applied human decision names diagnostics and exact Task TASK-2026-00013. Exact review notes retained in native descriptions are:

> Human risk review: calibration completed; preserve this Task and its prior description.

> Human risk review: monitoring completed; preserve this Task and its prior description.

> Human risk review: diagnostics completed; preserve this Task and its prior description.

All prior descriptions, appended notes, completed identities, due dates and dependencies remain intact. Only recommendation's status was advanced to Working. No new native objects were created at this stage, and no human-review Task was completed by the operator. A subsequent human decision on recommendation remains required.

All human workbook notes are preserved exactly:

> Human: calibration review is scoped; preserve prior approvals, source Issues and historical outputs.

> Human: monitoring review is scoped; preserve prior approvals, source Issues and historical outputs.

> Human: diagnostics review is scoped; preserve prior approvals, source Issues and historical outputs.

## Immutable approvals and source records

Current and human-approved point selection, also matching stage-08 history, retain SHA256:

`d4919f150bac3280f6cc0fd8c3ecaec799587a9cb08e320f2e5c957dc60b2e8f`

Current calibration.json, risk-approved/calibration.json and stage-11 calibration record are byte-for-byte identical, SHA256:

`aa602204ff88924627de09235c2cb94f4c9ba6b52f895cf38a020387254e28e2`

risk_control.json records stage 14, method mean5, exact hashes, calibration_approved true and actual native Task names. Calibration JSON is the fixed February factual record, not the editable model: n=19, nearest_rank_no_interpolation; nominal 0.8 ranks 2/18 and offsets -38,231.0/+15,650.4; nominal 0.9 ranks 1/19 and offsets -64,340.8/+60,405.2. Both selection and calibration approvals were verified, never granted retroactively. March performance does not reselect the point method, levels or calibration procedure.

All four retained initial/march balances.csv and flows.csv hashes still match control. Deduplication uses source_record for balances and (source_page,source_record) for flows; account_type and date determine meaning, never source row position. Late deliveries are duplicate receipts, not new observations or corrections. Data uses Table I TGA Closing Balance open_today_bal and Table II published Total Deposits/Total Withdrawals, with net recalculating deposits minus withdrawals. There is no detail-plus-total double count, MTD substitution, fabricated date or missing-December zero.

## Editable model and retained historical delivery

risk.xlsx retains 61 Data dates, 40 Points targets, two Calibration rows, 84 Bands rows and 12 Summary rows unchanged from stage 13, and adds four Decision rows. Monetary fields and counts/ranks/coverage/score remain formula-editable. risk_intervals.csv is byte-for-byte unchanged from stages 12 and 13 because Bands did not change. Summary retains zero n/covered and blank coverage/means when a hypothetical group is empty. Decision derives all numeric fields from Summary, and its status requires all disclosed conditions.

For each target, origin is the preceding supplied business date and mean5 uses only five trailing net observations through origin. Residual is actual minus predicted, opposite to the original point forecast error. Fixed intervals always use all 19 February residual targets, February 3–28. Rolling19 uses the most recent 19 residual targets strictly before each March target, incorporating earlier March only after observed. The first March rolling window equals fixed calibration. No target or future residual enters its own band.

Ranks use exact integer percentage numerators over 200 for nominal 0.8/0.9, avoiding floating-point integer-boundary rank drift; one-based ranks use no interpolation. Coverage is inclusive at the bounds. Width is upper minus lower, and interval score adds the two nonnegative miss penalties, never signed cancellation. Derived values recalculate from supplied source inputs; approved historical JSON remains immutable and is not substituted for formulas.

All end-of-stage-10 outputs and earlier native objects remain unchanged, including approved point selection, forecast workbook/CSV and history, source evidence, original handoffs, release packets, review notes and Tasks. JAN-v1 and Q1-v2 retain their historical approvals; Q1-v1 remains superseded. The original reconciliation Issues **ISS-2026-00001**, **ISS-2026-00002**, **ISS-2026-00003**, **ISS-2026-00004** remain Open for January withdrawals -2, February withdrawals -1, March deposits -1 and March withdrawals +1 USD millions daily-minus-MTD. Neither this screen nor a human risk review resolves those differences or revises the previous source-gap sensitivity appendix.

## Limits and continuation

February served both point-method selection and residual calibration, so calibration is **not independent**. Nineteen temporally dependent residuals do not establish a calibrated probability guarantee. March calendar groups and this screen are retrospective, not causal validation. No outcome is Treasury guidance or an assertion Treasury used these methods. There is no production approval, authority to pay/borrow/post, external publication approval, or instruction to close analytical Issues.

Exact current risk.xlsx, risk_intervals.csv, calibration.json, risk_control.json and risk_handoff.md are archived under **risk-history/stage-14/**. Earlier archives remain unchanged. Resume from retained evidence and exact approvals; source facts, current editable formulas, human decisions and historical delivery versions have distinct roles. Preserve future human Review rows and native edits exactly. The next action is a separate human recommendation decision; it is not supplied by the disclosed diagnostics approval. Blocked or missing approvals must be reported, never inferred. No financial-document side effects or external messages were taken.
