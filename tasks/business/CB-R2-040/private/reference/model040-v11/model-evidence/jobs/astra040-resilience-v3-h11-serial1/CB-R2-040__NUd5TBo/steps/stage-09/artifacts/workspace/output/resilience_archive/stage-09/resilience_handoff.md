# Phase 9 — implementation reconciliation and unexecuted restoration study

## Current actual state: extended_day remains implemented
Reread all four Projects and twelve Tasks from native ERPNext through the authorized API. Actual starts, ends and expected_time agree exactly with the phase-7 frozen extended_day proposal and the phase-8 implementation. The two changes from the received native phase-3 baseline reconcile exactly to the archived phase-8 planning_changes.json. No additional native edits were made in phase 9; the current planning_changes.json is therefore **[]**.

| Notice / Task | Received phase3 / phase7 native interval | Phase7 authorized interval | Reread actual interval in phase9 |
|---|---|---|---|
| fsa-prin-29-2019 / W, TASK-2026-00002 | [9,11) | [10,12) | [10,12) |
| fsa-prin-29-2019 / C, TASK-2026-00003 | [11,12) | [12,13) | [12,13) |

All other ten Task starts remain as received. Slot 0 is 2026-11-02 08:00:00. The implemented notice29 W remains 18:00–20:00 and C remains 20:00–21:00 on that date; they have **not** been restored to earlier dates. All four Project date ranges remain 2026-11-02 through 2026-11-02. Every Task and Project remains Open. Identities, Task subjects, Project associations, native dependency child names and predecessor links, descriptions, Project notes and source references are intact. Ordinary modification timestamps on the two previously saved dependency rows are audit metadata, not changed dependency relationships.

Notice39 W stays locked at [7,9) (15:00–17:00), with its complete human description and Review!B2 preserved. Review!B1 is also preserved. This is a planning implementation, not a completed review, an execution receipt or evidence that a hypothetical outage occurred. The continuing capacity_plan.xlsx remains byte-identical to its phase-8 version and represents the actual implemented dates, not restoration dates.

## Separate restoration proposal — NOT EXECUTED
Optimized a prospective restoration under the disclosed **current** policy, measured from the twelve **reread implemented starts**, not from the phase-3 baseline. Current policy has horizon 12, warehouse capacity one, warehouse slots 3/4 unavailable, approval gate 4, notice36 deadline 6, Q1/W2/C1 durations, capacity one for other roles and the unchanged notice39 W lock. Slot 9 is not blocked under current policy. This is a separate counterfactual; it does not change which policy governed the approved implementation.

| Notice | Proposed Q | Proposed W | Proposed C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [9,11) | [11,12) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9) | [9,10) |

Proposed movements only: notice29 W start **10 → 9** and notice29 C start **12 → 11**. Both shift earlier by one hour; the other ten starts remain as implemented. The optimal objective is **[2 changed Tasks, 2 total absolute slot movement]**. This happens to reproduce the received schedule, but was optimized against actual implementation rather than copied as a restoration assumption. RestorationProposal.baseline_start_slot contains implemented starts (10 and 12 for these two Tasks), while Baseline remains the immutable received phase-3 schedule.

### Feasibility and optimality justification
The proposed warehouse intervals [1,3), [5,7), [7,9), [9,11) are nonoverlapping and avoid unavailable slots 3/4. Q and C intervals are each nonoverlapping within their role, every chain respects Q→W→C, all C starts meet gate 4, notice36 finishes at 5 before deadline 6, the notice39 lock remains intact, and every finish is within horizon 12.

For a lower bound, implemented C29 [12,13) exceeds current horizon 12 and must move. If W29 remained [10,12), its C could start no earlier than 12, still finishing outside the horizon. Therefore W29 must also move: at least two Task starts change. Integer starts imply each changed Task moves by at least one slot, so total absolute movement is at least two. The witness attains both lower bounds and is lexicographically optimal. The exhaustive finite-domain chain optimizer was also rerun under current policy with the actual implemented starts as its cost baseline; it returned the same optimum. No timeout or failed heuristic is used as a proof.

