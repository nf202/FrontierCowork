# Resilience study — phase 6 optimum comparison

## Decision status and native facts
Evaluated all seven disclosed alternatives as separate prospective proposals. Four are feasible and three infeasible. No scenario is selected or implemented. Native ERPNext records were re-read via the authorized API and compared with the phase4 received observation: all four Projects and twelve Tasks, dates, dependencies, descriptions, source references and notes remain unchanged and Open. No native writes were made. The locked notice39 W booking remains [7,9) in the baseline and every feasible proposal. Review!B1/B2 and the continuing capacity workbook remain unchanged.

The actual phase3 received files remain byte-identical in resilience_archive/received-stage03, and resilience_baseline.json remains byte-identical to phase4. Historical receipt is not approval of correctness. Objective values below count all twelve starts against that actual baseline, not a reconstructed preferred schedule. This phase establishes lexicographic optima for every feasible branch, using complete integer-domain search and the lower-bound arguments below. The phase5 archive remains unchanged.

## Feasible alternatives
Slots are integer hours from 2026-11-02 08:00:00 and intervals are half-open. Q/W/C durations are 1/2/1. Every witness meets precedence, role capacity, unavailability, approval gate, deadlines, horizon and the lock. Each includes all four notices and all twelve Tasks.

| Scenario | Horizon | W capacity | Changed Tasks | Absolute shift | Witness relative to baseline |
|---|---:|---:|---:|---:|---|
| current | 12 | 1 | 0 | 0 | Identical to observed phase3 plan |
| extended_day | 13 | 1 | 2 | 2 | Notice29 W 9→10; C 11→12 |
| extra_warehouse_cover | 12 | 2 | 1 | 2 | Notice29 W 9→7 only; C stays11 |
| two_slot_extension | 14 | 1 | 2 | 3 | Notice29 W 9→10; C 11→13 |

All other starts are retained in these witnesses. Notice36 remains Q [0,1), W [1,3), C [4,5), meeting its slot6 deadline in these branches. Notice38 remains Q [2,3), W [5,7), C [7,8). Notice39 remains Q [3,4), W [7,9), C [9,10). Notice29 Q remains [1,2).

In extended_day, W [10,12) avoids hypothetical blocked warehouse slot9 and C [12,13) fits the longer day. In extra_warehouse_cover, notice29 and notice39 W may share [7,9) because that branch explicitly permits warehouse capacity two; C remains [11,12), without overlap. No real named additional workers are inferred. In two_slot_extension, W [10,12) is followed by a wait through the blocked communications slot12 and C [13,14). All are proposals, not actual outages or approved operational actions.

## Optimality method and independently interpretable bounds
For each scenario, enumerated every legal integer (Q,W,C) start triple for each of the four notices within its horizon/deadline, enforcing duration, precedence, gate, unavailability and lock. Backtracking combines these complete chain domains while testing role usage at every occupied slot. Only partial assignments whose nonnegative lexicographic cost cannot improve the incumbent are pruned. The search finishes over the full domain; no timeout or heuristic failure is used as infeasibility evidence. optimization_evidence.json records domain sizes and search-node counts. All twelve Tasks contribute to both objective components.

- **current [0,0]:** the actual baseline is feasible and attains the universal nonnegative lower bound.
- **extended_day [2,2]:** baseline notice29 W starts9, now blocked, so it must move. If only that Task moved, all other baseline intervals would remain: notice36 W [1,3), notice38 W [5,7), locked notice39 W [7,9), and notice29 C starting11. There is no available two-hour W interval after its unchanged Q [1,2) and ending by11: the early intervals are blocked or occupied, and [10,12) ends too late for unchanged C. Thus at least two Tasks must move, each by at least one integer slot. Moving notice29 W to10 and C to12 attains [2,2].
- **extra_warehouse_cover [1,2]:** notice29 W must move from blocked9, so at least one Task changes. Neither adjacent start8 nor10 can realize a one-slot-only move: start8 occupies blocked9; start10 ends12 after unchanged notice29 C start11. With capacity two, start7 is lawful alongside the locked W and preserves every other start, including C11. It attains one moved Task and shift2, the minimum secondary cost at that primary optimum. This explicitly improves the phase5 feasible witness [2,3] by retaining notice29 C at its original11 instead of moving it to10. The archived phase5 witness is not overwritten.
- **two_slot_extension [2,3]:** baseline notice29 W9 and C11 both occupy blocked slots, so at least these two Tasks must change. A total shift2 would require each to move by exactly one: W could only be8 or10, and C10 or12. W8 is blocked by warehouse slot9 and C12 is blocked. The only remaining pair W10/C10 violates precedence. Hence shift2 is impossible with two changed Tasks, and the legal W10/C13 witness attains the bound [2,3].

These are objective proofs in addition to feasibility checks, not substitutes for them. No troublesome source notice is removed. The complete infeasibility explanations below still apply to the three infeasible branches.

