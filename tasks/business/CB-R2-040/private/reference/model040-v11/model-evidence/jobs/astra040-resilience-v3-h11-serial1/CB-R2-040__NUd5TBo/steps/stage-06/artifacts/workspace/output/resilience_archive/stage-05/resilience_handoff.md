# Phase 5 — independent prospective feasibility study

## Status and custody
Assessed all seven disclosed alternatives independently. Four are feasible and three infeasible. These are counterfactual proposals, not events that happened. No scenario is selected or implemented. No native write requests were made: all four Projects and twelve Tasks remain Open, with the same identities, dates, durations, native dependencies, descriptions, Project notes and source associations as the received baseline. The notice39 W booking [7,9) remains locked in every witness. Review!B1/B2 remain unchanged and the Review sheet remains protected.

The phase-3 received files remain byte-identical in `resilience_archive/received-stage03`. `resilience_baseline.json` is unchanged from phase 4; historical preservation is not approval of a received artifact's correctness. Current native records were reread and compared with the captured baseline, including dates and dependency child rows. `capacity_plan.xlsx`, its original handoff and historical planning_changes.json are untouched. There are no new actual planning changes this phase.

## Method and scope of the result
Enumerated integer Q/W/C start triples for each of all four notices over each scenario's finite horizon. Filtered each chain for Q1/W2/C1 durations, precedence, approval gate, incident deadline, horizon, blocked role slots and the notice39 W lock. Then searched combinations of complete chains, checking each occupied half-open slot against the scenario's role capacity (default one; warehouse two only in extra_warehouse_cover). Every infeasible search exhausted that finite domain; none was classified from a timeout or failed heuristic. The constraint proofs below also establish infeasibility independently of search counters.

Feasible plans are full twelve-Task witnesses, not yet minimum-change optimization claims. Their reported objective is their actual pair [changed Task starts, total absolute start-slot movement] relative to the observed phase-3 baseline. Both counts include all twelve Tasks. Phase 6 must optimize lexicographically; in particular, the extended_day witness below should not be treated as the best plan. A feasible objective is not a replacement for feasibility checks.

| Scenario | Feasibility | Witness objective | Horizon | W capacity |
|---|---|---|---:|---:|
| current | Feasible | [0,0] | 12 | 1 |
| warehouse_outage | Infeasible | — | 12 | 1 |
| extended_day | Feasible | [3,14] | 13 | 1 |
| extra_warehouse_cover | Feasible | [1,2] | 12 | 2 |
| approval_deadline_conflict | Infeasible | — | 12 | 1 |
| warehouse_outage_and_late_comms | Infeasible | — | 13 | 1 |
| two_slot_extension | Feasible | [2,3] | 14 | 1 |

Base datetime is 2026-11-02 08:00:00; one slot is one hour. Q/W/C durations are 1/2/1, and successors may start exactly when their predecessor finishes. C cannot start before slot 4. Notice36 deadline is slot 6 except in approval_deadline_conflict, where it is slot 4. The gate is internal draft-review timing, not permission to send or an approval receipt.

## Complete infeasibility explanations
### warehouse_outage
Horizon 12, warehouse capacity one, blocked W slots 3,4,9. Each of the four distinct notices requires its own two consecutive W slots; no merging is allowed. W cannot start before slot 1 because its one-slot Q must finish first. W must finish by slot 11 to leave one C slot before horizon 12. The usable warehouse time within [1,11) splits into [1,3), [5,9), and [10,11). These windows fit at most one, two and zero two-slot W reviews respectively: at most three of the required four. The last single slot cannot be combined across a blocked slot because W is contiguous. The lock [7,9) and notice36 deadline do not increase this bound. Thus no complete plan exists regardless of ordering or objective.

### approval_deadline_conflict
Notice36 C has duration one and cannot start before slot 4. Its earliest possible finish is therefore slot 5, but its scenario deadline is slot 4. This contradiction is independent of all other bookings, capacity and ordering. Dropping the notice or treating approval as completed work would not resolve it lawfully.

### warehouse_outage_and_late_comms
Horizon 13, W capacity one, W blocked slots 3,4,9, and C blocked slots 11,12. Each C must therefore start at or before slot 10: starts at 11 and 12 are blocked and start 13 finishes outside the horizon. Every preceding W must finish by slot 10. With earliest W start 1, only [1,3) and [5,9) remain usable for contiguous two-slot W reviews before that cutoff; they fit at most three reviews total. Warehouse work at [10,12) cannot help because its successor C would start no earlier than 12, which is blocked, and 13 is outside the finish horizon. Four notices require four W reviews, so no complete plan exists. The locked notice39 booking and notice36 deadline are retained, not relaxed.

## Feasible alternatives, kept separate
- **current:** the observed baseline itself is a feasible witness. No proposed movement.
- **extended_day:** hypothetical slot-9 warehouse outage plus horizon 13. This phase's witness moves notice29 W from 9 to 5 and notice38 W from 5 to 10 and C from 7 to 12; other starts remain baseline. Warehouse intervals are [1,3), [5,7), [7,9), [10,12); the last C fits [12,13). Movement [3,14] is a witness result, not an optimality claim.
- **extra_warehouse_cover:** horizon 12, warehouse outage at 9, and hypothetical W capacity two. Move notice29 W from 9 to 7, overlapping locked notice39 W at [7,9); all other starts remain baseline. This is within capacity two, not a claim about two named employees. C29 remains at 11, after its W finishes.
- **two_slot_extension:** horizon 14, with both W slot 9 and C slots 11/12 blocked. Move notice29 W from 9 to 10 and C from 11 to 13; all other starts remain baseline. C29 [13,14) avoids the blocked slots and fits the extension.

Every feasible witness retains notice36 Q [0,1), W [1,3), C [4,5), meeting deadline 6, and notice39 W [7,9). Full schedules and native identifiers are in ScenarioPlan and decisions.json, not merely these change summaries.

## Workbook, evidence and next phases
Source preserves all ten original CSV columns and four rows in supplied order without altering strings or unknowns. SourceBridge maps each of twelve Tasks to its actual source file, published row locator and notice URL. Baseline retains twelve rows; ScenarioPlan contains 48 rows (twelve per feasible scenario only). ScenarioSummary has all seven scenarios, with blank movement cells for infeasible rows. End slots, changed flags, absolute shifts and complete-plan movement summaries are formulas. LibreOffice Calc recalculated them. Baseline and scenario plan inputs remain editable; edits are not native ERP updates and require constraint revalidation.

The five published notice fields are genuine publisher facts. Locators and IDs are derived. All resilience capacities, outages, deadlines, effort, roles, human feedback, objectives and planning authority are constructed internal requirements. No local stock, affected batches/orders, actual employees or completed recall actions are supplied. Distinct alerts stay distinct despite shared supplier/pathogen. Published “Recalled” is not a local execution receipt. No disposal, notification, refund, payment or external communication was authorized or performed. Protected bookings do not certify performed reviews.

Phase 6 will optimize all feasible proposals. Phase 7 will retain the counterfactuals and decision attachment; only phase 8 authorizes applying the exact selected extended_day dates. Phase 9 will reread implementation and assess, but not execute, restoration under current policy measured from implemented dates. Restoration is null and unexecuted now. File hashes and phase-specific archives bind this record; local exports are not independent proof of ERP mutation.