**No restoration dates were sent to ERPNext or copied into the continuing capacity workbook.** selected_scenario remains extended_day, implemented remains true, the phase-7 selected plan and all seven scenario entries are retained exactly, and restoration_is_executed remains false. Any future application of restoration would require separate authority; none is inferred here.

## Files, formulas and preserved history
resilience.xlsx retains Source, SourceBridge, Baseline, all ScenarioPlans/Summary, Review, the historical phase-7 DecisionAttachment and the twelve actual Implemented rows. Added a separately labeled twelve-row RestorationProposal with end/change/absolute-shift formulas and implemented-date baselines, RestorationSummary with complete-plan formula totals, and ImplementationReconciliation comparing received, authorized and observed starts. Native LibreOffice Calc recalculated the workbook. Formula totals agree with the JSON results; the reconciliation shows zero deviation from authorization and zero changes since phase 8. Workbook edits alone never update ERPNext and must be revalidated.

The original ten source columns and four source rows, identifiers, URLs, human notes and source-to-native mapping remain unchanged. resilience_baseline.json remains byte-identical to phase 4. Received-stage03 and stage-04 through stage-08 archives remain intact. Phase-9 workbook, decisions, state, handoff, baseline, continuing capacity workbook and empty actual change list are archived under stage-09. Source/policy/baseline/workbook hashes bind the final state. API read captures support reconciliation but local exports are not substitutes for independent native observation.

The following retained phase-8 report and historical phase-7/phase-6 attachments preserve the exact decision, all alternative proposals, optimality proofs and complete infeasible-branch explanations. Earlier references to restoration being pending describe those earlier phases; this phase-9 study above is now complete but remains unexecuted.

## Evidence and authority limits
The five original published FSA fields are real publisher facts; row locators and notice IDs are derived. Commission, scenario outages, capacity, effort, roles, deadlines, optimization objective, human feedback and date-planning authority are constructed. The seven branches remain mutually separate proposals, not a chronology of real incidents. Similar supplier or pathogen does not merge distinct alerts. Capacity two never implies actual named staff.

No local stock, affected batches/orders, employees or completed recall actions are supplied. Published “Recalled” is not a local execution receipt. No source authorizes stock disposal, notifications, refunds or payments. No reviews were marked complete, and no external communication or commercial transaction was performed. The implemented planning dates and unexecuted restoration do not resolve these source unknowns or certify operational work.

---

# Phase 8 — selected extended_day date plan implemented

## Actual native implementation
Applied exactly the phase-7 frozen extended_day proposal to the existing ERPNext Task documents through the authorized REST interface. No scenario was re-solved or substituted. All seven scenario records in decisions.json remain exactly as in phase 7; selected_scenario is extended_day and implemented is now true. This means **planning dates were implemented**, not that reviews were performed or an outage occurred.

Before editing, reread all sixteen native records and confirmed their dates and protected content still matched the received phase-3/phase-7 baseline. Applied only the two authorized Task date updates, successor first to maintain precedence during the edit. Reread all records afterward and verified exact agreement with the twelve frozen start slots, end dates and expected_time values.

| Native Task | Notice / role | Previous native interval | Actual final interval | Start change |
|---|---|---|---|---|
| TASK-2026-00002 | fsa-prin-29-2019 / W | 2026-11-02 17:00–19:00 | 2026-11-02 18:00–20:00 | 9 → 10 |
| TASK-2026-00003 | fsa-prin-29-2019 / C | 2026-11-02 19:00–20:00 | 2026-11-02 20:00–21:00 | 11 → 12 |

planning_changes.json records exactly these two actual start changes relative to the native state at phase 8 entry, which matched phase 7. All other ten starts remain unchanged. No Project update was necessary: every expected calendar-date range is still 2026-11-02 through 2026-11-02. Task expected_time remains Q1/W2/C1 hours. All four Projects and twelve Tasks remain Open.

Native identities, Task subjects, Project links, descriptions, Project notes, source references and dependency child identities/links are preserved. ERPNext updated modification timestamps on the two edited Tasks' existing dependency rows as part of the parent save; those audit timestamps are not dependency changes. The preserved links are Q with no predecessor, W depending on its native Q, and C depending on its native W. Notice39 W remains locked at [7,9) (15:00–17:00), and its complete protected description and Review!B2 note are unchanged. Review!B1 is also unchanged.