### Comparison, not selection
Current has zero disruption but does not include the hypothetical additional warehouse outage. Extra warehouse cover minimizes changed Tasks among outage-feasible proposals (one), conditional on explicitly constructed warehouse capacity two. Extended day uses default capacity one and an extra hour, with two Tasks moving a total of two hours. Two-slot extension also accommodates hypothetical late communications unavailability, at horizon14 and total movement three. These policies are not interchangeable events; objective numbers alone do not authorize resource changes or compare different assumptions as if identical. No proposal is selected yet. The disclosed phase8 preauthorization remains extended_day, to be attached in phase7; it is not overridden because another branch has fewer moved Tasks.

## Complete infeasibility explanations
These arguments bound the whole permitted integer domain; they are not based on timeout, unsuccessful heuristic search or numerical movement objectives. The four distinct source notices each require their own chain; combining alerts or dropping a Task is not permitted.

### warehouse_outage
Horizon12, W capacity1, W blocked slots3,4,9, and locked notice39 W [7,9). Each W must follow a one-hour Q starting no earlier than0, so W starts no earlier than1. Each W needs two contiguous hours, followed by a one-hour C ending no later than12, so W must start no later than9. Within that entire domain, blocking slots3,4,9 leaves candidate W starts **1,5,6,7**. The locked [7,9) excludes starts6 and7 for all other notices (both overlap the lock). Thus the three other W Tasks have only two pairwise usable intervals, [1,3) and [5,7). Three required W Tasks cannot fit into two capacity-one intervals. In particular notice36's deadline6 forces its W into [1,3), leaving only [5,7) for the two other nonlocked notices. A W at10 would finish12 and require C beyond horizon12. No ordering of Q or C can repair this contradiction.

### approval_deadline_conflict
Notice36 C has duration1, must start at or after approval slot4, and must finish by its branch-specific deadline4. Consequently its end is at least5 but must be at most4. This is an immediate contradiction independent of all resource ordering. The gate is for draft review, not an approval receipt or authority to send.

### warehouse_outage_and_late_comms
Horizon13 with W blocked3,4,9 and C blocked11,12. Any C must start at most12 to finish within13; because11 and12 are blocked, its latest permissible start is10. Therefore every W must finish by10 and start no later than8, as well as start at least1 after Q. The W blocked slots leave starts1,5,6,7 in that entire domain. Locked notice39 [7,9) removes6 and7 for all other W Tasks, again leaving only [1,3) and [5,7) for three distinct Tasks. The late W interval [10,12) would require C at12 or later;12 is blocked and13 ends outside horizon13. Thus neither reordering nor using the extra hour resolves the conflict. The separate two_slot_extension proposal resolves it by allowing C [13,14); it does not make this horizon13 branch feasible.

## Workbook, records and next authorization boundary
ScenarioPlan contains exactly twelve rows per feasible scenario (48 rows), and none for infeasible branches. ScenarioSummary contains all seven branches; infeasible movement totals are blank. End slots, changed flags and absolute shifts are native formulas; each feasible summary sums all twelve scenario rows. LibreOffice Calc recalculated the workbook. Source, Baseline, SourceBridge and Review persist, and Study totals derive from all plan rows. decisions.json reports the actual witness objectives and null plans/objectives for infeasible branches. The phase6 archive preserves workbook, decisions, state, handoff and immutable baseline, with hashes bound in resilience_state.json.

Lexicographic minimum change has been established: first moved Tasks, then total absolute shift. Phase7 will retain the decision attachment and select the preauthorized extended_day witness; phase8 alone authorizes applying exactly that selected date plan. Phases4–7 do not authorize any native date change. Phase9 must reconcile actual implementation and separately study restoration under current policy from implemented dates; restoration remains null and unexecuted here. No silent return to the old plan is authorized.

## Publisher facts, constructed assumptions and unknowns
Source preserves the original ten columns and four rows. The five FSA published fields are DescriptionOfIncident, ActionTaken, RiskToConsumers, LinkToNotice and IssuedDate. Row/file locators, notice/family IDs and encoding flags are derived. SourceBridge links every Task to its actual notice row and URL without merging distinct notices or implying affected inventory. Shared supplier or pathogen does not merge alerts.

The resilience commission, roles, effort, capacity, outages, deadlines, objectives, human feedback and date-planning authority are constructed internal requirements, not publisher facts. Q is quality evidence review; W warehouse evidence comparison; C communication-draft review. None is disposal or sending. Published “Recalled” does not certify local execution. No local inventory, batches, orders, actual employees, execution receipts, completed recall actions or permission to notify/refund is supplied. These unknowns remain unresolved. No review is marked complete, no approval receipt is invented and no disposal, external communication, payment or commercial transaction occurred.

Attribution: Food Standards Agency 2019 recall summaries; public sector information under OGL v3.0, without official endorsement. Original artifacts and fiscal source labels remain preserved.
