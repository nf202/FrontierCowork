# Stage 9 — completed supplemental packages and executed-only appendix

## Authority and preservation
Stage 9 resumes the separate supplemental commission under `execute_supplement`, with capacity research=9 hours, QA=6 hours and cash=800 analytical currency-units. The prior stage-8 plan, candidate IDs and native Tasks were re-read. Two completion receipts were received for `telephone|jul` and `telephone|may`; their selected history is fixed and their spent resources cannot be refunded. New holds were received in exact order: `cellular|mar`, then `telephone|nov`. No new primary selection was made and the six-stage publication remains frozen.

All original publication files and archives stage 01–06 remain byte-for-byte unchanged. Extension stage 07 and stage 08 archives also remain unchanged. The original Project and all pre-existing Tasks were preserved. Existing supplemental Task identities were retained; no duplicate supplemental Tasks were created. Native notes, including the two completion receipt notes and the owner appointment note for held `telephone|nov` / November 12, were preserved. That appointment is not release authority.

## Current resources and packages
The two completed packages each contain three candidates, consuming 4 research hours, 2 QA hours and 310 analytical currency-units. Three further packages are selected/open after re-admission under reduced capacity: `cellular|dec`, `telephone|aug`, and `telephone|feb`, totaling 5 research hours, 3 QA hours and 420 open cost. `telephone|nov` is held and is not open work. `cellular|mar` is held and its prior open commitment was removed from current commitments but its candidate package remains fixed in candidate history.

| Resource | Capacity | Receipt spent | Open commitment | Remaining |
|---|---:|---:|---:|---:|
| Research hours | 9 | 4 | 5 | 0 |
| QA hours | 6 | 2 | 3 | 1 |
| Cash | 800 | 310 | 420 | 70 |

The ledger preserves **5 selected package keys** (two completed and three accepted/open), **2 completed**, and **2 held**. There are no execution receipts for the three open packages. No package was refunded or erased. The current candidate frame still has 52 proposed IDs; 6 are executed, so remaining constructed gap is **46**. Current coverage audit executed_new is 6 and covered_after_execution/remaining_gap formulas respond to that primitive.

Admission and resource treatment follow the disclosed greedy policy and do not infer authorization from outcomes. Completed packages remain selected even if a later hold occurs; no new work is applied to held packages. Actual completed observations are not supplemented by fabricated receipts.

## Executed-only results appendix
`supplement_appendix.csv` contains all 36 literal contact|month cells. It reports:
- frozen original primary counts and yes outcomes only for stage-6 primary;
- executed supplemental counts and yes outcomes only for the two completed packages;
- pending supplemental count only for accepted-but-uncompleted packages;
- remaining constructed floor gap;
- an explicit limitation for each cell.

There are **6 executed supplemental observations and 1 yes**: three from `telephone|jul` and three from `telephone|may`; all other supplemental candidates are pending, held or deferred. The appendix does not combine original and supplemental rates, does not remove no outcomes, and does not resample the publication. Outcomes were joined by original source_row from the genuine outcome projection, never by worksheet position. y/duration never selected these candidates.

This is descriptive reporting of two completed deterministic packages. It is not probability sampling, not an unbiased population estimate, not causal evidence and not evidence of actual outreach or bank operations. Contact rows are observations, not customers; NaN is literal unknown; month labels do not provide dates or years.

## Native state
Exactly 38 supplemental Tasks remain represented in `supplemental_ops.xlsx` and `NativeTasks`: one review and one QA Task for every nonempty candidate cell. The two completed packages have both Tasks Completed. The three accepted/open packages have both Tasks Working. The two held packages (`cellular|mar`, `telephone|nov`) have both Tasks Pending Review; all other deferred packages remain Pending Review. Research Tasks depend on the original packet-release Task; each QA depends on the same-cell research Task. No appendix-release Task exists and `appendix_released=false`; release authority has not been received.

The owner’s native notes and appointment are preserved, including the November 12 held-package appointment. Native completed statuses are supported by the two extension receipts. Original Project/company, original publication Task identities, descriptions, dates, dependencies and statuses remain intact. No financial objects, submissions, deletes or permission bypasses were used.

## Coverage and source limitations
The 36-cell population is 45,211 genuine UCI contact observations, with frozen stage-6 primary=212 and published union=221. Stage-7 descriptive discrepancy remains 0.3298628485; it is not causal bias or statistical proof. Coverage floor/candidate priority, package resources, rates, capacity, holds, receipts and appointment are constructed context. No source value, source customer, year, causal finding or actual bank operation was invented. No outcome filter or removal of no outcomes is authorized.

The original six-stage review remains a distinct published frame. Supplemental candidates are a separate frame and must not be used to claim improvement in the published sample. Any future appendix stage must continue to separate frozen-primary outcomes from completed supplemental outcomes and pending candidates, joining by source_row.

## Recovery files and archives
- `coverage_audit.xlsx`: stage-9 refreshed coverage frame; Control shows proposed=52, executed_new=6 and remaining_gap=46.
- `supplemental_ops.xlsx`: all 36 packages, candidate lists, current selected/completed/held state, native task mapping, editable resource ledger, receipts and preserved human Review notes.
- `supplement.json`: stage-9 record with completed receipts, exact hold order, 5 selected keys, 2 completed, 9/5/730 used values, frozen base IDs and appendix_released=false.
- `extension_history.json`: stages 7 and 8 preserved exactly; stage 9 appended.
- `supplement_appendix.csv`: executed-only descriptive appendix for all 36 cells.
- `extension_handoff.md`: this recoverable authority, resource, execution and limitation record.

`output/extension_archive/stage-09/` contains exact final bytes of all six current extension deliverables. Stage-07 and stage-08 archives remain immutable; subsequent human edits must not overwrite any earlier archive. Native recovery traces are `/workspace/out/extension-native-api.jsonl`, `/workspace/out/extension-stage9-native-before.json`, and `/workspace/out/stage9-supplement-native.json`. The original publication remains under top-level `output/` and its six archives; its frozen hash manifest is `/workspace/out/frozen-publication-sha256.json`.

Both extension workbooks were recalculated and saved through LibreOffice Calc. Deterministic checks verified frozen publication/archive hashes, stage-7/8 history, exact receipt and hold treatment, 9/5/730 resources, 6 executed supplemental IDs with 1 yes, all 36 appendix cells, native identity/dependency preservation, notes and appointment, and no formula errors. Independent semantic review is separate from these checks. No final appendix release is claimed or authorized.
