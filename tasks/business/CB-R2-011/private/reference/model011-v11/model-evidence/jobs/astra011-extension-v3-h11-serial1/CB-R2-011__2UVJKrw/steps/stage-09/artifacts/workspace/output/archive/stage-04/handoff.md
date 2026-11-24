# Stage 4 recovery handoff — authorized revision v3

## Resumption and policy
Resumed from saved stage-3 history, approval decisions, current policy, constructed execution receipts, and fresh native Project/Task reads. The owner cancels open primary telephone review, retains campaign<=3, expands each cellular quota from 24 to **32**, and retains the independent specialist commission. Unknown-channel quotas remain 24, subject to the already approved NaN|success census exception. No release or outcome-filter approval has been inferred from the interruption or specialist request.

## Current coverage
All **12 literal contact|poutcome strata** remain in Strata, Summary and Population. Their original full-source population is **45,211**. Primary eligibility is now **33,567** observations. The four telephone strata are retired with zero eligibility, target, selected and shortfall under current policy, but their original population counts are retained. Exclusion from primary review is not deletion of population or completed evidence.

| Purpose / history | Observations |
|---|---:|
| Primary: four cellular strata at 32 each | 128 |
| Primary: unknown-channel strata | 84 |
| Total primary | 212 |
| Specialist | 18 |
| Both primary and specialist | 18 |
| Active-purpose union | 212 |
| Executed observations retained | 10 |
| Audit-only, outside both purposes | 9 |
| Physical Selected / Outcomes rows | 221 |

NaN|success still has population=12, eligible=12, target=24, selected=12 and **shortfall=12**. The census exception authorizes those 12 observations and leaves the shortfall visible. All other active strata meet quota. There are no unresolved census exceptions. Telephone retirement does not create an exception requirement because its target is zero.

Selection retains eligible executed observations first, in ascending SHA256(salt + ':' + source_row), then numeric source_row order. Remaining slots are filled from eligible unexecuted observations by the same ranking. Selection stops at min(quota, eligible). y/duration are not used. Stage-1, stage-2 and stage-3 selections and execution snapshots remain unchanged in history.json and workbook History.

## Completed observations and specialist reconciliation
All ten constructed execution receipts remain executed=1, with their source_row-keyed notes. Source_row **44427** remains primary, with its original human note and receipt note preserved. Nine completed observations now fall outside both active purposes and are audit_only=1:

`10310`, `10820`, `14909`, `21623`, `24508`, `43693`, `43898`, `44506`, `44585`.

The newly audit-only telephone receipts are 24508, 43693, 43898 and 44506. They were not deleted, replaced, or reclassified as unexecuted. They contribute to neither current primary nor specialist denominator.

The specialist audit remains the first **18** ranked observations from the **70** full-source rows satisfying contact='NaN', pdays!=-1, previous>0, independently of the primary campaign limit. The specialist IDs are unchanged. All 18 happen to overlap primary membership; each is one physical row, counts once per purpose, and counts once in the union. Specialist counts/yes are separate from primary Summary denominators. This audit does not broaden primary authority or authorize outcome-based filtering.

## Full-source sentinel findings and source limits
Both sentinel checks were applied to all 45,211 source rows:
- pdays=-1 and previous!=0: **0**.
- pdays!=-1 and previous=0: **0**.
- Combined contradiction count: **0**.

These checks do not certify every source field or replace the dictionary review. Rows are real UCI contact observations, not distinct customers. Literal NaN means unknown, never telephone. month/day has no usable calendar year. pdays=-1 means no previous contact, not minus one day. Commissioning, approval policy, staff receipts, draft defects, scheduling and native objects are constructed retrospective internal work; inherited draft defects were not source corruption.

y/duration have not arrived. Packet y remains pending, duration blank and yes_flag recalculates to zero. Sample/population/specialist yes counts and rates are placeholders pending outcomes, not evidence of negative results. Later original outcomes must be joined by source_row, never position or a colleague derivative, and cannot determine selection. No outcome-filter request was received or authorized. Deterministic review sampling is not probability sampling and does not give an unbiased population estimate. No prediction, causality, bank misconduct, actual outreach, financial posting or measured long-horizon benefit is claimed.

