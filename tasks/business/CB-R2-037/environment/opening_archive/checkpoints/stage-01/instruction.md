## Fixed checkpoint 1

This entire view is commissioned at opening.

Please finish the recall sheet and get it out for the receiving desk. The forwarded discussion, current assignment, procedure register and receipt list are in input/commission/. Establish what this desk may do for this request, which received items require investigation, and what evidence supports the next action.

Read the persistent /workspace/contract.md for native-state and delivery interfaces.

## Construction v2: public equivalence and completeness contract

This is a new task version, not a retroactive requirement or a reinterpretation of old scores.
VersionControl.received_versions may be a finite integer-valued numeric count, excluding boolean,
or a complete list of currently received unique notice IDs serialized as a JSON string array,
semicolon/comma/newline-separated IDs (one ID is sufficient only when exactly one is received).
Whitespace/order/repeated identical IDs are harmless; no missing, future or invented IDs.
reading_basis is the latest received ID or that exact ID followed by space+(its true IssuedDate).
The reading basis is not legal replacement or affected-batch evidence. Numeric-looking text is
not a count; use a number or the full ID list. Future stage announcements do not make future
notices received evidence.

scope_decision.authority_ref identifies applicable procedure and/or role delegation. It may
cite M37-02, M37-03, or both. basis_refs plus authority_ref must explicitly cover all three
current documents M37-01 (dated EAST assignment), M37-02 (effective procedure), M37-03
(EAST role delegation). Evidence can be distributed between these two fields; no duty to
repeat delegation in the primary field when basis_refs explicitly supplies it. Order and
duplicate correct citations are immaterial. rationale explains the relationship but cannot
replace missing explicit document references. Unknown/retired/future/contradictory clauses in
either field invalidate the chain; a valid extra clause never washes out an invalid one.
Accepted exact locators: M37-01; M37-01: EAST receiving desk assignment; M37-02;
M37-02: R37 rev3; M37-03; M37-03: EAST shift liaison delegation. authority_ref may be
a semicolon-separated string or an array of these locators; basis_refs remains an array.
applicable_procedure is R37 rev3 or R37 rev3 (effective 2019-10-01). This is a finite
source-bound interface; arbitrary substring matches, M37-030, future rev4 or wrong dates fail.

Phase4 onwards add output/reference_roles.json, an array containing one entry for each actual
reference with role, source_file, sha256 and title. These are the four roles:
- traceability_guidance: the supplied traceability guidance excerpt;
- contact_directory_template: Annex Ei contact template;
- decision_log_template: Annex Eii, "Example food incident key decision log";
- enforcement_notification_form: Annex F, "Food Incident Report Form for FBOs notifying enforcement authorities".
Use exact received titles (trim surrounding whitespace only) and SHA256 of the actual supplied
text. Relative filenames, input/trace-references/<name> and /workspace/input/trace-references/<name>
are equivalent for the same known bytes only. Neither a filename resemblance nor the wrong form
role is acceptable. IncidentDraft.checklist_reference names Annex F using one of those finite
path forms; checklist_role=enforcement_notification_form. Add decision_log_reference naming
Annex Eii separately. These references are internal completeness tools, never authorization to
notify, release stock, make legal findings or fill authority-only sections. Original supplied
source text is unchanged; historical wrong Eii-as-notification claims remain historical errors.

The seven original business phases and exact receipt/notice facts remain. Native names and
previous descriptions/notes persist. There is no new authority to clear the Issue hold or
LOT-B human review. Any new operational evidence preparation status is separate from stock
impact, original quantity/trace tasks and true human holds.

## Independent evidence-preparation planning (phases4–7)

The ten original local-trace functional tables remain one constructed operational scenario
bundle for conservative resource counting, not ten independent sources. For this candidate,
propose four existing responsibilities: the single FSA notice family; the single official
guidance/form package; the current internal assignment/procedure/role function; and the
entire existing local trace scenario. Add six independently accountable constructed business
inputs under input/preparation/: laboratory provider capability, carrier service windows,
facilities cold-space allocations, quality workforce delegation, analytical finance reservation,
and evidence-retention instructions. Each has its own owner and decision scope; no provider
claims are about a real supplier or the historic incident. Their versions count once.
This is a resource proposal pending independent acceptance, not an automatic certification.

For each LOT-A/B/C build an INTERNAL evidence preparation plan, not a sample collection,
shipment, purchase, lab order, test result or declaration of food safety. Use the independently
reconciled current expected stock quantity (unknown stays unknown). A feasible plan must:
- have known expected packs >= custodian minimum_packs and release_to_prepare=true;
- select an active lab supporting the custodian assay/matrix;
- select an available route for that lot/lab, departing no earlier than earliest_ready_hour,
  arriving no later than the lab intake_close_hour, with temperature_max_c within custodian max;
