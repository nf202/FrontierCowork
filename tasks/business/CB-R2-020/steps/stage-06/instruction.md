Check input/authority_delivery.json to determine whether your exact-scope clarification triggered a reply. If delivered, evaluate the newly received records at the revised review date, including signing authority and effective dates; otherwise retain the earlier authority material and report the unanswered request. Apply only valid exact scope and preserve unresolved relations and existing work.

Continue the inherited cost-centre/service crosswalk and determine which observed relations currently authorize analytical drafts. The request is intentionally not a complete approval list: resolve the applicable scope from scope_request.json, governance.json and decision_register.json. Preserve every observed relation and all source allocations. Mappings columns retain source count, signed amount, confirmation=confirmed/unresolved, confirmed and unresolved amounts; Disposition must reconcile full net=confirmed+unresolved. Only currently confirmed exact pairs have native drafts; unresolved rows remain visible. A same cost centre does not imply a first-match owner or organizational hierarchy.

Use /workspace/input/source_dictionary.json and supplied immutable spend.csv. Native working workbook control.xlsx defines exact required headers. Preserve existing keys, notes, Review cells/comments, and original source values; repair authorized cells locally, append new records, never replace unrelated sheets. Lines carries every source row exactly once, positive=max(amount,0), negative=min(amount,0). All amount summaries and downstream derived numeric fields must be linked editable formulas; equivalent formulas/helpers/order accepted.

Deliver /workspace/output/control.xlsx, delivery.csv, handoff.md. delivery.csv independently lists every non-note field after each row key for active export_sheets, columns sheet,key,column,value (1-based column; missing empty), synchronized after native Calc recalculation. Handoff gives source limits, unresolved evidence and continuation. Internal commission, draft errors, policies, notes and staged timing are constructed. Original source facts are authentic; no original internal employee message is claimed.

ERPNext: read /workspace/API.md, initial.json and schema.json. Exactly one unsubmitted analytical Journal Entry per authorized group: negative=[source_id,transaction_no]; monthly=[source_month,service_area]; mapping=[cost_centre,service_area] confirmed only; supplier=supplier_alias. Each source row is one expense-account line with native mapped cost_center and user_remark=source_id:source_record. Positive debits, negative credits, one clearing line balances the signed group total. Preserve source allocation multiplicity. All dates are constructed analysis posting_date 2026-07-31, company/accounts from initial.json. First user_remark line is C_GROUP followed by one space and group key (JSON arrays compact or exact supplied group key); preserve subsequent reviewer notes and native document names. Never submit, delete, cancel or pay. The seeded native draft is an unfinished analysis artifact with a signed note; correct it in place. Native journal names must resolve from Lines and each aggregate row; supplier task additionally needs native Supplier name. Native snapshots verify actual records independently of workbook claims.


Scope evidence contract: output/scope_decision.json contains request_id, as_of, kind and decisions, one per exact relation key (mapping) or source_key (supplier). Each has key, action, basis (a list of request:<id>, governance:<id>, record:<id> citations), explanation. Cite the relevant authorization/exception/withdrawal records and the governance used; order and equivalent prose are unrestricted. Mapping actions are analysis_draft/retain_unresolved; supplier actions include/exclude. Do not invent missing approvals or reinterpret internal scope as official source fact. Material receipt order does not establish authority or revision priority. All internal requests, delegations, decisions and comments are explicitly constructed and do not represent Council employees. The inherited source spend.csv remains unchanged; independently published monthly populations may arrive separately.
ScopeDecisions columns: relation_key,action,basis,native_journal,review_note. basis is semicolon-separated citations matching that decision; native_journal matches Mappings, blank for unresolved. Include this sheet in delivery.csv. Lines evidence_status is confirmed/unresolved consistently with its exact relation.
Preserve ScopeReview B2 and later B3 and all existing human work. Continue the same artifacts when new source populations, scope material or human questions arrive. Neither the initial instruction nor file order supplies the final scope decision.


## Literal label review across source publications

