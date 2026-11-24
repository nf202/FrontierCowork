# Recall evidence plan — round 2 handoff

## Native result and scope
Re-read all four seeded Projects and twelve Tasks after the human booking, then repaired only the affected notice 36 warehouse and draft-review dates. All native document names, Task subjects, Project associations, descriptions and Project notes are preserved. All records remain **Open**. Existing native dependency child rows are intact: Q has none, W depends on its notice's Q, and C depends on its W. No records were created, replaced or merged.

Q is quality evidence review; W is warehouse evidence comparison; C is communication-draft review. These are not disposal or sending tasks. No external action, notification, refund or commercial transaction was performed.

## Binding rules and protected booking
The constructed base is **2026-11-02 08:00:00**, with one-hour slots and half-open intervals. The horizon is [0,12), ending at 20:00. Q/W/C durations are 1/2/1 hours. Each role has capacity one across all four notices; different roles may overlap. Successors start no earlier than predecessor completion, and C starts no earlier than slot 4 (12:00). This internal review gate does not constitute permission to send or an approval receipt.

Warehouse slots **3 and 4** (11:00–13:00) are unavailable. Notice **fsa-prin-39-2019 / W** stays locked at **[7,9)** (15:00–17:00). Its complete native description, including the human note, and the exact human note in **Review!B2** are unchanged. Review!B1 is also unchanged. The booking is planned work, not proof of performance. No incident-specific deadlines are supplied, so the horizon applies to each notice.

## Changes from this round's observed native dates
| Notice / role | Observed native start → end | Final native start → end | Start slots |
|---|---|---|---|
| fsa-prin-36-2019 / W | 2026-11-02 11:00 → 13:00 | 2026-11-02 17:00 → 19:00 | 3 → 9 |
| fsa-prin-36-2019 / C | 2026-11-02 13:00 → 14:00 | 2026-11-02 19:00 → 20:00 | 5 → 11 |

Notice 36's former W interval used both unavailable slots. Moving it to [9,11) preserves notice 38's feasible warehouse interval [5,7) and notice 39's protected [7,9) booking. Notice 36's C moves to [11,12) to follow W. All other ten Task starts are unchanged, including the human booking. No global optimality claim is needed.

Final intervals:

| Notice | Q | W | C |
|---|---|---|---|
| fsa-prin-29-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-36-2019 | [1,2) | [9,11) | [11,12) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9) | [9,10) |

Each Project's native expected calendar-date range remains 2026-11-02 through 2026-11-02. Task expected_time remains 1/2/1 hours. Re-read persisted records were checked for capacity, unavailable slots, lock, precedence, gate, horizon, native dependencies and text preservation.

## Evidence limits and files
The four notices are distinct even where suppliers or pathogens match. The five original published fields are genuine notice evidence; row locators and identifiers are derived. Commission, seed records, effort, roles, timing rules and human feedback are constructed. Published “Recalled” does not certify local execution. No company inventory, affected order/batch mapping, execution receipts, or permission to notify/refund is provided. These remain unresolved and require independent evidence before operational action.

`capacity_plan.xlsx` retains all ten source CSV columns and four rows in supplied order with original text and unknowns unchanged. Plan has twelve rows matching persisted native Tasks and editable end-slot formulas driven by each row's start and duration. Workbook edits alone do not update ERPNext and require constraint revalidation. `planning_changes.json` lists exactly the two starts changed this round, using the observed native state after human booking as the baseline; unchanged Tasks are omitted. Existing unrelated feedback material was retained.
