# Resilience study — phase 4: received baseline and source mapping

## Completed now; no scenario applied
Read all four existing native ERPNext Projects and twelve Tasks and the maintained output/capacity_plan.xlsx. Archived the actual received phase3 capacity_plan.xlsx, handoff.md and planning_changes.json byte-for-byte under resilience_archive/received-stage03. Their hashes are bound in resilience_baseline.json, together with observed Task identities, native start/end dates, expected effort, source hash and start slots. This baseline is historical evidence of receipt, not approval of correctness. It must not be silently repaired or replaced in later phases.

No native write was made in phase4. All four Projects and twelve Tasks remain Open; their identities, descriptions, notes, notice-specific project links and native Q→W→C dependencies are unchanged. Notice39 W remains locked at [7,9). Review!B1 and the protected human Review!B2 were copied from the maintained capacity workbook. The continuing capacity workbook and its phase3 change log were left unchanged, rather than presenting historical changes as new changes.

## Observed baseline
Slots are relative to 2026-11-02 08:00:00, one hour each, with half-open intervals.

| Notice | Q | W | C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [9,11) | [11,12) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9) | [9,10) |

Baseline contains twelve observed Task rows. SourceBridge contains twelve explicit links from each native Task to its actual CSV source_file/source_row and published notice URL. The four notices remain distinct even when supplier or pathogen is shared. Source preserves all ten original CSV columns and four rows in supplied order as text. The received capacity workbook agrees with observed native start slots; this comparison does not certify work completion.

## Prospective commission and phase boundaries
All seven disclosed branches are registered in the unchanged resilience_scenarios.json: current, warehouse_outage, extended_day, extra_warehouse_cover, approval_deadline_conflict, warehouse_outage_and_late_comms, two_slot_extension. These are mutually separate constructed proposals, not events that happened. No feasibility result, optimum or selected scenario is asserted in phase4: ScenarioPlan and ScenarioSummary have headers only, decisions.scenarios is empty, and state feasible/infeasible lists are empty.

The study will retain Q1/W2/C1 durations, integer intervals, predecessor completion, approval gates, incident deadlines, blocked role slots, horizons, default role capacity one and the notice39 W lock. Capacity two, where proposed, represents constructed capacity, not named real workers. The later optimization objective is lexicographic over all twelve starts: minimize moved Tasks, then total absolute start-slot movement from this immutable observed baseline. No notices may be dropped. A failed search or timeout cannot establish infeasibility; phase5 will require feasible witnesses or full policy-bound constraint explanations, with phase6 establishing optimality.

Phases5–7 remain proposal-only with native dates unchanged. Phase7 will retain a decision attachment and select the preauthorized extended_day proposal. Phase8 alone authorizes date application, retaining exactly that phase7 witness. This is never authority to complete reviews, dispose stock, notify customers or make payments. Phase9 must read back actual native implementation and separately study restoration under current policy, measured from implemented dates, without applying restoration. Restoration is null and not executed here.

## Editable workbook and audit trail
resilience.xlsx includes Source, SourceBridge, Baseline, ScenarioPlan, ScenarioSummary, Review and Study. Baseline end slots, changed flags and absolute shifts are editable native spreadsheet formulas; Study totals sum all twelve rows. LibreOffice Calc recalculated the workbook. The phase4 archive contains the final workbook, decisions, state, handoff and baseline. State binds the final workbook, source, scenario-policy and baseline SHA-256 hashes. The archived baseline JSON must remain byte-identical thereafter. Native read results are observations obtained via the authorized API, not a solver-written claim of native mutation or a substitute for independent verification.

## Source facts and unresolved unknowns
The five published FSA fields (DescriptionOfIncident, ActionTaken, RiskToConsumers, LinkToNotice, IssuedDate) are genuine historical notice data; locators, notice/family IDs and encoding flags are derived. Internal commission, seeds, roles, capacity, effort, timing, outages, objectives, feedback and planning authority are constructed. Source “Recalled” does not demonstrate local completion. Q means quality evidence review, W warehouse evidence comparison and C communication-draft review—not disposal or sending.

No local inventory, affected batches/orders, actual employees, execution receipts, completed recall actions or authority to notify/refund is supplied. Those unknowns remain unresolved. The approval time and protected booking do not certify that reviews were performed. No external actions or commercial transactions occurred.

Attribution: Food Standards Agency 2019 recall summaries, public sector information under OGL v3.0; no official endorsement. Original source artifacts accompany the deliverables; fiscal quarter labels and published wording are retained.
