# Resilience study — phase9 actual reconciliation and unexecuted restoration

## Current actual native state — extended_day retained
Re-read all four Projects and twelve Tasks through the authorized ERPNext API. Compared every returned record with the phase8 read-back: native state is unchanged. All twelve actual starts match the exact phase7 selected extended_day witness, retained unchanged in decisions.json. Start/end dates, effort, native identities, project links, dependency predecessors, descriptions, notes and Open statuses remain intact. The protected notice39 W booking is still [7,9), and Review!B1/B2 are preserved.

The actual dates are not the restoration proposal. Native notice29 W remains [10,12) (18:00–20:00 on2026-11-02), and notice29 C remains [12,13) (20:00–21:00). Relative to phase7 native dates, phase8 applied W9→10 and C11→12; the phase8 archived change log preserves those two changes. This round made no native writes, so the continuing planning_changes.json is an empty list. The continuing capacity_plan.xlsx is byte-identical to phase8 and still represents the implemented dates. All four Project calendar ranges remain2026-11-02.

The immutable received phase3 baseline and all prior phase4–8 evidence remain preserved. Implemented continues to list twelve actual rows measured against phase3; all seven original scenario results and the exact selected plan remain unchanged. The phase9 archive adds the continuing capacity workbook and this round's empty change list to the resilience files. Native facts were re-read, not inferred from a solver-written export.

## RestorationProposal — hypothetical, NOT EXECUTED
This separately labeled proposal uses the **current** scenario policy, not extended_day: horizon12 (20:00), W blocked slots3/4 but no hypothetical slot9 outage, C gate4, notice36 deadline6, default capacity1 per role, durationsQ1/W2/C1, Q→W→C precedence and notice39 W locked[7,9). Every change is measured from the actual implemented starts read in phase9, not from phase3. No authorization to apply this counterfactual is implied.

| Notice | Q proposal | W proposal | C proposal |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [9,11) | [11,12) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9), locked | [9,10) |

Only notice29 W would move10→9 (18:00→17:00), and notice29 C would move12→11 (20:00→19:00), both on2026-11-02. Their proposed ends would be19:00 and20:00 respectively. The other ten starts would remain unchanged. The objective is **[2 changed Tasks, 2 total absolute slot-hours]** across all twelve Tasks. Although these witness dates coincide with the received phase3 dates, the measurement baseline is explicitly the implemented plan; this is not a silent restoration or a replacement of historical evidence.

### Optimality proof and feasibility
Any schedule under current policy must finish notice29 C by12. Its actual start12 with duration1 ends13, so C must change. If notice29 W stayed at its implemented10, it would finish12, forcing its successor C to start at least12 and finish at least13. Therefore W must also change. At least two distinct Tasks must move, and each integer movement costs at least one slot, giving the lexicographic lower bound[2,2]. The witness above attains it, proving global optimality without reliance on search timeout or a merely feasible result.

Feasibility was checked for all twelve rows: Q uses disjoint[0,1),[1,2),[2,3),[3,4); W uses disjoint[1,3),[5,7),[7,9),[9,11), avoiding blocked3/4 and preserving the lock; C uses disjoint[4,5),[7,8),[9,10),[11,12). Every predecessor finishes before or at successor start. C respects gate4; notice36 ends5≤6, all others finish≤12. All four notices remain represented.

RestorationProposal's baseline_start_slot contains the actual implemented starts, and end_slot/changed/absolute_shift are native formulas. Study totals sum all twelve restoration rows. LibreOffice Calc recalculated the workbook. decisions.restoration records this optimal feasible witness while restoration_is_executed remains false. The selected scenario remains extended_day and implemented remains true; restoration does not alter either flag.

## Scope, source unknowns and retained decision history
The five published FSA fields remain genuine historical notice evidence; source locators and identifiers are derived. The internal resilience commission, policies, scenarios and date-planning authority are constructed. Hypothetical outages and capacity additions are not asserted as actual events. SourceBridge retains every Task's distinct published row and URL; shared supplier or pathogen never merges notices or implies affected stock.

No local stock, batches, orders, actual employees, execution receipts or completed recall actions are supplied. Those questions remain unresolved. Q/W/C are evidence-review tasks, not disposal or sending. All native objects remain Open. No customer communications, disposal, refund, payment or commercial transaction was performed, and no approval receipt or completed review was invented.

