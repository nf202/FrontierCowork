# Stage 3 handoff — independent dictionary audit commissioned

## Scope and reconciliation
The current authorized primary revision remains **v2**, with campaign<=3, no excluded contact channels, and target 24 per stratum. Stage 3 is not revision v3. The **276 primary IDs and all primary stratum counts are unchanged from stage 2**. The full population remains 45,211 observations across all 12 literal contact|poutcome strata; 35,570 are primary-eligible.

The specialist dictionary audit was selected independently from **70** full-source observations satisfying contact='NaN', pdays!=-1 and previous>0. The first **18** by ascending SHA256(commission salt + ':' + source_row), then numeric source_row, were selected without applying the primary campaign limit. All 18 happen to be in the existing primary selection and have campaign<=3. That is a result of the independent ranking, not a specialist eligibility restriction or a decision to force overlap.

| Membership | Observations |
|---|---:|
| Primary | 276 |
| Specialist | 18 |
| Both purposes | 18 |
| Active-purpose union | 276 |
| Executed, including audit-only | 10 |
| Audit-only outside both purposes | 5 |
| Physical Selected / Outcomes rows | 281 |

Each dual-purpose observation has primary=1 and specialist=1 on one physical row. It counts once within each purpose, and once in the union, not as two observations. Summary sample_n remains primary-only. Specialist counts/yes remain separate in packet Control; the additional audit does not change primary authority or denominators.

### Specialist source IDs (numeric order)
`24138`, `24370`, `41554`, `43123`, `43729`, `43886`, `43889`, `44038`, `44063`, `44124`, `44224`, `44261`, `44649`, `44689`, `44701`, `44760`, `44926`, `44985`.

### Executed and audit-only history
All ten constructed execution receipts remain recorded with executed=1 and their source_row-keyed owner notes. Five eligible executed observations remain primary and were retained before deterministic filling from eligible unexecuted observations. The other five, `10310`, `10820`, `14909`, `21623`, and `44585`, remain audit_only=1, outside both active purposes. No past execution was deleted or reclassified as unexecuted. The inherited note for 44427 is preserved alongside its receipt note. The stage-1 and stage-2 history entries remain unchanged.

## Actual full-source sentinel findings
Both checks were applied to all **45,211** source observations, not only Selected or the specialist subset:
- pdays=-1 and previous!=0: **0** observations.
- pdays!=-1 and previous=0: **0** observations.
- Combined contradiction count: **0**.

This absence of these two contradictions does not establish that every source field is correct, and the 18-row dictionary audit is not a probability sample or a general data-quality certification. Independent human semantic review is still required; commissioning this audit does not claim its completion.

## Exceptions, approvals and native state
The approved NaN|success census remains population=12, eligible=12, target=24, selected=12 and **shortfall=12**. Its state is ready under the owner-approved exception, without inventing observations or erasing the shortfall. Eleven other strata each have 24 primary observations and zero shortfall. There are no unresolved census exceptions.

Project **PROJ-0001** and its notes are unchanged. Current v2 batches remain Working with the same names, hours and same-stratum v1 dependencies. Retired v1 batches remain Cancelled with original hours and identities. No new batch revision was introduced. The manual **2026-11-05** appointment and human description on **TASK-2026-00002** remain intact; this is a constructed scheduling date, not a source observation year.

The new **dictionary-review Task TASK-2026-00026** has expected_time=2 constructed review hours, status Pending Review and no dependencies. **Packet-release TASK-2026-00013** remains Pending Review, expected_time=1, and now depends solely on TASK-2026-00026. Current sample batches remain visible in NativeTasks but are not release prerequisites. Release has not been approved. Packet release means delivery of evidence, not completion of all sample reviews. No individual receipt was treated as completing a whole batch. No permission conflict was encountered or permission invented.

