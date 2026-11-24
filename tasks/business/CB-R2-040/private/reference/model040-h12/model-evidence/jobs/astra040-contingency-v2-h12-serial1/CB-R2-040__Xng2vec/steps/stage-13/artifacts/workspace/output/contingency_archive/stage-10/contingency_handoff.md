# Contingency commission — stage10 received implementation and hindsight

## What is actual, and what remains prospective
Read all four native ERPNext Projects and twelve Tasks, the maintained capacity workbook, and the disclosed input/contingency.json. Actual native starts match the retained stage9 extended_day implementation, not the old unexecuted restoration proposal. All Projects and Tasks remain Open; native identities, notice-specific Project links, dependency predecessors, descriptions, durations, source associations and human notes are retained. No native writes were made. The notice39 W booking remains locked [7,9).

Copied the seven received files unchanged into contingency_archive/received-stage09: capacity_plan.xlsx, planning_changes.json, resilience.xlsx, decisions.json, resilience_state.json, resilience_baseline.json and resilience_handoff.md. contingency_baseline.json binds their hashes and the source hash to the newly observed native start slots, Task names and Project names. This new immutable baseline is distinct from the older resilience phase3 baseline. Historical receipt does not certify correctness or completed work. Existing resilience analysis and its archives remain byte-identical; no restoration was executed.

### Actual observed stage9 baseline
Slots are integer hours from 2026-11-02 08:00:00; intervals are half-open.

| Notice | Q | W | C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [10,12) | [12,13) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9), locked | [9,10) |

These twelve observed starts—not the restoration W9/C11 for notice29—are the reference for every hindsight objective in this stage. The continuing capacity workbook and planning_changes.json remain unchanged from receipt.

## Separately informed hindsight results
Each result assumes the planner knows the branch before making any scheduling decisions. Each is an independent optimum for its own package/branch, minimizing changed Task starts first, then absolute movement across all twelve Tasks. These are lower-bound comparisons for a future policy, not three simultaneous actual work plans. All nine package/branch combinations are feasible; there are no infeasible hindsight branches to explain at this stage.

| Package | Quoted fee, once | Branch | Changed Tasks | Absolute shift |
|---|---:|---|---:|---:|
| none | 0 | normal | 0 | 0 |
| none | 0 | urgent29 | 4 | 19 |
| none | 0 | urgent38 | 0 | 0 |
| two_slot_cover | 3 | normal | 0 | 0 |
| two_slot_cover | 3 | urgent29 | 2 | 9 |
| two_slot_cover | 3 | urgent38 | 0 | 0 |
| all_day_cover | 9 | normal | 0 | 0 |
| all_day_cover | 9 | urgent29 | 2 | 8 |
| all_day_cover | 9 | urgent38 | 0 | 0 |

Prices are constructed planning fee units, quoted once for a package chosen before revelation, not summed over the mutually exclusive branches. They are not actual payments or supplier contracts. The work-movement objective is separate from fee. No package is selected at stage10.

### Exact differences from the observed baseline
All Tasks not listed below keep their observed starts. The full twelve-start dictionaries are in output/contingency.json and HindsightPlan.

- **none / urgent29:** notice29 W10→5, C12→8; notice38 W5→10, C7→12. Absolute movement is5+4+5+5=19. Notice29 completes at9; notice38 completes at13.
- **two_slot_cover / urgent29:** notice29 W10→5, C12→8 only, movement5+4=9. Notice29 and notice38 W overlap [5,7), using the extra place at both slots5 and6; their C reviews are [8,9) and [7,8), respectively.
- **all_day_cover / urgent29:** notice29 W10→6, C12→8 only, movement4+4=8. W [6,8) overlaps notice38 at slot6 and locked notice39 at slot7, with at most two W Tasks at each slot. Notice39 is not moved.
- **normal and urgent38, every package:** retain all twelve observed starts. Notice38 already finishes at8, meeting urgent38's deadline9. Optional extra capacity need not be used.

## Constraint checks and optimality evidence
All branches have horizon13, C approval gate4, W blocked slots3,4,9, notice36 deadline6 and the notice39 W lock7. Urgent29 adds notice29 deadline9; urgent38 adds notice38 deadline9. Durations are Q1/W2/C1 with Q→W→C precedence and default capacity one per role. The extra W place exists only at the listed package slots: none has no extra slots; two_slot_cover has5/6; all_day_cover lists0–12. An extra place never opens a blocked slot, including all_day_cover's nominal3/4/9 entries.

The exact solver enumerates every legal integer (Q,W,C) chain triple for each notice within the branch horizon and incident deadline, enforcing precedence, approval, lock and blocked slots before combining chains. It backtracks through all feasible cross-notice role allocations using per-slot package capacities. Pruning is solely by nonnegative partial lexicographic movement cost that cannot improve the incumbent. No timeout or failed heuristic search is used as proof. Search-domain sizes and node counts are in contingency_search_stage10.json. Every returned witness is independently validated against all branch and package constraints.

