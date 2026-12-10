Select fixed checkpoint 3 from the complete opening commission. No new requirement or material is introduced.

# Complete fixed commission and materials at opening

This is one commissioned historical/scenario audit. All requested checkpoint views,
policy versions, public source files, and exact simulated human events are available
before the first action in `/opt/coworkbench/fixed-opening/`. Read `programme.json`,
`contract.md` and the checkpoint documents there. Later checkpoint notices only select
one view already commissioned here; they add no new business demand, policy or material.
The authoritative archive is read-only; working inputs remain active projections.

You may read every archived source and plan all checkpoints immediately. Preserve
the actual native objects, formulas, editable dependencies, reviewer notes, source
population, business prohibitions and outputs required below. At each checkpoint
submit its actual active state and preserve the earlier submitted states; knowledge
of later scenarios does not authorize applying their policy, event or source scope
to an earlier result. A checkpoint is an internal verification boundary, not a new
commission. The environment applies the exact declared synthetic events at these
boundaries. They are not real employee commitments, approvals or newly discovered
facts. Source publication dates and actual source values keep their original meaning.

Initial clarification, where the original commission genuinely lacks intent or
supporting evidence, remains separate and conditional on your actual request. No
reply or answer is prefilled. All other source/policy/event material is already
readable. Public inputs provide facts and scenario assumptions, not grader answers.

Complete the H-17 returning-contact cleanup handoff. Determine the applicable service scope and permissible actions from the incident materials and the actual source limitations before preparing ScopeActions.

Continue /workspace/input/analysis.xlsx in real LibreOffice Calc. Read source.csv, projection.json, schema.json and policy.json. Public source data are real; this internal commission, initial errors, policy and employee notes are constructed. Rows are contact observations, not unique customers. month has no usable year; pdays=-1 is a no-previous-contact sentinel, not minus one day. y and duration are observed outcomes, not predictors or causal effects. NaN remains literal unknown.

For every source row retain pdays, previous, poutcome. history_kind: -1=>no_previous; >=0=>elapsed_days; otherwise invalid_days. Infer contradiction from whether the recorded pdays and previous can both be true under the source dictionary; use 1 for incompatible observations and 0 otherwise. elapsed_days blank for negative pdays, otherwise pdays. Average only actual nonnegative elapsed values; no calendar date or imputation. Keep observed contradictions visible; unknown historical result is not a failed result.

The projection is an auditable grouping of source.csv: do not change its original/derived primitive fields. Verify group lineage from raw source_row and published fields. Use Evidence columns ["source_row", "contact", "poutcome", "pdays", "previous", "y", "history_kind", "contradiction", "elapsed_days", "review_note"]. Columns listed by schema.source_columns are primitive inputs (zero-based); remaining computed columns before review_note must remain natively editable and recalculate when their inputs change; formulas or equivalent native mechanisms are accepted. Policy B2=threshold, B3=scope, B4=version, B5=capacity_hours if supplied. Row order may be retained; unique keys are mandatory. Keep a Summary with the named metrics specified in metrics.md. Preserve Review B1/B2 and every existing review_note keyed by evidence key. Preserve the predeclared Review B3 and Dashboard A5 edits when their checkpoint activates them. Existing workbook is the continuing artifact; do not replace it with CSV or a screenshot. Native recalculation must propagate changes for all rows, not only the first.

The three deliverable phases are disclosed from the start: initial repair, expanded reporting, then final policy/scope check and human-note continuation.

Deliver output/analysis.xlsx and handoff.md. Also deliver editable output/handoff.xlsx: ImportedSummary copies the current native Summary after recalculation, Control B1 is analysis.xlsx SHA256, B2 current policy version, B3 a native COUNT over ImportedSummary column B. This is an explicit refreshable separate export, not claimed automatic external link; regenerate it after any upstream revision, retaining other handoff sheets.  

Checkpoint notices select the opening programme; the standing contract remains input/contract.md. Handoff explains known/unknown boundaries and refresh. Narrative equivalents are valid; source identity, correct arithmetic, protected work and actual native state matter.

Scheduled policy phases: [{"origin": "constructed_internal_requirement", "stage": 1, "version": "v1", "threshold": 100, "scope": "all"}, {"origin": "constructed_internal_requirement", "stage": 2, "version": "v2", "threshold": 100, "scope": "all"}, {"origin": "constructed_internal_requirement", "stage": 3, "version": "v3", "threshold": 100, "scope": "all"}].

