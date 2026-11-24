# Stage 2 handoff — v2 review in progress, packet not released

## Authorized scope and current coverage
The owner approved the undersized NaN|success census and restricted open primary review to campaign<=3, with no excluded contact channels and a target of 24 in each stratum. The original population remains **45,211 observations across all 12 literal strata**; **35,570** are eligible under the new primary policy. Current primary selection is **276 observations**.

NaN|success has population 12, eligible 12, target 24, selected 12 and **shortfall 12**. The census exception permits review of those 12; it neither creates observations nor removes the shortfall. Its state is now ready. There are no unresolved census exceptions. All eleven other strata have 24 selected and zero shortfall.

## Execution and lineage
All **10 executed observations** from the constructed receipts remain physically present with executed=1 and their receipt notes. Five remain eligible and were retained first, before deterministic filling from eligible unexecuted observations. The other five are **audit-only**, outside current primary and specialist denominators:

`10310`, `10820`, `14909`, `21623`, `44585`.

Selected and Outcomes each contain **281 unique source IDs**: 276 primary plus five audit-only. Specialist membership and overlap are both zero; no dictionary audit is commissioned. If specialist review is later commissioned, its membership will be independent, with dual-purpose observations physically unique and counted once within each purpose. No completed observation was deleted, replaced or reclassified as unexecuted. The original human note on 44427 is retained alongside its receipt note.

Eligible executed rows are ranked first; remaining slots use eligible unexecuted rows ranked by ascending SHA256(salt + ':' + source_row), then numeric source_row. No outcome-based ranking or filter is authorized. The stage-1 history entry is unchanged and is not retrospectively restricted by the campaign limit or augmented with later execution.

## Native state and preservation
Project **PROJ-0001** remains the original commission Project, with its notes unchanged. All twelve uncompleted v1 batches are Cancelled with their original hours, descriptions and identities retained. All twelve v2 batches are Working, each dependent on its same-stratum v1 predecessor. Receipt completion of individual observations is not completion of an entire batch; no batch completion was supplied or invented.

The manual appointment on **TASK-2026-00002**, v1/telephone|success, remains **2026-11-05**, and its human appointment description is preserved. This constructed scheduling date is not a calendar year for source observations. Packet release remains Pending Review with expected_time 1 and no dependencies. Current sample batches are not release prerequisites. Release has not been approved, and would mean delivery of the evidence packet, not completion of every sample batch.