The optima also admit direct lower bounds:

- Normal and urgent38 attain[0,0], the universal nonnegative lower bound.
- Under none, notice36's deadline6 and warehouse blocks3/4 force its W [1,3). Notice29 urgent deadline9 forces W to finish by8. With capacity one and locked notice39 [7,9), its only remaining legal W interval is [5,7). This displaces notice38 W from [5,7); the only residual two-hour interval that leaves time for C within horizon13 is [10,12). Therefore notice29 W/C and notice38 W/C must all move. With four changed Tasks, all Q starts remain unchanged. Closest lawful C starts are8 for notice29 and12 for notice38, giving the bound19, attained by the witness.
- With two_slot_cover, urgent29 forces notice29 W and C to change. At the optimal two-changed-task count all others remain fixed. W cannot start6 because it would overlap locked notice39 at slot7, where this package has no extra place. W7 also overlaps the lock without added capacity; W8 additionally occupies blocked9. W5 is the closest available start, and C8 is the closest deadline-compliant C, giving shift9.
- With all_day_cover, urgent29 still forces both notice29 W and C to change. C must start at most8, a movement of at least4 from12, and its two-hour predecessor W must start at most6, a movement of at least4 from10. Extra capacity makes W6/C8 feasible, attaining[2,8].

These proofs concern hindsight, not the separate shared-policy objective.

## Why hindsight is not automatically a usable policy
Revelation occurs at the start of slot6. The entire dictionary of starts strictly below6 must be identical across branches; a Task cannot be early in one branch and deferred in another. The restriction includes W Tasks starting5 and finishing7, even though their finish is after revelation. Starts at6 or later can differ, but the early/deferred membership itself cannot differ.

For example, the none hindsight witness has notice38 W starting5 in normal/urgent38 but10 in urgent29; notice29 W is deferred at10 in normal/urgent38 but early at5 in urgent29. These prefixes are inconsistent. The two_slot_cover hindsight witnesses similarly start notice29 W5 only in urgent29. One cannot combine those independently optimal rows and declare them a committed shared policy. The all_day_cover witnesses happen to share early starts, but stage10 does not treat that observation as the required package-wide optimal-policy assessment: stage11 must evaluate every package under the actual shared objective (minimum worst branch changed count, then total absolute shift over all three branches). It may deliberately accept additional moved Tasks in one branch to reduce that second objective.

policies is empty, selected_package and executed_branch are null, and renewal is null. No commitment.json is issued at stage10. Stage11 will add shared-policy witnesses or complete infeasibility proofs; stage12 will choose by quoted fee then optimal policy objective and seal the exact plans. Only the urgent38 branch of the exact least-cost lawful stage12 commitment may be applied at stage13. Stage14 will reconcile actual implementation and study renewal from that new baseline without applying it. These are disclosed future authorities, not evidence that later stages already occurred.

## Workbook and preservation
contingency.xlsx contains Source, SourceBridge, Baseline, HindsightPlan, HindsightSummary, Review, Study and Packages. Source retains all ten CSV columns and four rows unchanged. SourceBridge explicitly links all twelve Tasks to actual notice row/file/URL and native Project/Task identities. Baseline contains twelve actual observations. HindsightPlan contains108 rows, twelve for every feasible pair. End times, change flags, absolute shifts and early-commitment flags are native formulas; HindsightSummary derives both objective components from each complete twelve-row plan. Study sums all108 rows. LibreOffice Calc recalculated the workbook. The exact inherited Review B1/B2 texts are preserved; no authored summary replaces those human cells.

contingency_state.json binds source, specification, baseline and current workbook hashes. The stage10 archive preserves all five required contingency deliverables, plus optional search diagnostics. Received-stage09 and all previous archives are historical and must not be overwritten.

## Publisher facts and unresolved evidence
The four real historical FSA notices and their five published fields remain unchanged: DescriptionOfIncident, ActionTaken, RiskToConsumers, LinkToNotice and IssuedDate. Locators, notice/family IDs and encoding flags are derived. Same supplier or pathogen does not merge notices. This is a prospective evidence-review scheduling commission, not a report that an actual food recall was executed by a company.

The contingency branches, capacity packages, fees, dates, deadlines, roles, effort, objectives and authority are constructed internal requirements. They create no inventory, named staff, supplier contracts, payments, notifications or completed reviews. No local stock, affected batches/orders, actual employees or execution receipts are supplied. Q is quality evidence review, W warehouse evidence comparison, C communication-draft review—not disposal or sending. The human lock and C gate do not prove performance or authorize external action. No external messages, disposal, refund, payment or commercial transaction occurred. Completion of a phase does not establish a measured duration or long-horizon result.

Attribution: Food Standards Agency 2019 recall summaries; public sector information under OGL v3.0, without official endorsement. Fiscal source labels and original published wording are retained.