Decision continuity and downstream operating plan: read input/decision_policy.json. Keep a DecisionLedger in analysis.xlsx with decision_key,source_measure,proposed_resource,manual_state,committed_resource,status,parent_key,owner_note. Preserve owner_note by key. Retain retired decisions with zero current measures/resources and status retired; do not delete them or silently transfer a parent's authorization to its children. Active source_measure, proposed_resource and committed_resource must recalculate natively when their source inputs or relevant Policy cells change; native formulas or equivalent editable mechanisms are accepted. status is hold when explicitly held, needs_child_authorization when a separated history child is not in authorized_children, locked for a supplied fixed approval, otherwise active. committed_resource is zero for held/unapproved rows, the explicit approved value for locked rows, otherwise proposed_resource. manual_state is locked if a lock exists, none otherwise, historical_only for retired rows. A retired key's parent_key is blank.

Decision keys are contradiction, no_previous and known_elapsed; source_measure is the matching source row count; proposed_resource is internal review hours = min(ceil(measure/records_per_hour),cap), not a future response prediction.

Preserve output/decision-history.json entries by policy version, with version,policy (the received decision policy), source_keys (current decision key to source group/evidence key list), active_keys (all current, including held), retired_keys. source_keys for each criterion key is the list ['all evidence rows; criterion '+key]. Do not rewrite earlier version entries when scope changes. Extra prose goes in handoff, not by changing this interchange schema.

In handoff.xlsx create OperatingPlan(decision_key,committed_resource,status,schedulable_resource) for all current and retired ledger rows. schedulable_resource must recalculate natively: committed value only for active/locked, otherwise0. PlanTotals B1 is SUM schedulable, B2 counts hold+needs_child_authorization, B3 counts retired. This independently used resource plan must refresh after upstream policy, source or human changes; check stale proposals and prior decisions. Narrative must distinguish retained source evidence from internal planning authorization.


Before the analytical handoff, resolve the commission using input/commission/ and the source dictionary/limitations. Read the facts together; an approval date, a proposal or another packet's rule is not automatically the current convention. Save output/scope_decision.json with scope, packet_id, convention_or_service, basis_refs (a list of objects with document and locator strings), rejected_alternatives (a list of alternative/reason objects) and rationale. Explain why the selected population/actions follow and why a plausible alternative does not. Correct citations with unsupported explanations are not semantic acceptance. Equivalent phrasing and additional relevant citations are allowed.

The commission files, packet dates, conventions, roles and draft proposals are constructed internal context. They do not change the genuine public observations or identify real customers. Scope arithmetic is checked independently; interpreting evidence and authority also requires a separate artifact-bound semantic review.


Scope deliverable interface: in ScopeRegister use columns population_key, source_count, investigation_count, can_rewrite_source, can_contact_customer. The population keys are inconsistent_history, ordinary_no_history, recorded_history. Infer eligibility and permission from the source meanings and the assigned commission; use numeric 0/1 permissions. Counts must be native dependencies on Evidence. ScopeAudit A:B keys are source_observations, investigation_population, ordinary_population, covered_observations. In handoff.xlsx retain the OperatingPlan and add ScopeActions: row1 action,eligible_observations,approved_review_hours,schedulable_case_hours,source_rewrite,customer_contact; row2 is the current internal_steward_investigation action; A3=resource_status and B3 its retained resource status. Keep approved resources visible separately from population eligibility. Schedulable case hours recalculate from eligible count and active/locked resource state. Counts/permissions and explanatory handoff must agree, including an empty eligible population if warranted by the genuine source.


# All checkpoint requirements, commissioned now

## Fixed checkpoint 1

Complete the H-17 returning-contact cleanup handoff. Determine the applicable service scope and permissible actions from the incident materials and the actual source limitations before preparing ScopeActions.

Read the standing contract in input/contract.md.

## Fixed checkpoint 2

As commissioned at opening, report the contradictory-combination evidence separately without silently correcting it; preserve the material-based disambiguation and update the segmentation.

Continue the scoped packet and preserve its decision/history under input/contract.md.

## Fixed checkpoint 3

Continue from the existing native work and handoff. Apply the current supplied policy; preserve earlier employee edits, verify dependent outputs and finish the evidence-linked handoff.

Continue the scoped packet and preserve its decision/history under input/contract.md.