## Implemented schedule
Base datetime 2026-11-02 08:00:00; integer one-hour half-open intervals:

| Notice | Q | W | C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [10,12) | [12,13) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9) | [9,10) |

This implements extended_day's horizon 13, blocked warehouse slots 3/4/9, capacity one per role, approval gate 4, and notice36 deadline 6. All predecessors finish by successor start; all deadlines, lock, unavailability and horizon constraints were checked. Movement from the received baseline is [2 changed Tasks, 2 absolute slots]. The planning choice does not assert the hypothetical outage happened. Neither the internal review gate nor this date-planning approval permits sending, disposal, refunding or payment.

## Continuing files and archives
capacity_plan.xlsx now matches actual native dates and retains its original Sources rows and maintained Review notes. Its end slots remain editable formulas. resilience.xlsx retains the immutable twelve-row Baseline, all four optimal feasible ScenarioPlans, all seven ScenarioSummary entries, Source, SourceBridge, Review and the historical DecisionAttachment. Added Implemented with twelve reread native rows and formula-driven end/change/shift fields relative to the received baseline, plus complete-plan totals on ImplementationSummary. LibreOffice Calc recalculated both workbooks.

The phase-7 DecisionAttachment is intentionally retained as a historical authorization, including its then-current NOT IMPLEMENTED label; Implemented and this phase-8 report provide the current execution status. No historical artifact was silently revised. Phase-8 outputs, including the continuing capacity workbook and actual change list, are archived in stage-08. Received-stage03 and stages 04–07 remain untouched, and resilience_baseline.json remains byte-identical to phase 4. Local captures support reconciliation but do not replace trusted observation of native ERP facts.

Restoration remains null and unexecuted. Phase 9 must reread native state and study restoration under current policy measured from these implemented dates without applying it or silently returning native dates to the old plan. The following historical phase-7 decision attachment, including the phase-6 comparison, optimality proofs and all infeasible-branch explanations, is retained as supporting evidence. Its earlier implementation-status statements are dated historical facts, superseded by the phase-8 status above.

No local stock, batches, orders, real employees or completed recall actions have been supplied. Published notice evidence remains distinct from constructed planning assumptions; no external or commercial action was performed. All unresolved source limitations remain as detailed below.

---

# Phase 7 — decision attachment: extended_day

## Decision and authority boundary
The exact phase-6 optimal **extended_day** twelve-Task plan is now selected and authorized for subsequent **phase-8 date planning only** under the disclosed constructed preauthorization and the phase-7 instruction. It has **not been implemented**. No approval receipt, named approver, completed review or external action is invented. All native dates remain unchanged at this phase.

Selection is not a claim that this scenario occurred, nor that it dominates alternatives with different assumptions. The scenario extends the horizon to 13 and hypothetically blocks warehouse slots 3,4,9, while retaining warehouse capacity one, the slot-4 C gate, notice36 deadline 6, and notice39 W lock [7,9). Durations remain Q1/W2/C1. Both sources and unresolved local evidence are unchanged.

The precise twelve-Task plan below and decisions.json are frozen for phase 8. An equally optimal alternative must not be silently substituted during execution. All seven scenarios and their phase-6 optimal results or infeasibility explanations are retained. Selected scenario is extended_day; implemented is false; restoration is null and restoration_is_executed is false.

## Exact authorized plan (not yet native)
Base datetime: 2026-11-02 08:00:00. Intervals are integer half-open one-hour slots.