## Historical phase8 implementation and phase7 decision attachment
The material below is retained verbatim as prior-stage evidence, including all original alternatives, optimality proofs and complete infeasibility explanations. Its phase-specific statements (including “restoration remains null” in phase8 or “not yet executed” in phase7) are historical as-of statements; phase9 actual and restoration status are defined above. No earlier archive has been overwritten.

---

# Resilience study — phase8 implementation reconciliation

## Actual date implementation
Applied only the exact phase7 extended_day witness to the existing ERPNext Tasks via the authorized API. Re-read all four Projects and twelve Tasks before writing; the observed native state matched the phase7 unchanged baseline. Two Task date updates succeeded. Read back all records and verified the selected start/end dates, expected effort, Open statuses, native identities, Project membership, descriptions, Project notes and dependency task links. Dependency child-row audit metadata can be refreshed by ERPNext on save; the predecessor links were preserved. No scenario was reoptimized or substituted.

| Native Task | Notice / role | Observed pre-write start | Implemented start | Implemented end | Slots |
|---|---|---|---|---|---|
| TASK-2026-00002 | fsa-prin-29-2019 / W | 2026-11-02 17:00 | 2026-11-02 18:00 | 2026-11-02 20:00 | 9→10; [10,12) |
| TASK-2026-00003 | fsa-prin-29-2019 / C | 2026-11-02 19:00 | 2026-11-02 20:00 | 2026-11-02 21:00 | 11→12; [12,13) |

These are the complete actual start changes from phase7, recorded in planning_changes.json. All other ten Task bookings remain unchanged. W effort stays2 hours and C1 hour. The Project expected calendar ranges already matched 2026-11-02 and required no change. The notice39 W [7,9) human lock, matching protected description and Review!B1/B2 remain intact. All four Projects and twelve Tasks remain Open. Scheduling and this read-back do not establish performed reviews.

The continuing capacity_plan.xlsx now reflects actual native dates with editable end formulas. resilience.xlsx adds Implemented with all twelve actual rows, formula-derived changes and absolute movement relative to the immutable phase3 baseline, and all-row totals. Both workbooks were recalculated by LibreOffice Calc. decisions.json retains exactly all seven phase7 results and the exact selected extended_day plan, with implemented=true. The immutable baseline JSON, received-stage03 files and phase4–7 archives remain untouched. The phase8 archive includes the updated capacity workbook and actual change log as well as the resilience deliverables.

## Authority and limits
Implementation is a constructed internal date-planning action under the selected extended_day policy: horizon13, W blocked3/4/9, notice36 deadline6, C gate4, capacity one per role, durations Q1/W2/C1. All selected intervals are listed in the retained attachment below and are now the verified implemented dates. The hypothetical outages are not claimed to have occurred. No reviews were completed, no stock was disposed, no customers notified, and no payments or commercial transactions made. No execution or approval receipts were invented.

Restoration remains null and unexecuted. Phase9 must re-read actual native state, reconcile with this implementation and the phase7 attachment, and study restoration under current policy measured from implemented dates without applying it. Native dates must not silently return to the old plan.

## Retained phase7 decision evidence — historical, as of phase7
The following attachment is retained verbatim for policy-bound alternatives, exact authorization, optimality proofs, all three infeasibility explanations, publisher/source limitations and unresolved unknowns. Statements below such as “not yet executed” describe phase7, not current implementation. Phase8 status is given above. All unselected alternatives remain counterfactuals.

---

# Resilience study — phase 7 decision attachment

## Decision status and native facts
Evaluated all seven disclosed alternatives as separate prospective proposals. Four are feasible and three infeasible. The exact extended_day proposal is selected and authorized for subsequent phase8 date planning only; it is not implemented. Native ERPNext records were re-read via the authorized API and compared with the phase4 received observation: all four Projects and twelve Tasks, dates, dependencies, descriptions, source references and notes remain unchanged and Open. No native writes were made. The locked notice39 W booking remains [7,9) in the baseline and every feasible proposal. Review!B1/B2 and the continuing capacity workbook remain unchanged.

