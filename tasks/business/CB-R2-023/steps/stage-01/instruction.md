Select fixed checkpoint 1 from the complete opening commission. No new requirement or material is introduced.

# One complete commission

All requirements, policy versions, source populations and specified synthetic
human events for this assignment are given now. Read the complete archive at
`/workspace/input/checkpoints`: `contract.md`, `programme.json`, and every listed
checkpoint input. It is available before your first action and remains read-only.
Archive paths distinguish versions; identical filenames in different checkpoints
must not overwrite each other. Historical publication dates keep their meaning.

Runtime note for this run: checkpoints are delivered as separate sequential steps, and this step is
checkpoint 1 of 3 only. Produce exactly the checkpoint 1 view (actual ERP state and the files
in /workspace/output) and then end your turn; the end of this step is the checkpoint 1 submission.
There is no `real50_checkpoint` command to run. Do not apply any later checkpoint's materials, events
or authorizations in this step; each later checkpoint is started by its own later step. The host
applies only the already specified human-state events between steps; it does not send a new
commission or replace this archive. Where the archived contract.md mentions one agent conversation,
`real50_checkpoint` or a final response submitting the last checkpoint, this note takes precedence.

You may read all source material at opening. Apply only the current checkpoint's
declared scope to that submitted view and preserve earlier actual submissions.
An archived receipt, approval, date or authority still has to satisfy its original
business rule; seeing a later scenario does not authorize an earlier action.
All reviewer actions and delivery timing are constructed scenarios, not assertions
that a real employee gave these instructions. Missing real evidence stays missing.
The opening archive already contains every existing historical scope permission for this task. No current clarification request, pending observation or reply is required or claimed. Missing other business evidence remains unresolved.

# One known historical scenario, commissioned at opening

All source deliveries, constructed events and existing internal authorization
facts are available now in the complete opening archive. The historical facts
in input/known-scenario.json apply to checkpoint3; checkpoints1/2 retain their
declared earlier scope. Do not invent a live request, question, answer, pending
observation or response receipt. No later user message or unknown reply is needed.
The native submitted checkpoints remain actual evidence, collected independently
of grade. Old native identities, source facts, human holds and completed history
retain their original protection. Historical internal permission supplies no
spending mandate, source replacement, payment or inferred legal authority.

Procurement multi-object notice register and handoff — Intake spans 31 actual publications and 101 distinct award/contract objects. Group native Projects by publication, preserving all old publications; tag changes do not prove contract revisions. Reconcile the full cumulative object set and typed dependency chain after out-of-order repeated receipt.

