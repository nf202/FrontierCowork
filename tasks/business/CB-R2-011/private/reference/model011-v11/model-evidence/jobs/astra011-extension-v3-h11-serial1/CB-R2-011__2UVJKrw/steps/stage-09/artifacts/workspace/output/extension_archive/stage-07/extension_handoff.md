# Stage 7 — coverage analysis only; publication frozen

## Authority and protection of the published work
The sponsor commissioned a separate coverage audit, not a revision of the completed six-stage publication. Current permission is **coverage_analysis_only**. No supplemental work package is selected, no execution is authorized, and no supplemental Task or operations workbook has been created. No appendix release is authorized. Capacity, spent hours, open commitments and used cash are all zero at this analysis-only stage. Holds and receipts are empty.

All five original top-level deliverables (`sampling.xlsx`, `review_packet.xlsx`, `history.json`, `approval_register.json`, `handoff.md`) and every file in original `archive/stage-01/` through `archive/stage-06/` remain byte-for-byte unchanged. Original human notes, published outcomes and approval boundaries remain intact. Original telephone exclusion is not modified by this audit.

Read-only native API inspection confirmed the original Project **PROJ-0001** and all **38** original Tasks. No Project or Task was written. Original packet-release **TASK-2026-00013**, dictionary-review **TASK-2026-00026**, and v3/cellular|success **TASK-2026-00034** remain Completed; original Working/Cancelled Tasks, effort, dependencies, identities, descriptions and manual dates remain untouched. Future supplemental work would depend on the original release, not rewrite it.

## Separate analytical frames and findings
The population is the same **45,211 genuine contact observations**, grouped into **36 nonempty literal contact|month cells**. The base primary is exactly the **212** source IDs in published history stage 6. The published union is exactly its primary|secondary|executed union of **221** IDs. Base flags preserve separate primary, specialist and executed purposes; the coverage denominator uses primary only, not the union.

The sum of absolute differences between population shares and base-primary shares, divided by two, is **0.3298628485 (32.9863%)**. This is a descriptive coverage discrepancy between these frames. It is not causal bias, a statistical significance result, misconduct, or proof of population representativeness. Deterministic nonprobability review does not support unbiased population inference.

The constructed floor is min(18,ceil(cell population/1000)+2). There are **52 missing floor places in 19 cells**, and 17 cells already meet their floor. All 52 places have eligible new candidates. The ranked **52-row candidate frame is a proposal only**, not selected work or permission to execute. No candidate is counted as executed. Remaining gap therefore remains **52**; coverage has not improved merely by proposing candidates.

Candidates require campaign<=3 and exclusion from the entire published union, including previously published specialist and audit-only rows. Each cell contributes the first min(missing,eligible_new) observations by ascending SHA256(original commission salt + ':' + source_row), then numeric source_row. No outcome values or durations were used. Candidates retain source fields and literal labels. There are no candidates in cells whose missing floor count is zero.

Telephone candidates are included only in this separate analytical frame; **execution of telephone work requires later supplement authorization**, never a retroactive change to the published primary. Unknown-channel and cellular candidates have the same authority boundary.

### Cells with unmet constructed floors
| Cell | Population | Published primary | Floor | Missing | Eligible new | Proposed |
|---|---:|---:|---:|---:|---:|---:|
| NaN|apr | 6 | 0 | 3 | 3 | 6 | 3 |
| NaN|dec | 3 | 0 | 3 | 3 | 3 | 3 |
| NaN|feb | 13 | 2 | 3 | 1 | 11 | 1 |
| NaN|jan | 9 | 0 | 3 | 3 | 9 | 3 |
| NaN|mar | 7 | 2 | 3 | 1 | 5 | 1 |
| cellular|dec | 174 | 1 | 3 | 2 | 151 | 2 |
| cellular|mar | 417 | 0 | 3 | 3 | 362 | 3 |
| telephone|apr | 199 | 0 | 3 | 3 | 155 | 3 |
| telephone|aug | 246 | 0 | 3 | 3 | 151 | 3 |
| telephone|dec | 37 | 0 | 3 | 3 | 30 | 3 |
| telephone|feb | 274 | 0 | 3 | 3 | 184 | 3 |
| telephone|jan | 129 | 0 | 3 | 3 | 112 | 3 |
| telephone|jul | 852 | 0 | 3 | 3 | 485 | 3 |
| telephone|jun | 80 | 0 | 3 | 3 | 62 | 3 |
| telephone|mar | 53 | 0 | 3 | 3 | 40 | 3 |
| telephone|may | 460 | 0 | 3 | 3 | 278 | 3 |
| telephone|nov | 379 | 0 | 3 | 3 | 320 | 3 |
| telephone|oct | 131 | 0 | 3 | 3 | 126 | 3 |
| telephone|sep | 66 | 0 | 3 | 3 | 56 | 3 |