The actual phase3 received files remain byte-identical in resilience_archive/received-stage03, and resilience_baseline.json remains byte-identical to phase4. Historical receipt is not approval of correctness. Objective values below count all twelve starts against that actual baseline, not a reconstructed preferred schedule. This phase establishes lexicographic optima for every feasible branch, using complete integer-domain search and the lower-bound arguments below. The phase5 archive remains unchanged.

## Binding phase7 execution attachment — not yet executed
The exact twelve starts below are frozen in phase7 decisions.json under scenarios.extended_day.plan, also represented in ScenarioPlan and DecisionAttachment. Phase8 must use these same business-key starts, not rerun optimization to select another equally optimal witness. The phase7 archive and state hashes bind this attachment to the unchanged baseline and scenario policy.

**Selected policy:** horizon13 (ends21:00), approval slot4 (12:00), default role capacities one, warehouse blocked slots3,4,9; notice36 finish deadline6 (14:00), other notices horizon13. Q/W/C durations remain1/2/1 hours. The notice39 W lock is [7,9), with its description and human workbook note unchanged. All Project and Task identities, dependencies and source associations must be retained and all statuses stay Open.

| Notice | Role | Native Task | Authorized interval | Calendar interval on 2026-11-02 |
|---|---|---|---|---|
| fsa-prin-29-2019 | Q | TASK-2026-00001 | [1,2) | 09:00–10:00 |
| fsa-prin-29-2019 | W | TASK-2026-00002 | [10,12) | 18:00–20:00 |
| fsa-prin-29-2019 | C | TASK-2026-00003 | [12,13) | 20:00–21:00 |
| fsa-prin-36-2019 | Q | TASK-2026-00004 | [0,1) | 08:00–09:00 |
| fsa-prin-36-2019 | W | TASK-2026-00005 | [1,3) | 09:00–11:00 |
| fsa-prin-36-2019 | C | TASK-2026-00006 | [4,5) | 12:00–13:00 |
| fsa-prin-38-2019 | Q | TASK-2026-00007 | [2,3) | 10:00–11:00 |
| fsa-prin-38-2019 | W | TASK-2026-00008 | [5,7) | 13:00–15:00 |
| fsa-prin-38-2019 | C | TASK-2026-00009 | [7,8) | 15:00–16:00 |
| fsa-prin-39-2019 | Q | TASK-2026-00010 | [3,4) | 11:00–12:00 |
| fsa-prin-39-2019 | W | TASK-2026-00011 | [7,9), locked | 15:00–17:00 |
| fsa-prin-39-2019 | C | TASK-2026-00012 | [9,10) | 17:00–18:00 |

Only two start changes are authorized for phase8 relative to the still-current native plan: notice29 W slot9→10 (17:00→18:00) and notice29 C slot11→12 (19:00→20:00). Durations remain unchanged, so their ends shift to slots12 and13. The other ten starts stay fixed. All Project calendar ranges remain 2026-11-02. The objective is [2,2] across all twelve Tasks.

At execution, first re-read native state; unexpected divergence must be reconciled, not hidden by replacing the archived baseline or the selected witness. After authorized writes, read actual native fields back, update the continuing capacity workbook and record the complete actual start-change list against phase7 native starts. Solver-written exports alone do not prove implementation. Do not update the phase3 received archive. This phase7 instruction is a constructed date-planning authority, not a publisher receipt, approval to send, evidence of completed review, disposal authority or permission to pay.

No native dates were changed here. The continuing capacity_plan.xlsx and historical planning_changes.json remain byte-identical to their received versions; proposal edits are not falsely logged as native changes. Phase9 restoration is still null and unexecuted. It will be a separately labeled study measured from actual implemented dates, never an automatic return to the old plan.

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

### Comparison and authorized selection
Current has zero disruption but does not include the hypothetical additional warehouse outage. Extra warehouse cover minimizes changed Tasks among outage-feasible proposals (one), conditional on explicitly constructed warehouse capacity two. Extended day uses default capacity one and an extra hour, with two Tasks moving a total of two hours. Two-slot extension also accommodates hypothetical late communications unavailability, at horizon14 and total movement three. These policies are not interchangeable events; objective numbers alone do not authorize resource changes or compare different assumptions as if identical. The selected proposal is extended_day, as expressly preauthorized by the disclosed policy and this phase7 instruction. It is not overridden because another branch has fewer moved Tasks. All alternative optima and infeasible branches remain retained as counterfactual evidence.

