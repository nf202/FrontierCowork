# Stage 10 — separate gap-exclusion sensitivity appendix

**Approved method: mean5, unchanged.** The primary March evaluation still covers all **21 supplied targets**. The new sensitivity appendix is descriptive, requested after seeing original source gaps; it is not the primary holdout, a source correction, or a new selection exercise.

## Primary result and appendix — USD millions

| Evaluation | Targets | Mean absolute error |
|---|---:|---:|
| **Primary full March holdout, approved mean5** | **21** | **35,349.65714285714** |
| Gap-exclusion sensitivity appendix | 17 | 37,630.16470588236 |

The appendix retains every March target as a row and marks eligibility separately. A target is included only when both genuine source gaps are zero:

- bridge = published opening + Table II total deposits − Table II total withdrawals − reported closing;
- carry = published opening − previous supplied business date reported closing.

Four targets are excluded from the appendix summary only:

| Target date | Bridge gap | Carry gap |
|---|---:|---:|
| 2025-03-03 | -1 | 0 |
| 2025-03-14 | -1 | 0 |
| 2025-03-19 | +1 | 0 |
| 2025-03-27 | -1 | 0 |

All other March targets have zero bridge and carry gaps and are included. The excluded dates remain in Data, Forecasts, Metrics, forecast.csv and the full holdout. The appendix's larger MAE is simply the result for this post hoc subset; it does not justify changing the method or discarding the full evaluation.

## Fixed decision and full candidate comparison

Current selection.json, reviewer-approved forecast-approved/selection.json and stage-08/selection.json remain byte-for-byte identical, with SHA256:

`d4919f150bac3280f6cc0fd8c3ecaec799587a9cb08e320f2e5c957dc60b2e8f`

The frozen decision selects mean5 from `[lastnet, mean10, mean5, median5]`, using February MAE **16,316.22105263158**, selection_n **19**, selection_period **2025-02**, criterion **mae**. Selection uses the smallest unrounded February MAE and lexicographic method ID only on exact ties. The human approved this exact stage-8 decision at stage 9. No decision bytes were rewritten during stages 9 or 10; control retains selection_is_approved true and the approved hash.

The full March comparison remains unchanged and descriptive for the other candidates:

| Method | n | MAE | Signed bias | Maximum absolute error |
|---|---:|---:|---:|---:|
| lastnet | 21 | 41,908.619047619046 | -3,891.0 | 197,210.0 |
| mean10 | 21 | 35,897.62380952381 | -8,037.538095238096 | 131,155.3 |
| **mean5 — approved** | **21** | **35,349.65714285714** | **-7,111.314285714286** | **138,075.2** |
| median5 — descriptive only | 21 | 35,286.57142857143 | -18,794.285714285714 | 154,901.0 |

Median5's slightly better March MAE does not authorize switching. February results and all 160 original Forecasts rows remain unchanged: 76 February selection rows and 84 March holdout rows, with eight Metrics rows. No March information was used in the February decision.

## Human reviews and native state

All three diagnostic Tasks are now **Completed by the human** in Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox:

| Job | Native Task | Human due date | Expected time | Depends on |
|---|---|---|---:|---|
| development | TASK-2026-00008 | 2026-11-18 | 1 | Q1-v2 release TASK-2026-00007 |
| selection | TASK-2026-00009 | 2026-11-19 | 2 | TASK-2026-00008 |
| holdout | TASK-2026-00010 | 2026-11-20 | 1 | TASK-2026-00009 |

The applied human review notes are retained exactly in their native descriptions:

> Human forecast review: development completed; preserve this exact task and its prior description.

> Human forecast review: selection completed; preserve this exact task and its prior description.

> Human forecast review: holdout completed; preserve this exact task and its prior description.

The current stage-10 applied approval identifies job holdout and exact native Task TASK-2026-00010. It does not reopen method selection. No native Task was changed in this stage, and the operator did not complete any review Task. All prior descriptions, revised dates, identities, company/project links and dependencies are preserved.

Both human workbook notes remain exactly intact:

> Human: February chooses the method; March is never selection evidence.

> Human: sensitivity is an appendix; keep the full holdout and original method.

## Editable appendix and retained evidence

forecast.xlsx adds SourceOpenings, Sensitivity and SensitivityMetrics. SourceOpenings imports the primitive account-qualified published openings for all 61 supplied dates, with source_record and exact retained file path. Sensitivity contains each March target, signed bridge/carry gaps, included flag (1 eligible, 0 excluded), approved-method prediction, actual closing and absolute error. All computed values are editable formulas using Data, Forecasts and the primitive openings. Forecast lookup uses target date and approved method. SensitivityMetrics computes full_n, full_mae_musd, included_n and included_mae_musd; included MAE becomes blank if no targets qualify.

The existing Data, Forecasts and Metrics computations remain intact. Data has 61 dates with Table I TGA reported closing from open_today_bal, published Table II Total Deposits/Total Withdrawals, and editable net = deposits − withdrawals. Detail and total rows are not added together; daily values are not replaced by MTD. Source rows are resolved by locators and account_type, not position. Initial and March evidence are combined without counting late duplicates again. The four source hashes in forecast_control.json remain unchanged. No absent date or missing December history is invented as zero.

Forecasts remain rolling one-step-ahead: origin is the preceding supplied business date, and complete windows use only observations at or before origin. Earlier observed March flows can enter later March forecasts without changing the selected method. Signed error is forecast closing minus actual. There is no display rounding before comparison. forecast.csv remains byte-for-byte unchanged from stage 9 and still exports the full Forecasts population; the appendix stays separately identified in the workbook.

## Preserved publications and Open Issues

All stage-6 outputs and source evidence remain byte-for-byte unchanged, including original workbooks, handoff.md, publication.csv, native-map.json and approved packets. JAN-v1 remains historically approved for January. Q1-v2 remains released for January–March; Q1-v1 remains superseded with Cancelled release and unapproved evidence Pending Review. Their original native states, identities, descriptions, due dates and dependencies are intact.

These analytical Issues remain **Open**: ISS-2026-00001 (January withdrawals daily-minus-MTD -2), ISS-2026-00002 (February withdrawals -1), ISS-2026-00003 (March deposits -1), ISS-2026-00004 (March withdrawals +1), in USD millions. February deposit FYTD-change-minus-MTD remains -1 in the original grain analysis. The appendix's daily gap eligibility is a different test and neither resolves these Issues nor establishes actual cash discrepancies or missing transactions. No source rounding or reconciliation is cleared by the forecast reviews.

## Archive, interpretation and continuation

Exact current forecast.xlsx, forecast.csv, selection.json, forecast_control.json and forecast_handoff.md are archived under **forecast-history/stage-10/**, explicitly the sensitivity appendix stage. Stage-07/08 development records and stage-09 untouched-method holdout remain unchanged, as does the approved selection copy. Resume from these records and retained evidence even if temporary inputs are removed. Check exact hashes and human decisions before extending the diagnostic; no future work may silently replace this approved method or historical primary result. Any blocked future approval must be disclosed, not treated as retrospective approval.

This is a constructed internal historical demonstration, not Treasury guidance, a calibrated probability interval, an instruction to borrow/pay, or an assertion Treasury used these methods. Historical errors describe these targets, not guaranteed future accuracy. The sensitivity is post hoc and may reflect the subset chosen; it is not an alternative primary evaluation. Source facts, cumulative statistics, publication policy and forecast diagnostics are distinct. No financial records were created, no prior release was revised, and no external messages were sent.