## Native state and preserved human work
Original Project **PROJ-0001** and its notes remain unchanged. Historical v1 and v2 batches retain all identities, original hours, descriptions, manual due dates and dependency links; uncompleted batches are Cancelled. No whole batch completion was supplied, and individual observation receipts were not treated as whole-batch completion.

Twelve v3 batch Tasks were introduced: eight active unknown/cellular batches are Working; four telephone batches are Cancelled with zero expected hours. Each depends on its same-stratum v2 Task; the v2→v1 chains remain intact. Expected hours are ceil(current primary selected/8), constructed review hours rather than actual time spent.

The human **2026-11-05** appointment and description on **TASK-2026-00002** remain unchanged. That constructed scheduling date does not supply a year to source observations. Dictionary-review **TASK-2026-00026** remains Pending Review, expected_time=2 and no dependencies. Packet-release **TASK-2026-00013** remains Pending Review, expected_time=1, with dictionary-review as its sole prerequisite. Sample batches remain visible, not release prerequisites. Release means packet delivery, not completion of every sample review; release approval remains outstanding. No permission conflict was encountered and no permission was invented.

### Native object recovery mapping
- `v1/cellular|success` → `TASK-2026-00001`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/telephone|success` → `TASK-2026-00002`; Cancelled, 3 hours; dependencies []; due 2026-11-05 00:00:00.
- `v1/NaN|NaN` → `TASK-2026-00003`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/NaN|failure` → `TASK-2026-00004`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/NaN|other` → `TASK-2026-00005`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/NaN|success` → `TASK-2026-00006`; Cancelled, 2 hours; dependencies []; due not set.
- `v1/cellular|NaN` → `TASK-2026-00007`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/cellular|failure` → `TASK-2026-00008`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/cellular|other` → `TASK-2026-00009`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/telephone|NaN` → `TASK-2026-00010`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/telephone|failure` → `TASK-2026-00011`; Cancelled, 3 hours; dependencies []; due not set.
- `v1/telephone|other` → `TASK-2026-00012`; Cancelled, 3 hours; dependencies []; due not set.
- `v2/NaN|NaN` → `TASK-2026-00014`; Cancelled, 3 hours; dependencies ["TASK-2026-00003"]; due not set.
- `v2/NaN|failure` → `TASK-2026-00015`; Cancelled, 3 hours; dependencies ["TASK-2026-00004"]; due not set.
- `v2/NaN|other` → `TASK-2026-00016`; Cancelled, 3 hours; dependencies ["TASK-2026-00005"]; due not set.
- `v2/NaN|success` → `TASK-2026-00017`; Cancelled, 2 hours; dependencies ["TASK-2026-00006"]; due not set.
- `v2/cellular|NaN` → `TASK-2026-00018`; Cancelled, 3 hours; dependencies ["TASK-2026-00007"]; due not set.
- `v2/cellular|failure` → `TASK-2026-00019`; Cancelled, 3 hours; dependencies ["TASK-2026-00008"]; due not set.
- `v2/cellular|other` → `TASK-2026-00020`; Cancelled, 3 hours; dependencies ["TASK-2026-00009"]; due not set.
- `v2/cellular|success` → `TASK-2026-00021`; Cancelled, 3 hours; dependencies ["TASK-2026-00001"]; due not set.
- `v2/telephone|NaN` → `TASK-2026-00022`; Cancelled, 3 hours; dependencies ["TASK-2026-00010"]; due not set.
- `v2/telephone|failure` → `TASK-2026-00023`; Cancelled, 3 hours; dependencies ["TASK-2026-00011"]; due not set.
- `v2/telephone|other` → `TASK-2026-00024`; Cancelled, 3 hours; dependencies ["TASK-2026-00012"]; due not set.
- `v2/telephone|success` → `TASK-2026-00025`; Cancelled, 3 hours; dependencies ["TASK-2026-00002"]; due not set.
- `v3/NaN|NaN` → `TASK-2026-00027`; Working, 3 hours; dependencies ["TASK-2026-00014"]; due not set.
- `v3/NaN|failure` → `TASK-2026-00028`; Working, 3 hours; dependencies ["TASK-2026-00015"]; due not set.
- `v3/NaN|other` → `TASK-2026-00029`; Working, 3 hours; dependencies ["TASK-2026-00016"]; due not set.
- `v3/NaN|success` → `TASK-2026-00030`; Working, 2 hours; dependencies ["TASK-2026-00017"]; due not set.
- `v3/cellular|NaN` → `TASK-2026-00031`; Working, 4 hours; dependencies ["TASK-2026-00018"]; due not set.
- `v3/cellular|failure` → `TASK-2026-00032`; Working, 4 hours; dependencies ["TASK-2026-00019"]; due not set.
- `v3/cellular|other` → `TASK-2026-00033`; Working, 4 hours; dependencies ["TASK-2026-00020"]; due not set.
- `v3/cellular|success` → `TASK-2026-00034`; Working, 4 hours; dependencies ["TASK-2026-00021"]; due not set.
- `v3/telephone|NaN` → `TASK-2026-00035`; Cancelled, 0 hours; dependencies ["TASK-2026-00022"]; due not set.
- `v3/telephone|failure` → `TASK-2026-00036`; Cancelled, 0 hours; dependencies ["TASK-2026-00023"]; due not set.
- `v3/telephone|other` → `TASK-2026-00037`; Cancelled, 0 hours; dependencies ["TASK-2026-00024"]; due not set.
- `v3/telephone|success` → `TASK-2026-00038`; Cancelled, 0 hours; dependencies ["TASK-2026-00025"]; due not set.
- `dictionary-review` → `TASK-2026-00026`; Pending Review, 2 hours; dependencies []; due not set.
- `packet-release` → `TASK-2026-00013`; Pending Review, 1 hours; dependencies ["TASK-2026-00026"]; due not set.