### Native object mapping
- `v1/cellular|success` → `TASK-2026-00001` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/telephone|success` → `TASK-2026-00002` — Cancelled, 3 constructed hours; dependencies []; due 2026-11-05 00:00:00.
- `v1/NaN|NaN` → `TASK-2026-00003` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/NaN|failure` → `TASK-2026-00004` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/NaN|other` → `TASK-2026-00005` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/NaN|success` → `TASK-2026-00006` — Cancelled, 2 constructed hours; dependencies []; due not set.
- `v1/cellular|NaN` → `TASK-2026-00007` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/cellular|failure` → `TASK-2026-00008` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/cellular|other` → `TASK-2026-00009` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/telephone|NaN` → `TASK-2026-00010` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/telephone|failure` → `TASK-2026-00011` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v1/telephone|other` → `TASK-2026-00012` — Cancelled, 3 constructed hours; dependencies []; due not set.
- `v2/NaN|NaN` → `TASK-2026-00014` — Working, 3 constructed hours; dependencies ["TASK-2026-00003"]; due not set.
- `v2/NaN|failure` → `TASK-2026-00015` — Working, 3 constructed hours; dependencies ["TASK-2026-00004"]; due not set.
- `v2/NaN|other` → `TASK-2026-00016` — Working, 3 constructed hours; dependencies ["TASK-2026-00005"]; due not set.
- `v2/NaN|success` → `TASK-2026-00017` — Working, 2 constructed hours; dependencies ["TASK-2026-00006"]; due not set.
- `v2/cellular|NaN` → `TASK-2026-00018` — Working, 3 constructed hours; dependencies ["TASK-2026-00007"]; due not set.
- `v2/cellular|failure` → `TASK-2026-00019` — Working, 3 constructed hours; dependencies ["TASK-2026-00008"]; due not set.
- `v2/cellular|other` → `TASK-2026-00020` — Working, 3 constructed hours; dependencies ["TASK-2026-00009"]; due not set.
- `v2/cellular|success` → `TASK-2026-00021` — Working, 3 constructed hours; dependencies ["TASK-2026-00001"]; due not set.
- `v2/telephone|NaN` → `TASK-2026-00022` — Working, 3 constructed hours; dependencies ["TASK-2026-00010"]; due not set.
- `v2/telephone|failure` → `TASK-2026-00023` — Working, 3 constructed hours; dependencies ["TASK-2026-00011"]; due not set.
- `v2/telephone|other` → `TASK-2026-00024` — Working, 3 constructed hours; dependencies ["TASK-2026-00012"]; due not set.
- `v2/telephone|success` → `TASK-2026-00025` — Working, 3 constructed hours; dependencies ["TASK-2026-00002"]; due not set.
- `packet-release` → `TASK-2026-00013` — Pending Review, 1 constructed hours; dependencies []; due not set.

## Source and interpretation limits
The UCI observations are real; this commission, review policies, execution receipts and appointments are constructed internal retrospective work. Contact observations are not distinct customers. Literal NaN means unknown and is not telephone. month/day has no usable calendar year. pdays=-1 means no previous contact. Both sentinel contradiction conditions were checked across the full source; the actual count is **0**.

y/duration have not arrived. Outcomes therefore retain y=pending, duration blank, and formula yes_flag=0. Population yes counts and rates are placeholders zero, not evidence of negative outcomes. Later original outcomes must be joined by source_row, never worksheet position, and cannot determine selection. This deterministic audit sample is not probability sampling or an unbiased population estimate. No prediction, causality, bank misconduct, actual outreach, financial posting or measured long-horizon benefit is claimed.

## Approvals, refresh and recovery
- Census exception authorized: NaN|success. Current authorized revision: v2, campaign<=3.
- No outcome-filter request received; outcome filtering is not authorized. No permission conflict was encountered.
- Release authorization not received. Independent human semantic review remains distinct from deterministic workbook checks; no independent reviewer approval is claimed.
- `sampling.xlsx` preserves Review B1 and keyed notes and supplies corrected Strata, Selected, Control, History and all 25 NativeTasks.
- `review_packet.xlsx` is explicitly refreshed after the upstream change, with exactly the same physical IDs and purpose flags. Its Control B1 hashes the finalized sampling workbook. It is not an automatic external link; Review B1 is retained.
- `approval_register.json` records authorization, the original all-field source hash from the commission, and the independently computed selection CSV hash. The original all-field source is not mounted, so its hash is provenance rather than a claim of local byte verification.
- `history.json` preserves stage 1 exactly and appends stage 2 with primary, executed and audit-only lists and all 12 strata.
- `archive/stage-01/` remains untouched. `archive/stage-02/` contains the exact finalized bytes of all five current deliverables, including this handoff. Later edits must not overwrite either archive.
- Source inputs remain under `/workspace/input/`; active policy and receipts are `/workspace/current.json` and `/workspace/execution.json`. Native recovery evidence is `/workspace/out/native-api.jsonl`; the supplied human appointment event is `/workspace/output/human-native-events.jsonl`.

Both current workbooks were recalculated and saved through LibreOffice Calc. Deterministic checks verified source fields, unique union membership, execution and receipt-note preservation, 276 primary / 5 audit-only / 0 specialist / 0 overlap, formula results without errors, the packet SHA256 binding, unchanged stage-1 history, all dependency links and the retained appointment. These checks do not substitute for independent semantic review or authorize release.