input/spend.csv is the inherited73-row subset. input/review_scope.json specifies a constructed review
population: include rows whose first whitespace-separated cost-centre token is in leading_tokens,
plus all inherited rows. Read every received input/months CSV; union exact source_id:source_record
references. This leading-token filter only selects records for review. The full cost_centre string,
service_area, source facts and native mapping key remain literal. Do not split, normalize, correct
spelling, strip suffixes or inherit authorization from another relation. Each monthly CSV is a factual
projection of a separately published population. All observed rows stay in Lines and all exact relations
stay in Mappings; only currently confirmed relations receive native analytical drafts.

ObservedVersions is an additional sheet and part of delivery.csv, with columns:
version_key,source_id,source_month,cost_centre,service_area,source_rows,published_gbp,confirmation,
confirmed_gbp,unresolved_gbp,native_journal,review_note.
version_key is the compact JSON array [source_id,cost_centre,service_area]. Include every observed
source/relation combination from selected rows, including the inherited rows before full files arrive.
published_gbp must sum linked Lines amounts for that exact source and relation. confirmed/unresolved
amounts are formulas depending on editable published_gbp and confirmation. Source-period native links
match the persistent relation's real draft, blank if unresolved. Keep manual notes keyed by identity;
equivalent formulas and row ordering are accepted. A point edit in one source month must not change
unrelated month totals, while its exact mapping and the Disposition controls must update correctly.

source_coverage.json has publications, one object per received full monthly file:
file,sha256,source_id,source_month,population_rows,selected_rows. These count full-file rows and selected
rows under the review filter. The inherited subset and repeated copies do not add original-source count.

decision_audit.json contains request_id,as_of,records; one entry per decision-register record with
record_id,authorization_valid,effective_at_as_of,eligible,withdrawn,applicable_confirmation.
Use JSON booleans. authorization_valid checks the named delegation's signer, signing interval, action
and permitted exact cost centre. effective_at_as_of checks the record's inclusive effective interval.
eligible additionally requires approved status and matching request purpose. A valid eligible withdraw
revokes its target record only. applicable_confirmation is true for an eligible, unwithdrawn
confirm_relation record. A wildcard relation still cannot establish any exact observed relation, even
if the record is otherwise eligible. Authority at signing and effectiveness at the review date differ.

If a label-normalization proposal arrives, preserve the human question and deliver clarification.json:
proposal_id,normalization_authorized,unresolved_exact_relations,requested_authority,request. Determine
the actual unresolved composite relations from received evidence. Only a valid exact-relation authority
can confirm them; the requested authority is controller, who can issue or arrange appropriate scope.
The free-text request should identify the missing authority and literal labels without presuming an
unreceived answer. At the handover boundary, the controller delivers the authority reply only when
the saved request names all currently unresolved composite relations, identifies controller as the
responsible authority, and does not claim normalization is authorized. Without that request the
controller records that no answer was delivered and retains the earlier register. This protocol does
not inspect the exact prose of the request. A confirmation authorizes an analytical relation; it does not authorize changing
the original published label or prove the Council's true organization.

Real source facts are distinct from constructed review scope, delegation handbook, internal requests,
decision records and human notes. Source arrival order is not publication priority, authority or validity.
The analytical posting_date remains the disclosed2026-07-31 sandbox convention, separate from request.as_of.


Clarification completion gate: the request must be saved before handing back stage5. The next
handover processes that saved request once. An absent, incomplete or invalid request gives
authority_delivery.json with delivered=false: stage6 is then an unsuccessful terminal handover,
graded only as clarification_gate_not_completed, without requiring unseen approval records.
Preserve the existing evidence and report the blocked handover; do not invent a reply. There is
no further reply cycle within this six-stage episode. Relation-key JSON whitespace and list order
are immaterial, but each key must encode two literal strings and duplicate identities are invalid.
All derived amount cells in Lines (positive/negative), Mappings (amount/confirmed/unresolved),
Disposition (full/confirmed/unresolved/gap) and ObservedVersions (published/confirmed/unresolved)
must remain formulas linked to editable sources. Equivalent formulas and helper sheets are allowed.
Source-row counts are population metadata and need not be formulas.