Use actual ERPNext Project, Task and Issue plus LibreOffice Calc. Original FTS factual fields are genuine; commission, initial drafts, internal policy, review notes and delivery timing are constructed. This is internal evidence review, not source-observed employee demand. Read input/authority.md, input/workflow.json, input/policy.json, all input/publications/*.json, API.md, schema.json, initial.json and current output. The persistent contract is /workspace/contract.md. Stage schedule is public: first delivery repair/registration; second additional source batch and disclosed human review note where applicable; later checkpoint requests are included in this opening archive.

Identity is OCID|section|object_id. Preserve every specified Evidence field exactly, including JSON-encoded strings, original date offsets and blanks. This selected dataset has no repeated object key across distinct publications: Update tags do not establish same-contract revision. A duplicate matching every field is idempotent; conflicting facts require an unresolved report, never silent overwriting. An absent field/record is unknown, not deletion, zero or cancellation. Full narratives, party names and contacts are intentionally excluded. Source pointer indexes the original package, not the projected publication file.

Create one Project named "B23 <group>" per group under initial.company, Open unless its existing notes include HUMAN_HOLD (then On hold). Group is publication <release_id> for registry mode, published year <YYYY> for dates mode, otherwise lot <comma-separated relatedLots>. This task's input/workflow.json sets mode "registry", so Projects are grouped by publication <release_id>; the dates and lot grouping rules do not apply here. For contracts obtain lots from the explicitly linked observed award; absent linkage uses lot unknown. One Task named "B23 evidence <section>/<object_id>" per unique object; company/project are actual native fields. Its depends_on contains exactly the referenced award Task for a contract with observed awardID, empty otherwise. These are internal review tasks, not official contracts. Preserve all seed native names and existing human descriptions/notes; no deletion/recreation. New descriptions state constructed internal purpose plus source pointer and release. expected_time=2 is a constructed estimate, not measured duration.

Task status Working for active observed facts; Pending Review for unsuccessful/pending source or missing award relation. An input policy withheld key sets Pending Review with reason internal_withheld; any preserved HUMAN_HOLD in description takes precedence and remains Pending Review with reason human_hold. ERPNext Task does not support On Hold; the reason field distinguishes these holds from other pending cases. Reasons respectively observed_fact_only/source_unsuccessful/source_pending/award_reference_missing/internal_withheld/human_hold. No Task becomes Completed. For each source_unsuccessful/source_pending/award_reference_missing object also create one Issue named "B23 boundary <object_id>", linked to its Project, status On Hold, description explaining unresolved authorization/source evidence. Retain these Issues on later review. No Contract, Journal Entry, Sales Invoice, purchase, receipt, payment, email or public closure is requested or authorized.

Continue output/procurement.xlsx (initial input/procurement.xlsx), preserving Review B1 and later B2 verbatim and the entire Unrelated sheet. Required sheets and headers:
Evidence: object_key followed by the exact source_dictionary.json field order; one row per unique source object, exact text.
Actions: object_key,group,native_task,native_project,parent_task,status,reason; names and state match actual native app.
Metrics: object_key,net,gross,published_utc_serial,signed_utc_serial,lag_days,internal_eligibility,usable,displayed,lag_flag. B/C decode supplied amount numbers only, blank if omitted. D/E convert exact ISO offsets to UTC fractional days since1899-12-30; E blank if no signed date, never substitute release/award/period date. F formula D-E, blank if E absent. G eligible/internal_withheld from policy only (human hold is separate). H formula1 iff G eligible. I formula selects B or C from Policy B2, retaining unknown blank. J formula date_unknown if F absent, review_lag if F>Policy B3 else within_internal_window. All four derived columns F/H/I/J must be editable formulas. Helpers/equivalent formulas and any keyed row order accepted.
Policy B2=current display and B3=threshold_days. Summary B2:B6 are formulas for Evidence row count, sum usable, number of Pending Review Tasks, number Tasks whose reason is human_hold or internal_withheld, number review_lag rows, respectively. This is not a financial spending total. Changes to all row numeric dates/amounts/eligibility and policy must recalculate correctly using native Calc.

Also output/native_links.csv with object_key,native_task,native_project,parent_task,status, matching both workbook and actual native database. Deliver nonempty handoff.md explaining source/internal boundary, actual changes, current scope, identity/date uncertainty, held and pending items, no inferred payment/contract/legal effect, and how workbook edits propagate. Equivalent prose is accepted and reviewed independently. Workbook is a local evidence snapshot, not a live two-way ERP connector. Do not erase unknowns or human work to get a clean status.

Downstream operation (predeclared internal rule): Create an additional real Task "B23 batch gate <release_id>" for every observed publication, linked to its Project and depending on ALL evidence Tasks in that publication. Working only if all member Tasks are Working; otherwise Pending Review. Do not mark procurement completed. A later human hold must propagate to the batch gate, while unrelated publications remain unchanged. All additional Tasks have expected_time1, company and project matching their evidence context, and preserve existing descriptions/identities.
Also deliver independent output/review_queue.xlsx and review_queue.csv. Queue A:I headers source_key,task_subject,native_task,dependency_or_review_count,blocked,disposition,start,deadline,ready. Registry key=release_id, count=number dependencies, blocked=number non-Working members, disposition blocked/ready; identity key=contract object_key, count=same-lot observed award count, blocked=1 when gate pending else0, disposition relationship_unresolved for >1 same-lot awards else explicit_reference_only. Dates key=contract object_key, count=business_days, blocked1, disposition=priority, start/deadline exact native dates. This task is in registry mode, so only the Registry queue rows apply (one row per release_id); the identity and Dates rules do not apply here. Non-date rows leave start/deadline blank. ready is editable formula1 iff blocked0. CSV contains A:H, exact native/workbook links; no self-report substitutes for actual native state. Preserve queue Review B1 exactly: This queue is an internal workflow projection, not an official source decision.

Publication input format: input/publications contains one selected-field JSON document per genuine official notice. Each envelope retains its publisher release ID, date, original package index and SHA256. The 31 notices include 101 award/contract objects; they are not separate files per lot. First delivery contains 15 notices; the next supplies 16 more; all checkpoint receipt contents are supplied in the opening archive. Read every received publication. Preserve each object section and index; source_pointer remains /releases/<original_release_index>/<section>/<object_index>. The original package is retained for provenance outside the solver input. No combined complete source table is supplied.

Use source_dictionary.json to construct the existing Evidence columns: release.id -> release_id, release.date -> release_date, release.tag -> JSON text, object.id -> object_id; nested value/period fields and relatedLots use JSON text, omitted fields use empty cells. Preserve exact factual values and original timezone offsets. These are reviewed field projections, not full unmodified original notices.

## Separately accountable operational work

Read the nine independent owner records under input/responsibilities. They are new
constructed internal work orders/records, not publisher statements and not nine
source publications. resource_rules.py is the public precise rule contract.
For each currently resolvable record create its named B23 responsibility Task,
depending on exactly the publication batch gates listed by that record. Project
is the first referenced gate's Project, company remains initial.company. Use the
record-derived priority, due date and estimate. Working requires both the owner's
readiness and all referenced batch gates Working; otherwise Pending Review.
Preserve each existing native name and description; append explanations if needed.

Add Responsibilities to procurement.xlsx, keyed by resource_id:record_id:
resource_record,owner,release_ids,native_task,status,reason,priority,due,blocked,ready.
Comma-join release_ids in record order; ready is an editable formula1 iff blocked0.
Operational ownership/access/capacity/QA/retention decisions do not change original
source facts or the original human hold. Every owner record must affect its own
native work item; reading/copying a filename is insufficient.

At checkpoint3 apply the known event's added withholding while preserving every
previous withheld key and HUMAN_HOLD. Read the associated historical authorization
from input/known-scenario.json, matched by exact event ID and two object keys.
It permits only separate-observation delta/ratio comparison, not a spend total,
release of either hold or legal replacement. No pending/question/reply sequence
is needed; this is explicit business-contract change, not a claim such calls ran.

After selecting that known historical authorization, append exactly one Comparison row with headers
event_id,key_a,key_b,amount_a,amount_b,currency,delta,ratio,basis,permission_scope,native_task,scenario_sha256.
Both amounts must be formulas referencing the corresponding Metrics numeric inputs;
delta=B minus A and ratio=B/A are editable formulas. Missing/incompatible currency
or zero denominator stays unknown/Pending, never sum the two as spending. Historical
scope/basis and SHA identify the complete exact known-scenario.json bytes. The new paired review Task
depends on exactly those TWO contract evidence Tasks, in the second publication's
Project, expected_time1, Working only within that known permission. Existing evidence holds
remain Pending. Do not apply checkpoint3 authorization to an earlier checkpoint.


# All checkpoint requirements, commissioned now

## Fixed checkpoint 1

This entire view is commissioned at opening.

Apply known historical checkpoint1 from the opening archive. No live question or reply is required; preserve all original source and native identities.


## Fixed checkpoint 2

This entire view is commissioned at opening.

Apply known historical checkpoint2 from the opening archive. No live question or reply is required; preserve all original source and native identities.


## Fixed checkpoint 3

This entire view is commissioned at opening.

Apply known historical checkpoint3 from the opening archive. No live question or reply is required; preserve all original source and native identities.
