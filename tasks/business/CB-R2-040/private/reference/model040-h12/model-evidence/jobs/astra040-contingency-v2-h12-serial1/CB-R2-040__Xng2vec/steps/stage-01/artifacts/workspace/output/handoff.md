# Evidence-review planning handoff

## Scope and preservation
Repaired the existing four Projects and twelve Tasks in ERPNext; all remain Open. Native names, Project notes and Task descriptions were preserved. Added eight native Task.depends_on links (W to Q; C to W); Q has none. Project date ranges are 2026-11-02. No records were created or removed. Read-back confirmed dates, effort, dependencies, notes and Open status. The workbook retains Review!B1 unchanged; no Review!B2 was supplied.

## Binding constructed rules
Base: 2026-11-02 08:00:00. One-hour integer slots, half-open intervals; horizon 12 (20:00). Q/W/C durations are 1/2/1 hours. Each role has capacity one across all Projects; different roles may overlap. Successors start at or after predecessor finish. Every C starts at slot 4 or later (12:00), an internal draft-review gate only. Supplied stage-1 policy has no locks, unavailable slots or incident deadlines; all work finishes by slot 10, within horizon. No approval receipt or completed review is inferred.

## Repair rationale and observed changes
At this round’s initial native read, every Q started at slot 0 (08:00), every W at slot 1 (09:00), and every C at slot 3 (11:00), with no dependency child rows. These bookings overfilled each role and placed C before the gate. Retained the first notice’s feasible Q and W bookings; staggered the others and delayed C to respect the gate and warehouse completion. The complete start-change list is in planning_changes.json. Times below are on 2026-11-02.

| Notice | Role | Observed native start | Final native start | Slots |
|---|---|---|---|---|
| fsa-prin-29-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 12:00:00 | 3 → 4 |
| fsa-prin-36-2019 | Q | 2026-11-02 08:00:00 | 2026-11-02 09:00:00 | 0 → 1 |
| fsa-prin-36-2019 | W | 2026-11-02 09:00:00 | 2026-11-02 11:00:00 | 1 → 3 |
| fsa-prin-36-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 13:00:00 | 3 → 5 |
| fsa-prin-38-2019 | Q | 2026-11-02 08:00:00 | 2026-11-02 10:00:00 | 0 → 2 |
| fsa-prin-38-2019 | W | 2026-11-02 09:00:00 | 2026-11-02 13:00:00 | 1 → 5 |
| fsa-prin-38-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 15:00:00 | 3 → 7 |
| fsa-prin-39-2019 | Q | 2026-11-02 08:00:00 | 2026-11-02 11:00:00 | 0 → 3 |
| fsa-prin-39-2019 | W | 2026-11-02 09:00:00 | 2026-11-02 15:00:00 | 1 → 7 |
| fsa-prin-39-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 17:00:00 | 3 → 9 |

## Evidence limits and next review
Q means quality evidence review; W means warehouse evidence comparison; C means communication-draft review, not disposal or sending. The four historical FSA notices remain distinct even where supplier or pathogen matches. Sources retains all ten CSV columns and all four rows in supplied order as text. The five published fields are genuine; locators, identifiers and encoding flags are derived. Commission, seeds, estimates, roles and timing are constructed. Published “Recalled” describes the notice, not completion by this company.
No company inventory, affected order/batch mapping, execution receipts or permission to notify/refund is provided. Local exposure and any completed action therefore remain unresolved. Obtain separately authorized local evidence before making operational claims; no external action, disposal, notification, refund or commercial transaction was performed or authorized. Workbook edits alone do not update ERPNext; re-read native bookings and current policy before any later revision, preserving human locks and notes.

Source attribution: Food Standards Agency 2019 recall summaries, public sector information under OGL v3.0; no official endorsement. Fiscal source quarter labels and original published wording are retained.
