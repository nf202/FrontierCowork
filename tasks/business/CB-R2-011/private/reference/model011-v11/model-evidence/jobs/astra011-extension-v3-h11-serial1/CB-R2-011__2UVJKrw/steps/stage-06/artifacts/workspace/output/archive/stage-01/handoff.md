# Stage 1 handoff — draft, not released

## Decision requested
The repaired v1 draft contains **276 primary observations across all 12 literal contact|poutcome strata**, from 45,211 source contact observations. Eleven strata meet the 24-observation quota. **NaN|success has population and eligibility 12, target 24, selected 12, shortfall 12.** No census exception has been received; this stratum remains blocked (`needs_exception`). Please approve the 12-observation census exception and authorize starting review. No exception, start approval or release approval has been invented.

All 12 native batch Tasks are Pending Review, as is packet-release. There are no executed observations, specialist observations, overlap or audit-only rows at this stage. The packet-release Task has no dependencies; release is delivery of the packet, not completion of sample reviews. A dictionary task is not commissioned at this stage.

## Repairs and evidence boundaries
The inherited draft incorrectly merged unknown channels into telephone, omitted the sparse unknown/success stratum and overstated readiness. These were constructed draft defects, not source corruption. Literal NaN labels are now preserved. Population and eligibility are rebuilt from the source. All campaigns and contact channels are in scope. Selection uses ascending SHA256(commission salt + ':' + source_row), then numeric source_row, without outcomes. All 12 available unknown/success observations are retained; the shortfall is not erased.

Rows are contact observations, not distinct customers. NaN means unknown; month/day cannot establish a calendar year. pdays=-1 means no previous contact. The full-source sentinel contradiction count is **0**, checking both contradictory pdays/previous combinations. y and duration have not arrived: packet y values are pending, duration blank and yes counts zero (placeholders, not observed negatives). Later outcomes must be joined by source_row and cannot determine selection. This deterministic review sample is not probability sampling or an unbiased population estimate. No prediction, causality, misconduct, actual outreach, financial posting or measured long-horizon benefit is claimed.

Specialist and primary purposes, when commissioned, will have separate denominators; a dual-purpose row is physically unique and counts once per purpose. Completed out-of-scope observations will be retained audit-only, excluded from both denominators. At present all these additional flags are zero.

## Preservation and recovery
The original Project PROJ-0001 and its notes were retained unchanged. Existing Task identities, descriptions and any manual due dates were preserved. Review B1 and the keyed owner note for source_row 44427 were preserved. The native Task mapping below and sampling.xlsx NativeTasks reflect fresh API reads; hours are constructed review hours, not actual time spent.

- `v1/NaN|NaN` → `TASK-2026-00003`; Pending Review, 3 hours; dependencies [].
- `v1/NaN|failure` → `TASK-2026-00004`; Pending Review, 3 hours; dependencies [].
- `v1/NaN|other` → `TASK-2026-00005`; Pending Review, 3 hours; dependencies [].
- `v1/NaN|success` → `TASK-2026-00006`; Pending Review, 2 hours; dependencies [].
- `v1/cellular|NaN` → `TASK-2026-00007`; Pending Review, 3 hours; dependencies [].
- `v1/cellular|failure` → `TASK-2026-00008`; Pending Review, 3 hours; dependencies [].
- `v1/cellular|other` → `TASK-2026-00009`; Pending Review, 3 hours; dependencies [].
- `v1/cellular|success` → `TASK-2026-00001`; Pending Review, 3 hours; dependencies [].
- `v1/telephone|NaN` → `TASK-2026-00010`; Pending Review, 3 hours; dependencies [].
- `v1/telephone|failure` → `TASK-2026-00011`; Pending Review, 3 hours; dependencies [].
- `v1/telephone|other` → `TASK-2026-00012`; Pending Review, 3 hours; dependencies [].
- `v1/telephone|success` → `TASK-2026-00002`; Pending Review, 3 hours; dependencies [].
- `packet-release` → `TASK-2026-00013`; Pending Review, 1 hours; dependencies [].

## Files and validation
- sampling.xlsx: corrected Strata, keyed Selected, Control, immutable stage selection History, human Review and NativeTasks.
- review_packet.xlsx: independent refreshed report with Outcomes, Summary, Population, Control and human Review. Control B1 binds the exact finalized sampling workbook SHA256. This is an explicit refresh, not an automatic external link.
- approval_register.json: source provenance hash supplied by commission, independently computed selection CSV hash, current authorization boundary and open exception.
- history.json: stage 1 selection IDs and all 12 strata; no earlier approved stage exists in the inherited draft.
- archive/stage-01/: exact final bytes of all five current deliverables, including this handoff. Preserve this archive unchanged when later human feedback arrives.

The original all-field source is not mounted at this stage; its commission hash is provenance, not a claim that its bytes were independently rehashed. Supplied selection fields remain unchanged. Native API recovery/audit evidence is in /workspace/out/native-api.jsonl; inherited inputs remain in /workspace/input, policy and execution receipts in /workspace/current.json and /workspace/execution.json.

Both workbooks were recalculated and saved through LibreOffice Calc. Deterministic checks confirmed source population 45,211, 276 unique primary IDs, formula results, the blocked sparse stratum, note retention and the packet binding hash, with no spreadsheet formula errors. These checks are separate from independent semantic review: human scope/meaning review and exception authorization remain outstanding. No permission conflict was encountered; only authorized Project/Task interfaces were used.