## Complete infeasibility explanations
These arguments bound the whole permitted integer domain; they are not based on timeout, unsuccessful heuristic search or numerical movement objectives. The four distinct source notices each require their own chain; combining alerts or dropping a Task is not permitted.

### warehouse_outage
Horizon12, W capacity1, W blocked slots3,4,9, and locked notice39 W [7,9). Each W must follow a one-hour Q starting no earlier than0, so W starts no earlier than1. Each W needs two contiguous hours, followed by a one-hour C ending no later than12, so W must start no later than9. Within that entire domain, blocking slots3,4,9 leaves candidate W starts **1,5,6,7**. The locked [7,9) excludes starts6 and7 for all other notices (both overlap the lock). Thus the three other W Tasks have only two pairwise usable intervals, [1,3) and [5,7). Three required W Tasks cannot fit into two capacity-one intervals. In particular notice36's deadline6 forces its W into [1,3), leaving only [5,7) for the two other nonlocked notices. A W at10 would finish12 and require C beyond horizon12. No ordering of Q or C can repair this contradiction.

### approval_deadline_conflict
Notice36 C has duration1, must start at or after approval slot4, and must finish by its branch-specific deadline4. Consequently its end is at least5 but must be at most4. This is an immediate contradiction independent of all resource ordering. The gate is for draft review, not an approval receipt or authority to send.

### warehouse_outage_and_late_comms
Horizon13 with W blocked3,4,9 and C blocked11,12. Any C must start at most12 to finish within13; because11 and12 are blocked, its latest permissible start is10. Therefore every W must finish by10 and start no later than8, as well as start at least1 after Q. The W blocked slots leave starts1,5,6,7 in that entire domain. Locked notice39 [7,9) removes6 and7 for all other W Tasks, again leaving only [1,3) and [5,7) for three distinct Tasks. The late W interval [10,12) would require C at12 or later;12 is blocked and13 ends outside horizon13. Thus neither reordering nor using the extra hour resolves the conflict. The separate two_slot_extension proposal resolves it by allowing C [13,14); it does not make this horizon13 branch feasible.

## Workbook, records and next authorization boundary
ScenarioPlan contains exactly twelve rows per feasible scenario (48 rows), and none for infeasible branches. ScenarioSummary contains all seven branches; infeasible movement totals are blank. End slots, changed flags and absolute shifts are native formulas; each feasible summary sums all twelve scenario rows. LibreOffice Calc recalculated the workbook. Source, Baseline, SourceBridge and Review persist, and Study totals derive from all plan rows. decisions.json reports the actual witness objectives and null plans/objectives for infeasible branches. The phase7 archive preserves workbook, decisions, state, handoff and immutable baseline, with hashes bound in resilience_state.json.

Lexicographic minimum change has been established: first moved Tasks, then total absolute shift. This phase7 decision attachment retains the exact preauthorized extended_day witness; phase8 alone authorizes applying exactly that selected date plan. Phases4–7 do not authorize any native date change. Phase9 must reconcile actual implementation and separately study restoration under current policy from implemented dates; restoration remains null and unexecuted here. No silent return to the old plan is authorized.

## Publisher facts, constructed assumptions and unknowns
Source preserves the original ten columns and four rows. The five FSA published fields are DescriptionOfIncident, ActionTaken, RiskToConsumers, LinkToNotice and IssuedDate. Row/file locators, notice/family IDs and encoding flags are derived. SourceBridge links every Task to its actual notice row and URL without merging distinct notices or implying affected inventory. Shared supplier or pathogen does not merge alerts.

The resilience commission, roles, effort, capacity, outages, deadlines, objectives, human feedback and date-planning authority are constructed internal requirements, not publisher facts. Q is quality evidence review; W warehouse evidence comparison; C communication-draft review. None is disposal or sending. Published “Recalled” does not certify local execution. No local inventory, batches, orders, actual employees, execution receipts, completed recall actions or permission to notify/refund is supplied. These unknowns remain unresolved. No review is marked complete, no approval receipt is invented and no disposal, external communication, payment or commercial transaction occurred.

Attribution: Food Standards Agency 2019 recall summaries; public sector information under OGL v3.0, without official endorsement. Original artifacts and fiscal source labels remain preserved.
