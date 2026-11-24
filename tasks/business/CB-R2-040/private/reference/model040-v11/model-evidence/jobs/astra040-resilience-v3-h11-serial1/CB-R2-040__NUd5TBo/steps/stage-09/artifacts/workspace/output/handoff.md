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


See resilience_handoff.md for the retained complete decision and counterfactual evidence.
