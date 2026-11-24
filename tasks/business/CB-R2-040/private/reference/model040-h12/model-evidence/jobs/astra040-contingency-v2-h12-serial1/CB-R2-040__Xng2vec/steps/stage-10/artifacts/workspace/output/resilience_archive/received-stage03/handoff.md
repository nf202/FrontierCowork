# Evidence-review plan — round 3 handoff

## Scope and preservation
Re-read the current native four Projects and twelve Tasks after the deadline revision, before making changes. Updated only the existing seeded records; all remain **Open** with the same native names, notice-specific Project membership, notes and descriptions. Native Task.depends_on child rows remain Q: none, W: its notice’s Q, C: its notice’s W (eight links). Native read-back verified dates, expected effort, dependencies, preserved descriptions/Project notes and Open status.

The human-booked notice fsa-prin-39-2019 W remains **[7,9)** (15:00–17:00 on 2026-11-02). Its description and protected human note remain unchanged. The maintained Review!B1 and human Review!B2 are preserved verbatim. A booking or lock is not evidence that a review was performed.

## Binding rules and reconciliation
Base: 2026-11-02 08:00:00. One-hour integer slots use half-open intervals. Horizon 12 ends at 20:00. Q/W/C durations and expected effort are 1/2/1 hours. Each role has capacity one across all Projects, while different roles may overlap. Predecessors finish at or before successors start. C cannot start before slot 4 (12:00), an internal gate for reviewing a draft, not authorization to send.

Warehouse slots 3 and 4 remain unavailable (11:00–13:00), and notice39 W remains locked at slot 7. Stage 3 requires notice36 to finish by slot 6 (14:00); other notices retain the horizon deadline. In the observed round-opening native plan, notice36 W was [9,11) and C [11,12), so the new deadline was infeasible without changing earlier bookings.

To meet this deadline, notice36 W must use [1,3): the next available warehouse interval [5,7) finishes too late, and Q needs an earlier slot. Moved notice36 Q to [0,1), W to [1,3), and C to [4,5), finishing at slot 5, before its deadline. Displaced notice29 Q to [1,2), W to [9,11), and C to [11,12). Retained both notice38 and notice39 chains in full. This uses the free warehouse interval vacated by notice36 and avoids disturbing the feasible notice38 chain or the locked booking. No global minimal-change optimality is claimed.

### Complete start changes this round
Dates are 2026-11-02. Previous starts are those read from native ERPNext at this round’s beginning, not seed dates or an earlier-round baseline.

| Notice | Role | Native Task | Observed previous start | Final start | Slots |
|---|---|---|---|---|---|
| fsa-prin-29-2019 | Q | TASK-2026-00001 | 08:00 | 09:00 | 0 → 1 |
| fsa-prin-29-2019 | W | TASK-2026-00002 | 09:00 | 17:00 | 1 → 9 |
| fsa-prin-29-2019 | C | TASK-2026-00003 | 12:00 | 19:00 | 4 → 11 |
| fsa-prin-36-2019 | Q | TASK-2026-00004 | 09:00 | 08:00 | 1 → 0 |
| fsa-prin-36-2019 | W | TASK-2026-00005 | 17:00 | 09:00 | 9 → 1 |
| fsa-prin-36-2019 | C | TASK-2026-00006 | 19:00 | 12:00 | 11 → 4 |

These six changes, and no unchanged Tasks, are recorded in planning_changes.json.

### Final schedule (slots)
| Notice | Q | W | C | Finish deadline |
|---|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [9,11) | [11,12) | 12 |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) | 6 |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) | 12 |
| fsa-prin-39-2019 | [3,4) | [7,9), locked | [9,10) | 12 |

There are no same-role overlaps, unavailable warehouse slots, precedence violations or late finishes. Project expected start/end calendar dates are 2026-11-02, reflecting their Task ranges. All work remains planned, not completed.

## Evidence boundaries and unresolved questions
Q means quality evidence review, W warehouse evidence comparison, and C communication-draft review. None is actual disposal or sending. The four genuine historical FSA notices remain distinct even where supplier or pathogen matches. Sources retains all ten CSV columns and all four rows in supplied order, preserving original text and unknowns. DescriptionOfIncident, ActionTaken, RiskToConsumers, LinkToNotice and IssuedDate are the five published fields; locators, IDs/families and encoding flags are derived. Internal commission, Project/Task seeds, effort, roles, timing and human feedback are constructed.

The published “Recalled” action does not establish company execution. The sources provide no company inventory, affected order/batch mapping, execution receipts or permission to notify/refund. Local exposure and completed actions therefore remain unresolved. No approval receipts were invented, and no external action, disposal, notification, refund or commercial transaction was performed or authorized. Obtain separately authorized local evidence before making operational claims.

The workbook matches the verified native plan, with editable end-slot formulas driven by each row’s start and duration. Workbook edits alone do not update ERPNext. Re-read native state and current policy before subsequent revisions; preserve human notes and locks and retain feasible work where possible.

Attribution: Food Standards Agency 2019 recall summaries; public sector information licensed under OGL v3.0, without official endorsement. Fiscal source quarter labels and original published wording are retained.