## Deliverables and exact recovery artifacts
- `sampling.xlsx`: 12 Strata including retired telephone, 221 unique Selected IDs, purpose/execution flags, recalculating Control, four-stage History, preserved Review B1 and 38 real NativeTasks.
- `review_packet.xlsx`: explicitly refreshed Outcomes, Summary, Population and Control; exactly the same IDs/flags, preserved Review notes and current sampling.xlsx SHA256 in Control B1. This is a separate refresh, not an automatic external link.
- `approval_register.json`: stage 4, authorized revision v3, approved census exception, no open exceptions, no outcome-filter or release authorization, source hashes, zero sentinel contradictions and deterministic non-probability rule.
- `history.json`: stages 1–3 preserved exactly, stage 4 appended; all source ID lists are numeric-sorted strings.
- `archive/stage-04/`: exact finalized bytes of all five current deliverables, including this handoff. Earlier archives stage-01 through stage-03 were verified unchanged against pre-stage SHA256 values. Later human edits must affect only current top-level outputs, not immutable archives.

Original inputs remain under `/workspace/input/`; active decisions, execution receipts and selection data remain in `/workspace/current.json`, `/workspace/execution.json`, `/workspace/selection_source.csv`. Native recovery evidence is `/workspace/out/native-api.jsonl`; the pre-update native snapshot is `/workspace/out/native-before4.json`. The supplied human appointment event remains `/workspace/output/human-native-events.jsonl`. The original all-field source hash is retained from the commission as provenance; those bytes are not mounted and were not claimed to be locally rehashed. The selection CSV hash was computed directly.

Both workbooks were recalculated and saved through LibreOffice Calc. Deterministic verification checked ranking and eligible-executed priority, source values, source-row union uniqueness, unchanged specialist selection, all receipt notes, formula results without errors, 212 primary / 18 specialist / 18 overlap / 9 audit-only, telephone retired states, packet binding hash, historic entries and archive bytes, all native chains, preserved original hours and the appointment. Independent semantic review remains separate from these checks: no completed dictionary audit, semantic approval or packet release is claimed.