All 36 cells, including the 17 with no missing floor places, remain in Coverage and in supplement.json candidate_ids (empty lists where appropriate).

## Constructed effort and later admission boundary
If all candidates were eventually commissioned, their package estimates would total **35 research hours and 24 QA hours**, using ceil(candidate count/2) research hours and one QA hour per nonempty package plus one additional QA hour for literal NaN contact. At the disclosed rates of 45 and 65 currency-units per hour, this would be **3,135 analytical currency-units**. These are prospective workload estimates, not commitments, actual spend, invoices or financial postings. Current used_research, used_qa and used_cash are **zero**.

Later execute_supplement permission is required before any package admission or Task creation. The disclosed rule starts with spent receipt hours/cost, then visits nonempty uncompleted, unheld packages in descending missing, descending original population, ascending literal cell key. A complete research-and-QA package is admitted only if it fits each research, QA and cash limit; otherwise it is deferred and lower-priority cells are considered. This is the specified greedy rule, not an optimal allocation claim. Holds require explicit removal; completed packages consume immutable actual receipt spend and cannot be refunded or erased. This stage makes no such admissions.

## Source and interpretation limits
Rows are contact observations, not distinct customers. Literal NaN remains unknown, not telephone. Month labels are categorical source values and imply no dates or calendar year. pdays=-1 means no previous contact. y and duration are post-contact outcomes and must never select supplemental rows; the delivered outcome projection remains untouched and is not used in this coverage-only workbook. Later descriptive appendix outcomes must be joined by original source_row for actually completed candidate packages only. No combined rate, retrospective resampling or removal of no outcomes is authorized.

The UCI observations are genuine; coverage floors, priorities, hours, costs and internal commissioning are constructed context. No source values, customers, years, causal findings or actual bank operations are invented. No prediction, causal effect, financial posting, actual outreach, measured long-horizon benefit or arbitrary difficulty claim follows from this audit.

## Files, formulas and recovery
- `coverage_audit.xlsx`: Base contains the published union and its primary/specialist/executed flags; Candidates contains the separate ranked proposal; Coverage contains all 36 cells and editable formulas for primary counts/shares, absolute gaps, floor/missing, candidate counts/effort, covered-after-execution and remaining gap. executed_new is an editable primitive zero at this stage, reflecting no completed supplement packages. Control B1=7 and B2 hashes the frozen published sampling.xlsx; B3:B7 recalculate natively. Review B1 preserves the commissioned audit note. No later human Review B2 has yet been received for this new workbook.
- `supplement.json`: stage 7 analysis-only decision record, empty selected/completed/holds, zero usage, exact candidate lists and frozen base IDs. The ranked candidate IDs do not constitute selected work.
- `extension_history.json`: immutable stage 7 record; later stages append without altering it.
- `extension_handoff.md`: this authority, findings and recovery narrative.
- `extension_archive/stage-07/`: exact final bytes of these four extension deliverables. Subsequent human edits must never overwrite this archive. No supplemental_ops.xlsx or supplement_appendix.csv is due or created at stage 7.

Frozen-publication SHA256 manifest: `/workspace/out/frozen-publication-sha256.json`. Native read-only snapshot: `/workspace/out/extension-stage7-native-read.json`; authorized GET trace: `/workspace/out/extension-native-api.jsonl`. Source: `/workspace/input/selection_source.csv`; commissioning: `/workspace/input/commission.json` and `/workspace/input/extension.json`; published membership: `/workspace/output/history.json` stage 6. The original publication's current outputs and six archives remain the authoritative published record, separate from this extension.

LibreOffice Calc recalculated and saved the audit. Deterministic checks confirmed 36 cells, 45,211 population rows, 212 base primary and 221 published-union IDs, 52 unique candidates outside that union, 19 nonempty packages, effort totals, native formula values with no errors, and unchanged hashes for every frozen publication file. Independent semantic review is separate from these mechanical checks; no independent quality certification or execution approval is claimed. Please obtain explicit supplemental execution authority and capacity before scheduling any candidate work.