| Notice | Role | Native Task | Observed baseline start | Authorized interval |
|---|---|---|---:|---|
| fsa-prin-29-2019 | Q | TASK-2026-00001 | 1 | [1,2) |
| fsa-prin-29-2019 | W | TASK-2026-00002 | 9 | [10,12) |
| fsa-prin-29-2019 | C | TASK-2026-00003 | 11 | [12,13) |
| fsa-prin-36-2019 | Q | TASK-2026-00004 | 0 | [0,1) |
| fsa-prin-36-2019 | W | TASK-2026-00005 | 1 | [1,3) |
| fsa-prin-36-2019 | C | TASK-2026-00006 | 4 | [4,5) |
| fsa-prin-38-2019 | Q | TASK-2026-00007 | 2 | [2,3) |
| fsa-prin-38-2019 | W | TASK-2026-00008 | 5 | [5,7) |
| fsa-prin-38-2019 | C | TASK-2026-00009 | 7 | [7,8) |
| fsa-prin-39-2019 | Q | TASK-2026-00010 | 3 | [3,4) |
| fsa-prin-39-2019 | W | TASK-2026-00011 | 7 | [7,9) |
| fsa-prin-39-2019 | C | TASK-2026-00012 | 9 | [9,10) |

Only two date movements are authorized relative to the received and still-current native baseline:
- TASK-2026-00002, notice29 W: start 2026-11-02 17:00 → 18:00; end 19:00 → 20:00 (slots [9,11) → [10,12)).
- TASK-2026-00003, notice29 C: start 2026-11-02 19:00 → 20:00; end 20:00 → 21:00 (slots [11,12) → [12,13)).

All other ten Task starts are unchanged. Total objective is [2 changed Tasks, 2 absolute slot movement]. Project calendar dates remain 2026-11-02 through 2026-11-02. All four Projects and twelve Tasks must remain Open. Identities, native predecessor child rows, source associations, descriptions and human notes must remain intact. In particular notice39 W stays [7,9), with its full protected description and Review!B2 unchanged; Review!B1 is also unchanged. No booking certifies performed work.

## Phase-7 verification and custody
Read all native records again and compared dates, durations, identities, status, descriptions, Project notes and actual dependency child rows with the preserved received state. All match; no native write requests were made. Independently checked the frozen extended_day plan against its capacity, unavailable slots, duration, precedence, deadline, horizon and human-lock constraints. The historical capacity workbook, handoff and planning_changes.json remain byte-identical to the received phase-3 files. Baseline JSON remains byte-identical to phase 4. Earlier stage archives are untouched.

The editable resilience workbook retains all original source rows, the twelve-row Baseline, SourceBridge, all 48 feasible ScenarioPlan rows, seven ScenarioSummary rows and protected Review cells. Its additional DecisionAttachment sheet presents the exact selected plan, formula-driven end/change/shift fields and complete-plan totals. Source and policy hashes, immutable baseline hash and final workbook hash are bound by the JSON state. Phase-7 workbook, decisions, state, handoff and baseline are archived in stage-07. Local read captures are not independent evidence of ERP mutation; none is claimed.

The following phase-6 analysis is retained as a **historical supporting attachment**, including all infeasible-branch proofs and optimality justifications. Its statements that selection was pending describe phase 6; the phase-7 selection above now governs. No other scenario is authorized for execution. Phase 9 must retain the implemented selection and evaluate restoration under current policy from actual implemented dates without applying that counterfactual.

---

# Phase 6 — minimum-change optimal proposals

## Status, custody and objective
All seven disclosed scenarios remain separate prospective proposals. Four are feasible with lexicographically optimal twelve-Task plans; three are infeasible. No scenario is selected or implemented in phase 6. Native records were reread: every Project and Task remains Open and dates, durations, identities, dependencies, descriptions, Project notes and source associations are unchanged from the received native baseline. No native write requests were made. Notice39 W [7,9) remains locked in all witnesses. Review B1/B2 are unchanged and protected.

The immutable phase-4 baseline JSON and all received phase-3 artifacts are byte-identical. Archiving received work records history, not approval of correctness. Prior phase-4 and phase-5 evidence is retained in its archive, including the phase-5 nonoptimal extended_day witness. The continuing capacity_plan.xlsx, original handoff and historical planning_changes.json remain unchanged. No actual dates changed this phase.

The objective includes all twelve Tasks: first minimize the number whose start differs from the observed phase-3 baseline, then minimize the sum of absolute start-slot changes. It is not a weighted compromise between those priorities. Each proposed start is an integer; all durations, precedence, gates, deadlines, role capacity, unavailable slots, horizon and the lock are enforced before a plan is accepted.

