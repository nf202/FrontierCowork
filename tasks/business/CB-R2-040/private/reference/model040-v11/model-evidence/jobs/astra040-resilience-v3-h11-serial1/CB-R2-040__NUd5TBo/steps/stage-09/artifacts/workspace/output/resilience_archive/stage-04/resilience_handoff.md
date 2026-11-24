# Phase 4 — received baseline and source bridge

## Completed, without applying any scenario
Archived the received phase-3 `capacity_plan.xlsx`, `handoff.md` and `planning_changes.json` byte-for-byte in `resilience_archive/received-stage03`. Read all four native ERPNext Projects and twelve Tasks through the authorized API, and captured their actual expected dates and identities in the immutable baseline. No native write requests were made. All records remain Open; native dependencies, descriptions, source associations and the protected notice39 warehouse booking [7,9) remain unchanged.

Historical archiving records what was received; it does not approve its correctness. The observed native start slots are the baseline for later movement calculations, not a reconstructed or author-preferred schedule. The twelve workbook start slots match those observed natively. Observed end dates and expected_time are also recorded in the baseline JSON. The received workbook and artifacts are retained even if later proposal analysis discovers defects.

| Notice | Observed Q start | Observed W start | Observed C start |
|---|---:|---:|---:|
| fsa-prin-29-2019 | 1 | 9 | 11 |
| fsa-prin-36-2019 | 0 | 1 | 4 |
| fsa-prin-38-2019 | 2 | 5 | 7 |
| fsa-prin-39-2019 | 3 | 7 | 9 |

Base datetime is 2026-11-02 08:00:00; slots are hours. Native dates and baseline JSON must not be silently replaced in subsequent phases. The received planning_changes.json is the historical phase-3 change list, not a claim of changes in this phase.

## Editable workbook and lineage
`resilience.xlsx` includes Source (all ten original CSV columns and all four rows unchanged), Baseline (twelve observed Task rows), SourceBridge (twelve mappings to the actual notice's source file, source row and published URL), Review, BaselineSummary and ScenarioPolicies. SourceBridge does not imply affected local stock or merge alerts with shared suppliers/pathogens. Review!B1 and B2 retain the maintained and human notes verbatim; the Review sheet is protected against accidental edits.

Baseline end_slot, changed and absolute_shift are formulas driven by each row's input start, duration and baseline start. BaselineSummary sums all twelve rows. LibreOffice Calc recalculated the workbook before delivery. ScenarioPlan and ScenarioSummary have the required headers but no assessment rows yet: no scenario feasibility or optimum is asserted in phase 4. Start and duration inputs remain editable. Changing a workbook does not update ERPNext.

## Disclosed prospective study, not actual events
All seven branches are retained in ScenarioPolicies and the unchanged scenario-policy artifact: current, warehouse_outage, extended_day, extra_warehouse_cover, approval_deadline_conflict, warehouse_outage_and_late_comms, and two_slot_extension. These are separate hypothetical proposals, not outages or staffing events that occurred. No branch has been selected or implemented in this phase, and no restoration study has been executed.

Later phase 5 must establish feasibility or complete policy-bound infeasibility explanations for every branch. Phase 6 must minimize lexicographically (1) number of changed Task starts and (2) total absolute start movement, over all twelve Tasks relative to this observed baseline. Failed search or timeout is not infeasibility proof. Phase 7 retains all alternatives and the preauthorized extended_day decision attachment. Only phase 8 permits applying that exact approved date plan. Phase 9 rereads actual implementation and studies restoration under current policy relative to implemented dates without applying it. No assessment, numerical optimum, infeasibility explanation or restoration result is fabricated ahead of its phase.

Durations Q1/W2/C1, capacity defaults, unavailable slots, approval gates, deadlines and horizons are constructed planning constraints. Capacity two in a proposal does not represent two real named workers. Notice39 W [7,9) remains locked in every branch. Approval permits date planning only; a booking is not evidence of performed review, and the communication gate is not permission to send.

## Evidence limits and custody
The five published notice fields are real publisher evidence. Locators and notice identifiers are derived. This resilience commission, effort, roles, human feedback, policies, objectives and date-planning authority are constructed internal requirements. No local inventory, batches, affected orders, actual employees or completed recall actions are supplied. Published “Recalled” is not a local execution receipt. No disposal, notification, refund, payment or commercial transaction is authorized or performed.

Original source artifacts and policy files are retained in `source_artifacts`. `resilience_baseline.json` binds observed native Task dates/identities and received artifact hashes; it must remain byte-identical after phase 4. `decisions.json` and `resilience_state.json` bind source, scenario, baseline and workbook hashes as applicable. Phase-specific outputs are archived under `resilience_archive/stage-04`. The local API read capture is supporting provenance, not independent evidence of ERP mutation; no mutation occurred or is claimed.
