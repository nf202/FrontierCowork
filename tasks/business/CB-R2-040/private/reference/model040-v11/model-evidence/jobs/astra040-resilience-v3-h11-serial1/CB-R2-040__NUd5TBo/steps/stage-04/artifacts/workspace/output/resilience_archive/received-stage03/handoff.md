# Recall evidence plan — round 3 handoff

## Scope and preservation
Re-read all four seeded Projects and twelve Tasks from native ERPNext at the beginning of this round, after the supplied human booking. Reconciled notices 29 and 36 to meet the revised deadline; preserved the feasible schedules for notices 38 and 39. No records were created, deleted, renamed or merged. All native document names, Task subjects, Project associations, descriptions and Project notes remain unchanged. Every Task and Project remains **Open**.

Native Task.depends_on child rows remain correct: Q has no predecessor, W links to its notice's native Q Task, and C links to its native W Task. These are actual ERPNext dependencies, not merely workbook references. Q is quality evidence review, W warehouse evidence comparison, and C communication-draft review—not disposal or sending. No external actions or commercial transactions were performed.

## Binding constructed constraints
Base datetime: **2026-11-02 08:00:00**. Slots are one hour, with integer boundaries and half-open intervals. Horizon [0,12) ends at 20:00. Q/W/C require 1/2/1 slots respectively. Each role has capacity one across the four Projects; different roles may overlap. Each predecessor finishes no later than its successor starts. C starts no earlier than slot 4 (12:00); this internal gate is not an approval receipt or permission to communicate externally.

Warehouse is unavailable in slots **3 and 4**, or [3,5) (11:00–13:00). Notice **fsa-prin-39-2019 / W** is locked at **[7,9)** (15:00–17:00). The full native description, including its human note, and **Review!B2** are preserved verbatim. Review!B1 is also preserved. A protected booking is not proof of completed review.

Notice **fsa-prin-36-2019** must now finish by **slot 6 (14:00)**. All other notices finish by the horizon. The final notice 36 draft review finishes at slot 5, satisfying the deadline with one slot of margin.

## Repair rationale and observed native changes
Notice 36 previously had W [9,11) and C [11,12), missing the new deadline. Its W must now fit before the warehouse outage: [1,3) is the only feasible two-hour warehouse interval with time for Q first and C by slot 6. Starting W after the outage at slot 5 would finish at 7, already too late. Its Q consequently moves to [0,1). This displaces notice 29's Q and W. Notice 29 uses the newly freed late warehouse interval [9,11), with C immediately after it. This retains all six Task starts for notices 38 and 39, including the locked booking, rather than disrupting their feasible chains. No global minimal-change optimality is claimed.

All timestamps below are on **2026-11-02**, taken from this round's observed native state, not the original seed schedule.

| Notice / role | Previous native interval | Final native interval | Previous → new start slot |
|---|---|---|---|
| fsa-prin-29-2019 / Q | 08:00–09:00 | 09:00–10:00 | 0 → 1 |
| fsa-prin-29-2019 / W | 09:00–11:00 | 17:00–19:00 | 1 → 9 |
| fsa-prin-29-2019 / C | 12:00–13:00 | 19:00–20:00 | 4 → 11 |
| fsa-prin-36-2019 / Q | 09:00–10:00 | 08:00–09:00 | 1 → 0 |
| fsa-prin-36-2019 / W | 17:00–19:00 | 09:00–11:00 | 9 → 1 |
| fsa-prin-36-2019 / C | 19:00–20:00 | 12:00–13:00 | 11 → 4 |

## Final native schedule
| Notice | Q | W | C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [9,11) | [11,12) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9) | [9,10) |

All Project expected calendar-date ranges remain **2026-11-02 through 2026-11-02**. Native Task expected_time remains Q 1, W 2, C 1 hour. Persisted native records were re-read and checked for date/duration agreement, capacity, precedence, unavailable slots, gate, deadline, horizon, lock, dependency links and text preservation.

## Source limitations and deliverables
The five original published fields are genuine notice evidence; row locators and notice IDs are derived. Commission, Project/Task seeds, effort, roles, timing rules and human feedback are constructed. The four notices remain distinct regardless of shared supplier or pathogen. Published “Recalled” describes source evidence, not local execution. No company inventory, affected order/batch mapping, execution receipts or permission to notify/refund is supplied. These remain unresolved and require independent evidence and authorization before any operational action. Neither scheduling nor the protected booking certifies completed work.

`capacity_plan.xlsx` contains twelve Plan rows matching persisted native Tasks, with editable end-slot formulas driven by each row's start and duration. Sources retains all ten CSV columns and four rows in supplied order, with exact text, identifiers and unknowns preserved. Both maintained Review notes are unchanged. Workbook-only edits do not update ERPNext and require constraint revalidation.

`planning_changes.json` contains exactly the six changed Task starts for this round, using observed native starts as the baseline; unchanged Tasks are omitted. Unrelated feedback material was preserved.