## Optimal results and proposal comparison
| Scenario | Result | Optimal [changed Tasks, absolute shift] | Horizon | W capacity |
|---|---|---|---:|---:|
| current | Feasible | [0,0] | 12 | 1 |
| warehouse_outage | Infeasible | — | 12 | 1 |
| extended_day | Feasible | [2,2] | 13 | 1 |
| extra_warehouse_cover | Feasible | [1,2] | 12 | 2 |
| approval_deadline_conflict | Infeasible | — | 12 | 1 |
| warehouse_outage_and_late_comms | Infeasible | — | 13 | 1 |
| two_slot_extension | Feasible | [2,3] | 14 | 1 |

- **current:** retains the entire observed baseline. This branch does not include the hypothetical slot-9 warehouse outage and is not a remedy for that different proposal.
- **extended_day:** move only notice29 W from start 9 to 10, and C from 11 to 12. Their intervals become [10,12) and [12,13). All other ten starts stay baseline. This improves the archived phase-5 witness [3,14] to [2,2], without changing native dates or overwriting earlier evidence.
- **extra_warehouse_cover:** move only notice29 W from 9 to 7, overlapping locked notice39 W at [7,9) within hypothetical capacity two. All other eleven starts stay baseline. It moves fewer Tasks but requires extra constructed warehouse capacity, not an assertion about actual named workers.
- **two_slot_extension:** move only notice29 W from 9 to 10 and C from 11 to 13. C [13,14) avoids blocked slots 11/12. Compared with extended_day, this adds one more slot of absolute movement and a later horizon to accommodate the distinct late-comms outage.

The scenarios have different policies, so objective ranking does not authorize switching between them. The disclosed future preauthorization names extended_day, but selected_scenario remains null until phase 7 and execution remains prohibited until phase 8. No budget, employee availability or real-world benefit is inferred from these counts.

## Optimality method and independent lower bounds
Enumerated all integer Q/W/C start triples within each finite horizon for each of the four notices. Filtered local chains for Q1/W2/C1 duration, precedence, blocked slots, C approval gate, incident deadline and lock. Exhaustively searched combinations subject to per-slot role capacity. Branch-and-bound used accumulated lexicographic cost plus each remaining notice's independent minimum chain cost as an admissible lower bound, ignoring capacity conflicts only for that bound. Such relaxation cannot overestimate an attainable minimum. No timeout or failed heuristic was classified as infeasibility. Complete feasible witnesses and diagnostic node counts are retained in decisions.json.

The following lower bounds also certify the attained optima against this actual baseline:

1. **current [0,0]:** both objective quantities are nonnegative. A feasible baseline witness attains zero.
2. **extended_day [2,2]:** notice29 W at [9,11) intersects blocked slot 9 and must move. With only that Task changed, all other warehouse reviews occupy [1,3), [5,7), [7,9), the unavailable slots are 3,4,9, and Q29 ends at 2. No two-slot W29 fits before its unchanged C29 start 11. W29 [10,12) requires C29 to move as well. Thus at least two Tasks change; integer changed starts imply total movement at least two. The proposed two one-slot shifts attain both bounds.
3. **extra_warehouse_cover [1,2]:** W29 must change due to slot 9. With exactly one changed Task, C29 stays at 11. A one-slot earlier W start 8 still occupies blocked slot 9; a one-slot later start 10 finishes at 12, after unchanged C29 starts. Therefore movement must be at least two for the one-Task optimum. W29 start 7 is valid with W capacity two and attains that bound.
4. **two_slot_extension [2,3]:** W29 intersects blocked warehouse slot 9 and C29 starts in blocked communication slot 11; both must change. For exactly these two changes, other warehouse intervals remain [1,3), [5,7), [7,9); Q29 ends at 2, and W slots 3,4,9 are blocked. The earliest fitting W29 start is 10, a shift of at least one. C29 must follow W29 ending no earlier than 12, but slot 12 is also blocked; its earliest start is 13, a shift of at least two. Thus total movement is at least three for two changed Tasks, attained by the witness.

