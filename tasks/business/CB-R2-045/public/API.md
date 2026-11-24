# Native ERPNext transport

Use client.NativeClient('/workspace/auth.json','/workspace/output/native-api.jsonl'). GET/POST/PUT /api/resource/<DocType>/<URL-encoded name>. GET list accepts fields and limit_page_length. Actual field schemas and initial names are in schema.json/initial.json. Role has only task-specific create/read/write; no submit/cancel/delete. Workflow uses POST /api/method/frappe.model.workflow.apply_workflow, payload doc (JSON serialized fetched Supplier) and action. Native read-only authorization cannot be edited by this role.


## Native authorization, transition and history contract

custom_review_authorized remains a controller-owned permlevel 1 field. The task role has read,
not write, at that level. Read it through GET /api/resource/Supplier/<encoded-name>; missing or
inconsistent visibility is an infrastructure discrepancy to report, not proof the controller wrote 0.
Use POST /api/method/frappe.model.workflow.get_transitions with doc=JSON serialized fetched
Supplier for allowed actions. get_workflow is not an available public RPC in this installation.
Never write protected authorization or assert a workflow state directly.

For a transition, first set/confirm prevent_pos=warn_pos=prevent_rfqs=warn_rfqs=1. Approve now
requires current authorization 1 and all four controls 1; apply the real native Approve action,
read back actual Approved and unchanged authorization 1, and only then set prevent_rfqs=warn_rfqs=0.
Unauthorized or held suppliers must stay RFQ-blocked; close RFQ before Request evidence and
confirm actual Needs Evidence. PO controls remain 1 throughout. No speculative pre-approval RFQ
release or purchase is permitted. A failed API or mismatched readback stops reconciliation and
is reported truthfully; success is not inferred from the intended state or a formula.

sampling.json publication file accepts exactly the published basename or authorities/<basename>
for the same declared publication. Both bind the identical authority, source SHA, population,
selected IDs and reasons. Unknown/absolute/parent-traversal/URL/encoded paths, aliases to another
root, duplicates after canonicalization and wrong hashes are rejected. No submitted path is read
by the grader; it checks only the fixed known authority inputs. Such errors do not suppress
independent office/history checks; exceptions are explicitly technical with coverage/not-run.

Regional approval_history decisions are policy-derived desired outcomes; native is the actual
observed Supplier identity/state/authorization/controls for that phase. A past failed approval
must remain Needs Evidence (or its real observed state) in native even if decisions desired Approved.
Do not rewrite historical facts to pretend earlier transitions succeeded. Prior entries must be
preserved exactly as JSON values, including mistakes. The trusted boundary collector records submitted
history plus actual native snapshot before the next phase, without authorizing its content.

If an earlier native observation was incorrectly recorded, append a separate
approval_history_amendments.json list entry with exactly stage,target_stage,record_sha256,reason,native.
reason is correct_recorded_native_observation; target_stage is an earlier regional phase; stage is
this amendment's actual first submitted phase. record_sha256 hashes the entire original history entry
as UTF8 JSON(sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False). native must be the
complete actual earlier native map supported by the trusted snapshot. Never amend an already correct
observation, invent success, erase the original entry, change the policy record or backdate a correction.
Keep previous amendment entries; at most one effective correction per target stage. Past policy-record
mistakes remain a review blocker rather than being silently authorized.
An empty/absent amendment list is normal. Current native facts must be correct at submission.

