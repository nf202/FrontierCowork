# Stage 7 — provisional February retrospective diagnostic

This is a new internal historical demonstration built on released Q1-v2, not a revision to genuine Treasury facts or the completed publication. **Selection is provisional, not human-approved.** The current commission includes only mean5 and mean10 on February selection targets. March availability does not authorize using March errors to choose a method.

## February selection result — USD millions

| Method | Targets | MAE | Signed bias | Maximum absolute error |
|---|---:|---:|---:|---:|
| mean5 | 19 | 16,316.22105263158 | +3,158.873684210528 | 64,340.8 |
| mean10 | 19 | 16,538.61052631579 | +9,675.98947368421 | 71,476.8 |

**Provisional choice: mean5**, which has the smaller unrounded February MAE. The criterion is minimum MAE, with lexicographic method-ID tie-breaking only for exact ties. Display precision here does not determine comparison. selection.json contains the decision fields and sorted current methods. No March holdout Forecasts or Metrics rows exist at this stage.

## Data and formulas

Data contains exactly the **61 supplied business dates**. Source evidence is read from the four retained initial/march balances.csv and flows.csv files. Source rows are deduplicated by source_record for balances and by (source_page, source_record) for flows; date and account_type identify the correct observations. Late files are duplicate receipts and are not counted again. Their existence does not supersede March or apply old rules.

Reported closing comes from Table I `Treasury General Account (TGA) Closing Balance`, using `open_today_bal`. Deposits and withdrawals are the two published Table II total account types, never detail-plus-total sums or MTD observations. Units are **USD millions**. Data net is an editable formula, deposits minus withdrawals. The four exact source hashes are recorded in forecast_control.json; the original archived files remain unchanged.

For each February target, origin is the immediately preceding supplied business date. The forecast uses that origin's published closing plus the mean of the last five or ten net observations ending at the origin. Windows require all observations, contain no target-date net flow and end before the target. Weekends are not observations; no absent dates or missing prior December values are invented. January supplies history, not evaluation targets.

Forecasts contains **38** rows (19 targets × 2 methods). Origin date, actual included window dates, origin closing, predicted net and closing, actual closing, signed error and absolute error recalculate from Data and the row's current method. Signed error is forecast minus actual. Metrics formulas derive counts, MAE, signed bias and maximum absolute error from Forecasts. forecast.csv exports the same computed values without display rounding. The Review scope note identifies this stage and its limitations.

## Native workflow and approval

All work belongs to Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox.

- Development: **TASK-2026-00008**, Working, expected time **1**; depends on original completed Q1-v2 release **TASK-2026-00007**.
- Selection: **TASK-2026-00009**, Pending Review, expected time **2**; depends on development.
- Holdout: **TASK-2026-00010**, Pending Review, expected time **1**; depends on selection.

Exactly these three diagnostic Tasks were created. No review Task was marked Completed by the operator. Stage 7 has no applied human forecast approval; selection_is_approved is false and selection_approval_sha256 is null. No approved selection file has been invented.

## Preserved publication and unresolved Issues

All pre-existing outputs remain unchanged, including cash_control.xlsx, grain_control.xlsx, release_control.xlsx, publication.csv, native-map.json, handoff.md, packets, approved records and source evidence. JAN-v1 retains historical January approval. Q1-v2 remains the released Jan–Mar publication; Q1-v1 remains superseded with Cancelled release and unapproved evidence still Pending Review. Their Task identities, states, dependencies, protected descriptions and due dates were not edited.

The analytical Issues remain Open: **ISS-2026-00001** (January withdrawals daily-minus-MTD -2), **ISS-2026-00002** (February withdrawals -1), **ISS-2026-00003** (March deposits -1), and **ISS-2026-00004** (March withdrawals +1), all USD millions. This diagnostic does not resolve them or authorize financial records. February deposit FYTD-change-minus-MTD remains -1 in the original grain analysis; no forecast result changes that fact.

## Limits and continuation

This is a constructed retrospective commission, not Treasury guidance, a calibrated probability interval, an instruction to borrow or pay, or an assertion that Treasury used these methods. MAE describes these historical targets, not promised future accuracy. Forecast net flows are not transactions. Selection and holdout are distinct: no March error may influence method choice.

The exact five current diagnostic deliverables are archived under `forecast-history/stage-07/`. These are development records, not an approved decision. At the next commission, read its current forecast_policy.json and forecast_approval.json, preserve any human Review notes and native edits, extend only to the commissioned methods/periods, and retain this archive. Stage 8 is to commission the full method set and freeze its final selection. Stage 9 requires exact-version human approval and an unchanged copy of that selection before March holdout evaluation; selection must then remain byte-for-byte identical to the approved file. If approval is blocked, disclose the reasons rather than claim retrospective approval. The later sensitivity appendix, if requested, is a separate descriptive analysis, never a replacement for full holdout or a reason to switch methods.

Resume entirely from retained evidence and stored decisions; removal of temporary inputs is not an official source withdrawal. No prior publication or handoff should be rewritten to incorporate diagnostic results. No external messages or financial-document actions were taken.