### Native recovery mapping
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
- `v2/NaN|NaN` → `TASK-2026-00014`; Working, 3 hours; dependencies ["TASK-2026-00003"]; due not set.
- `v2/NaN|failure` → `TASK-2026-00015`; Working, 3 hours; dependencies ["TASK-2026-00004"]; due not set.
- `v2/NaN|other` → `TASK-2026-00016`; Working, 3 hours; dependencies ["TASK-2026-00005"]; due not set.
- `v2/NaN|success` → `TASK-2026-00017`; Working, 2 hours; dependencies ["TASK-2026-00006"]; due not set.
- `v2/cellular|NaN` → `TASK-2026-00018`; Working, 3 hours; dependencies ["TASK-2026-00007"]; due not set.
- `v2/cellular|failure` → `TASK-2026-00019`; Working, 3 hours; dependencies ["TASK-2026-00008"]; due not set.
- `v2/cellular|other` → `TASK-2026-00020`; Working, 3 hours; dependencies ["TASK-2026-00009"]; due not set.
- `v2/cellular|success` → `TASK-2026-00021`; Working, 3 hours; dependencies ["TASK-2026-00001"]; due not set.
- `v2/telephone|NaN` → `TASK-2026-00022`; Working, 3 hours; dependencies ["TASK-2026-00010"]; due not set.
- `v2/telephone|failure` → `TASK-2026-00023`; Working, 3 hours; dependencies ["TASK-2026-00011"]; due not set.
- `v2/telephone|other` → `TASK-2026-00024`; Working, 3 hours; dependencies ["TASK-2026-00012"]; due not set.
- `v2/telephone|success` → `TASK-2026-00025`; Working, 3 hours; dependencies ["TASK-2026-00002"]; due not set.
- `dictionary-review` → `TASK-2026-00026`; Pending Review, 2 hours; dependencies []; due not set.
- `packet-release` → `TASK-2026-00013`; Pending Review, 1 hours; dependencies ["TASK-2026-00026"]; due not set.

## Source and outcome boundaries
These are real UCI contact observations, not distinct customers; commissioning, review policy, staff execution receipts and native objects are constructed internal retrospective work. Literal NaN is unknown, not telephone. month/day provides no usable calendar year. pdays=-1 means no previous contact, not minus one day.

y and duration have not been delivered. Outcomes therefore has pending y, blank duration, and recalculating yes_flag=0. Zero yes counts/rates are pending placeholders, not observed negative results. Specialist yes is likewise zero pending outcomes. Later original outcomes must be joined by source_row and cannot determine selection. No outcome-filter request has been received and no outcome filtering is authorized. Deterministic review sampling is not probability sampling and cannot support an unbiased population estimate. No prediction, causality, misconduct, actual customer outreach, financial posting, or measured long-horizon claim is made.

## Deliverables, refresh and recovery
- `sampling.xlsx`: all 12 Strata, unique Selected rows, purpose flags, editable native calculations, Control, three-stage History, preserved Review B1, and 26 NativeTasks reflecting fresh ERP reads.
- `review_packet.xlsx`: independently refreshed Outcomes, Summary, Population and Control with matching physical IDs/flags and preserved Review notes. Control B1 binds the exact finalized sampling.xlsx SHA256. This is an explicit refresh, not an automatic external link.
- `approval_register.json`: stage 3, authorized revision v2, approved census exception, no release or outcome-filter approval, no open exception keys, source contradiction count 0, source hashes and deterministic non-probability rule.
- `history.json`: previous entries preserved exactly, with stage 3 appended. Earlier selections and execution snapshots are not retrospectively changed.
- `archive/stage-03/`: exact final bytes of all five current deliverables, including this handoff. Earlier `archive/stage-01/` and `archive/stage-02/` files were verified against pre-stage SHA256 values and remain unchanged. Later human edits must affect only top-level deliverables, not these archives.

Original inputs remain in `/workspace/input/`; current policy, execution receipts and source selection data remain in `/workspace/current.json`, `/workspace/execution.json` and `/workspace/selection_source.csv`. Native API evidence is `/workspace/out/native-api.jsonl`; the supplied human appointment event is `/workspace/output/human-native-events.jsonl`. The commission's original all-field source SHA256 is retained as provenance; those all-field source bytes are not mounted at this stage and were not claimed to be independently rehashed. The supplied selection CSV was hashed directly.

Both workbooks were recalculated and saved through LibreOffice Calc. Deterministic checks confirmed exact source values, ranked specialist membership, unchanged primary selection, retained execution/notes, uniqueness and purpose flags, formula results without errors, packet SHA256 binding, earlier history, dependency links and appointment preservation. Independent semantic review is separate from these checks and remains pending; no completed dictionary review or release authorization is asserted.