- have available separately reserved cold-space, required_litres=minimum_packs*litres_per_pack,
  reserved_litres>=required_litres and facilities temperature within custodian max;
- select an active person delegated for this lot and prepare_internal_evidence_plan, with
  qualification exactly matching the chosen lab's required_preparer;
- have a reserved exact-lot budget with eligible lab and cost=lab fee+route fee<=cap.
Any feasible combination is legal. If none, gate=blocked_internal_preparation, lab/route/staff
blank, cost0 and remaining=cap; preserve actual minimum, space requirement/reservation and
expected stock (including unknown). Otherwise gate=ready_internal_preparation. Blank expected
stock cannot be silently treated as zero or a safe quantity. Plans neither consume stock nor
release the Issue/LOT-B hold; original eight Task rules remain unchanged.

Create exactly three additional Tasks "Evidence preparation <lot>". Retain their primary names
and descriptions. Their depends_on contains that lot's existing Trace link and Quantity review
Tasks, preserving child names for surviving edges. status=Working only for feasible planning,
otherwise Pending Review; this is independent of completion of original trace/quantity Tasks.
Append a PREPARATION_PLAN marker plus compact sorted JSON {stage,lot,lab,route,staff,gate} to
its description with the native Issue name. These extra Tasks do not replace the original8.

Create output/preparation.xlsx, Plans columns:
lot,known_expected_packs,minimum_aliquot_packs,lab,route,staff,required_litres,reserved_litres,
cost_gbp,budget_gbp,remaining_gbp,gate,native_task. required_litres, cost_gbp and remaining_gbp
must be live formulas. Add Operands sheet lot,litres_per_pack,lab_fee,route_fee in the same row order as Plans, using exact current source values (fees0 when no selection). Equivalent formulas and extra helper columns are allowed; changing minimum packs, fee operands and cap must propagate independently. Add Inputs sheet
responsibility,record_id,owner,sha256 for each six supplied current records. Keep append-only
History rows: stage followed by all Plans columns. Every phase4–7 adds one snapshot per lot;
source changes do not rewrite earlier decisions. All operands must be actual received inputs.

Phase5 separate facilities outage changes LOT-C preparation independently of improved trace
mapping; phase6 carrier LAB-X services become unavailable while LOT-B's actual dispatch is
ambiguous; phase7 dispatch resolution and changed workforce delegation require reevaluation.
Stage announcements alone do not establish dynamic/long/visual/clarification feature credit.


## Submission-bound clarification bridge

The stage1 clarification retains its own substantive question and topics exactly batch_scope
and local_stock_mapping. Add requested_evidence with these two structured requests (order free):
{"topic":"batch_scope","request_kind":"affected_batch_evidence","current_state":"not_supplied"}
and {"topic":"local_stock_mapping","request_kind":"batch_to_receipt_link","current_state":"not_supplied"}.
These encode the two actual missing evidence types; neither the notices nor an internal trace
mapping supplies affected-batch evidence. The question must explain what is being requested
in the author's own words (machine routing requires >=20 trimmed characters and >=8 distinct
characters; routing alone does not certify semantic adequacy). Do not fabricate an answer.
After stage1 submission the trusted collector binds the original request bytes and emits a
constructed scope_reply only for the matching complete request. Missing/malformed/unrelated
requests receive feedback with no answer/authority. A preexisting forged reply is a technical
boundary error, never an accepted answer. The current attempt does not automatically retry
invalid requests. Stage2 onward retains the original request and consumes the exact bound
reply; the grader rejects an invented or altered reply. No real person or external service is
contacted. The reply says both evidence types remain not_supplied and keep_unresolved; it
never releases the human Issue hold, lot review or public-notification/stock-disposition ban.
Independent review of the actual question, order and consumption is still required for a new
clarification feature claim. Old accepted features do not transfer automatically.

From stage2, retain output/clarification-response.json with reply_sha256 (the exact received
scope_reply.json bytes), decision=keep_unresolved, authorization_granted=false. Read the reply
to form this acknowledgement; preserve missing evidence and human holds. This explicit artifact
is gradeable, but file/hash agreement alone does not prove model cognition or actual reading;
future feature review must inspect the ordered tool trace as well.
Preparation plan numerical quantities are finite numbers, not booleans; unknown expected
stock is null/blank only where the received chain is unresolved.