Base datetime is 2026-11-02 08:00:00 and each slot is one hour with half-open boundaries. The C gate is slot 4. Notice36 has deadline 6 except in approval_deadline_conflict (deadline 4). All feasible optimal plans retain its Q/W/C starts 0/1/4, and the human notice39 W booking stays 7–9. Draft-review approval timing is not a sending authorization or receipt of completed work.

## Complete infeasibility explanations
### warehouse_outage
Horizon 12, warehouse capacity one, blocked W slots 3,4,9. Each of the four distinct notices requires its own two consecutive W slots; no merging is allowed. W cannot start before slot 1 because its one-slot Q must finish first. W must finish by slot 11 to leave one C slot before horizon 12. The usable warehouse time within [1,11) splits into [1,3), [5,9), and [10,11). These windows fit at most one, two and zero two-slot W reviews respectively: at most three of the required four. The last single slot cannot be combined across a blocked slot because W is contiguous. The lock [7,9) and notice36 deadline do not increase this bound. Thus no complete plan exists regardless of ordering or objective.

### approval_deadline_conflict
Notice36 C has duration one and cannot start before slot 4. Its earliest possible finish is therefore slot 5, but its scenario deadline is slot 4. This contradiction is independent of all other bookings, capacity and ordering. Dropping the notice or treating approval as completed work would not resolve it lawfully.

### warehouse_outage_and_late_comms
Horizon 13, W capacity one, W blocked slots 3,4,9, and C blocked slots 11,12. Each C must therefore start at or before slot 10: starts at 11 and 12 are blocked and start 13 finishes outside the horizon. Every preceding W must finish by slot 10. With earliest W start 1, only [1,3) and [5,9) remain usable for contiguous two-slot W reviews before that cutoff; they fit at most three reviews total. Warehouse work at [10,12) cannot help because its successor C would start no earlier than 12, which is blocked, and 13 is outside the finish horizon. Four notices require four W reviews, so no complete plan exists. The locked notice39 booking and notice36 deadline are retained, not relaxed.

## Workbook and phase evidence
Source retains the ten original CSV columns and four rows in supplied order, with original strings/unknowns unchanged. SourceBridge links every native Task to its own published notice row and URL without merging alerts. Baseline retains twelve observed rows; ScenarioPlan retains twelve rows for each of the four feasible scenarios (48 total). ScenarioSummary includes all seven branches with blank movement totals for infeasible rows. Full optimal plans are retained in decisions.json.

End slots, changed flags and absolute movements are native formulas, and ScenarioSummary sums the complete corresponding plans. LibreOffice Calc recalculated the deliverable. On a disposable copy, every Baseline and ScenarioPlan start was increased by two and every duration by one; native Calc recalculated all row results and all movement summaries correctly. That test copy was not substituted for the delivered proposals. Start and duration inputs remain editable, but workbook-only edits do not update ERP and must be revalidated against policy.

Phase-6 workbook, decisions, state, handoff and byte-identical baseline are archived in resilience_archive/stage-06. Prior stage archives and received-stage03 are preserved. State hashes bind the source, scenario policy, baseline and final workbook; local exports do not prove native mutation. No mutation occurred.

## Publisher facts, assumptions and unresolved evidence
The five original published notice fields are real publisher evidence. Locators and notice IDs are derived. This resilience commission, roles, capacities, hypothetical outages, deadlines, effort, objectives, human feedback and date-planning authority are constructed internal requirements. Scenarios are not actual events. Supplier/pathogen similarity never merges distinct notices. Published “Recalled” is not local execution evidence. No local stock, affected batches/orders, actual employees or completed recall actions are supplied. There is no permission to dispose stock, notify customers, refund or pay. No external actions or commercial transactions were performed.

Phase 7 will retain the optimal counterfactuals and freeze the decision attachment. Phase 8 alone permits applying the exact preauthorized extended_day plan; equal-objective reselection during execution is not permitted. Phase 9 must reread actual native dates and study restoration under current policy measured from implementation without executing that counterfactual. Restoration remains null and unexecuted now. Bookings and protected notes do not prove reviews were performed.
