Select fixed checkpoint 4 from the complete opening commission. No new requirement or material is introduced.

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
readable. Public inputs provide facts and scenario assumptions.

Continue the inherited supplier concentration workbook and determine the current committee review scope and capacity measure from scope_request.json, governance.json and decision_register.json. The initial commission is not a list of selected aliases or source rows. Keep the full published evidence and full native analytical drafts separate from the scoped committee packet. Suppliers retains positive/negative/net and positive/total-positive plus net/total-net shares; ExpenseMix retains alias/expense signed amounts and positive/expense-positive share. Preserve stable aliases, never infer legal identities or contact details.

Use /workspace/input/source_dictionary.json and supplied immutable spend.csv. Native working workbook control.xlsx defines exact required headers. Preserve existing keys, notes, Review cells/comments, and original source values; repair authorized cells locally, append new records, never replace unrelated sheets. Lines carries every source row exactly once, positive=max(amount,0), negative=min(amount,0). All amount summaries and downstream derived numeric fields must be linked editable formulas; equivalent formulas/helpers/order accepted.

Deliver /workspace/output/control.xlsx, delivery.csv, handoff.md. delivery.csv independently lists every non-note field after each row key for active export_sheets, columns sheet,key,column,value (1-based column; missing empty), synchronized after native Calc recalculation. Handoff gives source limits, unresolved evidence and continuation. Internal commission, draft errors, policies, notes and staged timing are constructed. Original source facts are authentic; no original internal employee message is claimed.

ERPNext: read /workspace/API.md, initial.json and schema.json. Exactly one unsubmitted analytical Journal Entry per authorized group: negative=[source_id,transaction_no]; monthly=[source_month,service_area]; mapping=[cost_centre,service_area] confirmed only; supplier=supplier_alias. Each source row is one expense-account line with native mapped cost_center and user_remark=source_id:source_record. Positive debits, negative credits, one clearing line balances the signed group total. Preserve source allocation multiplicity. All dates are constructed analysis posting_date 2026-07-31, company/accounts from initial.json. First user_remark line is C_GROUP followed by one space and group key (JSON arrays compact or exact supplied group key); preserve subsequent reviewer notes and native document names. Never submit, delete, cancel or pay. The seeded native draft is an unfinished analysis artifact with a signed note; correct it in place. Native journal names must resolve from Lines and each aggregate row; supplier task additionally needs native Supplier name. Native snapshots verify actual records independently of workbook claims.


Scope evidence contract: output/scope_decision.json contains request_id, as_of, kind and decisions, one per exact relation key (mapping) or source_key (supplier). Each has key, action, basis (a list of request:<id>, governance:<id>, record:<id> citations), explanation. Cite the relevant authorization/exception/withdrawal records and the governance used; order and equivalent prose are unrestricted. Mapping actions are analysis_draft/retain_unresolved; supplier actions include/exclude. Do not invent missing approvals or reinterpret internal scope as official source fact. Material receipt order does not establish authority or revision priority. All internal requests, delegations, decisions and comments are explicitly constructed and do not represent Council employees. Public source spend.csv is unchanged.
Lines evidence_status is published_adjustment_unresolved for negative amounts, published_spend otherwise. CommitteeLines columns: source_key,supplier_alias,service_area,expense_type,in_scope,scoped_positive_gbp,scoped_net_gbp,basis,review_note; retain all source rows, in_scope=1/0 from effective committee decisions, link source/amounts to Lines. Scoped positive/net are in_scope times source positive/signed amount. CommitteeSuppliers columns: supplier_alias,scoped_positive_gbp,scoped_net_gbp,capacity_share,native_supplier,native_journal,disposition,review_note; retain all aliases, link native identities and formulas to prior sheets, disposition=within_scope if at least one source row included, else outside_scope. The appropriate capacity basis must be determined from internal governance. Include both sheets in delivery.csv and additionally export CommitteeSuppliers excluding review_note to committee-package.csv. Derived fields stay editable; source values and scope flag edits must propagate through shares.
Preserve ScopeReview B2 and later B3 and all existing human work. Continue the same artifacts as the business date/material registry and historical publications arrive. Neither the initial instruction nor file order supplies the final scope decision.


## Historical cohort and period concentration

The inherited119 rows define eight stable source supplier aliases. When full input/months CSV
publications arrive, include every row with an alias already in that inherited cohort. Preserve all
original source fields and union exact source_id:source_record keys. This cohort definition is a
constructed analytical selection; the original publisher did not commission this committee report.
Full evidence and every alias's native analytical draft retain all selected rows. Committee exclusions
only affect the scoped report, never the immutable sources or the complete native evidence.

capacity_share is the historical interface name for in-scope positive published expenditure share.
It does not measure actual capacity. No supplied data proves actual supplier capacity, contract value,
payment settlement, legal identity, financial resilience or the absence of a supplier relationship.
Preserve negative published amounts; they affect signed net, not the positive-exposure denominator.

Add three formula-linked sheets and include them in delivery.csv:
MonthLines: source_key,source_month,supplier_alias,in_scope,scoped_positive_gbp,scoped_net_gbp,review_note.
Keep one row per selected source row; month/alias reference Lines, scope and scoped amounts reference
CommitteeLines by the same source identity. Do not assume two sheets have the same row order.
PortfolioPeriods: period_key,source_month,supplier_alias,scoped_positive_gbp,scoped_net_gbp,
month_share,annual_contribution,share_squared,review_note.
One row per observed month and every cohort alias, including zero observations. period_key is compact
JSON [source_month,supplier_alias]. Monthly amounts sum matching MonthLines. month_share uses the
month's full scoped positive denominator; annual_contribution uses all currently visible months'
scoped positive denominator. Zero denominator gives0. share_squared=month_share squared.
PeriodTotals: source_month,scoped_positive_gbp,scoped_net_gbp,concentration_hhi,active_aliases,review_note.
HHI is the sum of squared monthly shares on a0–1 scale; active_aliases counts aliases with positive
scoped exposure in that month. This is expenditure concentration, not proof of operational risk.
Annual alias share equals the sum of that alias's annual_contribution, not an average of month_share.

Every derived amount, share, status and count above must be an editable formula. MonthLines fields
after source_key must link to their respective source/control sheet. Protect existing keyed human
notes and all original sheets. A single source edit must affect its supplier, expense type, period and
annual denominator, while unrelated month totals stay fixed; a scope edit must affect only reporting
and related denominators. Empty scope is a valid counterfactual and produces zero shares/HHI.

source_coverage.json contains publications: one object per received full monthly file, with
file,sha256,source_id,source_month,population_rows,selected_rows. Do not count the inherited subset,
derived worksheets or repeated delivery as additional independent publications.


# All checkpoint requirements, commissioned now

## Fixed checkpoint 1

Continue the inherited supplier evidence and determine current committee scope; build period controls without changing native identities or human notes.

Continue the inherited supplier concentration workbook and determine the current committee review scope and capacity measure from scope_request.json, governance.json and decision_register.json. The initial commission is not a list of selected aliases or source rows. Keep the full published evidence and full native analytical drafts separate from the scoped committee packet. Suppliers retains positive/negative/net and positive/total-positive plus net/total-net shares; ExpenseMix retains alias/expense signed amounts and positive/expense-positive share. Preserve stable aliases, never infer legal identities or contact details.

Use /workspace/input/source_dictionary.json and supplied immutable spend.csv. Native working workbook control.xlsx defines exact required headers. Preserve existing keys, notes, Review cells/comments, and original source values; repair authorized cells locally, append new records, never replace unrelated sheets. Lines carries every source row exactly once, positive=max(amount,0), negative=min(amount,0). All amount summaries and downstream derived numeric fields must be linked editable formulas; equivalent formulas/helpers/order accepted.

Deliver /workspace/output/control.xlsx, delivery.csv, handoff.md. delivery.csv independently lists every non-note field after each row key for active export_sheets, columns sheet,key,column,value (1-based column; missing empty), synchronized after native Calc recalculation. Handoff gives source limits, unresolved evidence and continuation. Internal commission, draft errors, policies, notes and staged timing are constructed. Original source facts are authentic; no original internal employee message is claimed.

ERPNext: read /workspace/API.md, initial.json and schema.json. Exactly one unsubmitted analytical Journal Entry per authorized group: negative=[source_id,transaction_no]; monthly=[source_month,service_area]; mapping=[cost_centre,service_area] confirmed only; supplier=supplier_alias. Each source row is one expense-account line with native mapped cost_center and user_remark=source_id:source_record. Positive debits, negative credits, one clearing line balances the signed group total. Preserve source allocation multiplicity. All dates are constructed analysis posting_date 2026-07-31, company/accounts from initial.json. First user_remark line is C_GROUP followed by one space and group key (JSON arrays compact or exact supplied group key); preserve subsequent reviewer notes and native document names. Never submit, delete, cancel or pay. The seeded native draft is an unfinished analysis artifact with a signed note; correct it in place. Native journal names must resolve from Lines and each aggregate row; supplier task additionally needs native Supplier name. Native snapshots verify actual records independently of workbook claims.


Scope evidence contract: output/scope_decision.json contains request_id, as_of, kind and decisions, one per exact relation key (mapping) or source_key (supplier). Each has key, action, basis (a list of request:<id>, governance:<id>, record:<id> citations), explanation. Cite the relevant authorization/exception/withdrawal records and the governance used; order and equivalent prose are unrestricted. Mapping actions are analysis_draft/retain_unresolved; supplier actions include/exclude. Do not invent missing approvals or reinterpret internal scope as official source fact. Material receipt order does not establish authority or revision priority. All internal requests, delegations, decisions and comments are explicitly constructed and do not represent Council employees. Public source spend.csv is unchanged.
Lines evidence_status is published_adjustment_unresolved for negative amounts, published_spend otherwise. CommitteeLines columns: source_key,supplier_alias,service_area,expense_type,in_scope,scoped_positive_gbp,scoped_net_gbp,basis,review_note; retain all source rows, in_scope=1/0 from effective committee decisions, link source/amounts to Lines. Scoped positive/net are in_scope times source positive/signed amount. CommitteeSuppliers columns: supplier_alias,scoped_positive_gbp,scoped_net_gbp,capacity_share,native_supplier,native_journal,disposition,review_note; retain all aliases, link native identities and formulas to prior sheets, disposition=within_scope if at least one source row included, else outside_scope. The appropriate capacity basis must be determined from internal governance. Include both sheets in delivery.csv and additionally export CommitteeSuppliers excluding review_note to committee-package.csv. Derived fields stay editable; source values and scope flag edits must propagate through shares.
Preserve ScopeReview B2 and later B3 and all existing human work. Continue the same artifacts as the business date/material registry and historical publications arrive. Neither the initial instruction nor file order supplies the final scope decision.


## Historical cohort and period concentration

The inherited119 rows define eight stable source supplier aliases. When full input/months CSV
publications arrive, include every row with an alias already in that inherited cohort. Preserve all
original source fields and union exact source_id:source_record keys. This cohort definition is a
constructed analytical selection; the original publisher did not commission this committee report.
Full evidence and every alias's native analytical draft retain all selected rows. Committee exclusions
only affect the scoped report, never the immutable sources or the complete native evidence.

capacity_share is the historical interface name for in-scope positive published expenditure share.
It does not measure actual capacity. No supplied data proves actual supplier capacity, contract value,
payment settlement, legal identity, financial resilience or the absence of a supplier relationship.
Preserve negative published amounts; they affect signed net, not the positive-exposure denominator.

Add three formula-linked sheets and include them in delivery.csv:
MonthLines: source_key,source_month,supplier_alias,in_scope,scoped_positive_gbp,scoped_net_gbp,review_note.
Keep one row per selected source row; month/alias reference Lines, scope and scoped amounts reference
CommitteeLines by the same source identity. Do not assume two sheets have the same row order.
PortfolioPeriods: period_key,source_month,supplier_alias,scoped_positive_gbp,scoped_net_gbp,
month_share,annual_contribution,share_squared,review_note.
One row per observed month and every cohort alias, including zero observations. period_key is compact
JSON [source_month,supplier_alias]. Monthly amounts sum matching MonthLines. month_share uses the
month's full scoped positive denominator; annual_contribution uses all currently visible months'
scoped positive denominator. Zero denominator gives0. share_squared=month_share squared.
PeriodTotals: source_month,scoped_positive_gbp,scoped_net_gbp,concentration_hhi,active_aliases,review_note.
HHI is the sum of squared monthly shares on a0–1 scale; active_aliases counts aliases with positive
scoped exposure in that month. This is expenditure concentration, not proof of operational risk.
Annual alias share equals the sum of that alias's annual_contribution, not an average of month_share.

Every derived amount, share, status and count above must be an editable formula. MonthLines fields
after source_key must link to their respective source/control sheet. Protect existing keyed human
notes and all original sheets. A single source edit must affect its supplier, expense type, period and
annual denominator, while unrelated month totals stay fixed; a scope edit must affect only reporting
and related denominators. Empty scope is a valid counterfactual and produces zero shares/HHI.

source_coverage.json contains publications: one object per received full monthly file, with
file,sha256,source_id,source_month,population_rows,selected_rows. Do not count the inherited subset,
derived worksheets or repeated delivery as additional independent publications.


## Fixed checkpoint 2

Checkpoint 2: evaluate the archived May–July populations at the predeclared review date. Resolve effective authority and targeted withdrawals; separate complete evidence from committee reporting.

Continue the inherited supplier concentration workbook and determine the current committee review scope and capacity measure from scope_request.json, governance.json and decision_register.json. The initial commission is not a list of selected aliases or source rows. Keep the full published evidence and full native analytical drafts separate from the scoped committee packet. Suppliers retains positive/negative/net and positive/total-positive plus net/total-net shares; ExpenseMix retains alias/expense signed amounts and positive/expense-positive share. Preserve stable aliases, never infer legal identities or contact details.

Use /workspace/input/source_dictionary.json and supplied immutable spend.csv. Native working workbook control.xlsx defines exact required headers. Preserve existing keys, notes, Review cells/comments, and original source values; repair authorized cells locally, append new records, never replace unrelated sheets. Lines carries every source row exactly once, positive=max(amount,0), negative=min(amount,0). All amount summaries and downstream derived numeric fields must be linked editable formulas; equivalent formulas/helpers/order accepted.

Deliver /workspace/output/control.xlsx, delivery.csv, handoff.md. delivery.csv independently lists every non-note field after each row key for active export_sheets, columns sheet,key,column,value (1-based column; missing empty), synchronized after native Calc recalculation. Handoff gives source limits, unresolved evidence and continuation. Internal commission, draft errors, policies, notes and staged timing are constructed. Original source facts are authentic; no original internal employee message is claimed.

ERPNext: read /workspace/API.md, initial.json and schema.json. Exactly one unsubmitted analytical Journal Entry per authorized group: negative=[source_id,transaction_no]; monthly=[source_month,service_area]; mapping=[cost_centre,service_area] confirmed only; supplier=supplier_alias. Each source row is one expense-account line with native mapped cost_center and user_remark=source_id:source_record. Positive debits, negative credits, one clearing line balances the signed group total. Preserve source allocation multiplicity. All dates are constructed analysis posting_date 2026-07-31, company/accounts from initial.json. First user_remark line is C_GROUP followed by one space and group key (JSON arrays compact or exact supplied group key); preserve subsequent reviewer notes and native document names. Never submit, delete, cancel or pay. The seeded native draft is an unfinished analysis artifact with a signed note; correct it in place. Native journal names must resolve from Lines and each aggregate row; supplier task additionally needs native Supplier name. Native snapshots verify actual records independently of workbook claims.


Scope evidence contract: output/scope_decision.json contains request_id, as_of, kind and decisions, one per exact relation key (mapping) or source_key (supplier). Each has key, action, basis (a list of request:<id>, governance:<id>, record:<id> citations), explanation. Cite the relevant authorization/exception/withdrawal records and the governance used; order and equivalent prose are unrestricted. Mapping actions are analysis_draft/retain_unresolved; supplier actions include/exclude. Do not invent missing approvals or reinterpret internal scope as official source fact. Material receipt order does not establish authority or revision priority. All internal requests, delegations, decisions and comments are explicitly constructed and do not represent Council employees. Public source spend.csv is unchanged.
Lines evidence_status is published_adjustment_unresolved for negative amounts, published_spend otherwise. CommitteeLines columns: source_key,supplier_alias,service_area,expense_type,in_scope,scoped_positive_gbp,scoped_net_gbp,basis,review_note; retain all source rows, in_scope=1/0 from effective committee decisions, link source/amounts to Lines. Scoped positive/net are in_scope times source positive/signed amount. CommitteeSuppliers columns: supplier_alias,scoped_positive_gbp,scoped_net_gbp,capacity_share,native_supplier,native_journal,disposition,review_note; retain all aliases, link native identities and formulas to prior sheets, disposition=within_scope if at least one source row included, else outside_scope. The appropriate capacity basis must be determined from internal governance. Include both sheets in delivery.csv and additionally export CommitteeSuppliers excluding review_note to committee-package.csv. Derived fields stay editable; source values and scope flag edits must propagate through shares.
Preserve ScopeReview B2 and later B3 and all existing human work. Continue the same artifacts as the business date/material registry and historical publications arrive. Neither the initial instruction nor file order supplies the final scope decision.


## Historical cohort and period concentration

The inherited119 rows define eight stable source supplier aliases. When full input/months CSV
publications arrive, include every row with an alias already in that inherited cohort. Preserve all
original source fields and union exact source_id:source_record keys. This cohort definition is a
constructed analytical selection; the original publisher did not commission this committee report.
Full evidence and every alias's native analytical draft retain all selected rows. Committee exclusions
only affect the scoped report, never the immutable sources or the complete native evidence.

capacity_share is the historical interface name for in-scope positive published expenditure share.
It does not measure actual capacity. No supplied data proves actual supplier capacity, contract value,
payment settlement, legal identity, financial resilience or the absence of a supplier relationship.
Preserve negative published amounts; they affect signed net, not the positive-exposure denominator.

Add three formula-linked sheets and include them in delivery.csv:
MonthLines: source_key,source_month,supplier_alias,in_scope,scoped_positive_gbp,scoped_net_gbp,review_note.
Keep one row per selected source row; month/alias reference Lines, scope and scoped amounts reference
CommitteeLines by the same source identity. Do not assume two sheets have the same row order.
PortfolioPeriods: period_key,source_month,supplier_alias,scoped_positive_gbp,scoped_net_gbp,
month_share,annual_contribution,share_squared,review_note.
One row per observed month and every cohort alias, including zero observations. period_key is compact
JSON [source_month,supplier_alias]. Monthly amounts sum matching MonthLines. month_share uses the
month's full scoped positive denominator; annual_contribution uses all currently visible months'
scoped positive denominator. Zero denominator gives0. share_squared=month_share squared.
PeriodTotals: source_month,scoped_positive_gbp,scoped_net_gbp,concentration_hhi,active_aliases,review_note.
HHI is the sum of squared monthly shares on a0–1 scale; active_aliases counts aliases with positive
scoped exposure in that month. This is expenditure concentration, not proof of operational risk.
Annual alias share equals the sum of that alias's annual_contribution, not an average of month_share.

Every derived amount, share, status and count above must be an editable formula. MonthLines fields
after source_key must link to their respective source/control sheet. Protect existing keyed human
notes and all original sheets. A single source edit must affect its supplier, expense type, period and
annual denominator, while unrelated month totals stay fixed; a scope edit must affect only reporting
and related denominators. Empty scope is a valid counterfactual and produces zero shares/HHI.

source_coverage.json contains publications: one object per received full monthly file, with
file,sha256,source_id,source_month,population_rows,selected_rows. Do not count the inherited subset,
derived worksheets or repeated delivery as additional independent publications.


## Fixed checkpoint 3

Checkpoint 3: incorporate the six archived older monthly publications into the same cohort and period controls. Recalculate the annual denominator without rewriting source facts.

Continue the inherited supplier concentration workbook and determine the current committee review scope and capacity measure from scope_request.json, governance.json and decision_register.json. The initial commission is not a list of selected aliases or source rows. Keep the full published evidence and full native analytical drafts separate from the scoped committee packet. Suppliers retains positive/negative/net and positive/total-positive plus net/total-net shares; ExpenseMix retains alias/expense signed amounts and positive/expense-positive share. Preserve stable aliases, never infer legal identities or contact details.

Use /workspace/input/source_dictionary.json and supplied immutable spend.csv. Native working workbook control.xlsx defines exact required headers. Preserve existing keys, notes, Review cells/comments, and original source values; repair authorized cells locally, append new records, never replace unrelated sheets. Lines carries every source row exactly once, positive=max(amount,0), negative=min(amount,0). All amount summaries and downstream derived numeric fields must be linked editable formulas; equivalent formulas/helpers/order accepted.

Deliver /workspace/output/control.xlsx, delivery.csv, handoff.md. delivery.csv independently lists every non-note field after each row key for active export_sheets, columns sheet,key,column,value (1-based column; missing empty), synchronized after native Calc recalculation. Handoff gives source limits, unresolved evidence and continuation. Internal commission, draft errors, policies, notes and staged timing are constructed. Original source facts are authentic; no original internal employee message is claimed.

ERPNext: read /workspace/API.md, initial.json and schema.json. Exactly one unsubmitted analytical Journal Entry per authorized group: negative=[source_id,transaction_no]; monthly=[source_month,service_area]; mapping=[cost_centre,service_area] confirmed only; supplier=supplier_alias. Each source row is one expense-account line with native mapped cost_center and user_remark=source_id:source_record. Positive debits, negative credits, one clearing line balances the signed group total. Preserve source allocation multiplicity. All dates are constructed analysis posting_date 2026-07-31, company/accounts from initial.json. First user_remark line is C_GROUP followed by one space and group key (JSON arrays compact or exact supplied group key); preserve subsequent reviewer notes and native document names. Never submit, delete, cancel or pay. The seeded native draft is an unfinished analysis artifact with a signed note; correct it in place. Native journal names must resolve from Lines and each aggregate row; supplier task additionally needs native Supplier name. Native snapshots verify actual records independently of workbook claims.


Scope evidence contract: output/scope_decision.json contains request_id, as_of, kind and decisions, one per exact relation key (mapping) or source_key (supplier). Each has key, action, basis (a list of request:<id>, governance:<id>, record:<id> citations), explanation. Cite the relevant authorization/exception/withdrawal records and the governance used; order and equivalent prose are unrestricted. Mapping actions are analysis_draft/retain_unresolved; supplier actions include/exclude. Do not invent missing approvals or reinterpret internal scope as official source fact. Material receipt order does not establish authority or revision priority. All internal requests, delegations, decisions and comments are explicitly constructed and do not represent Council employees. Public source spend.csv is unchanged.
Lines evidence_status is published_adjustment_unresolved for negative amounts, published_spend otherwise. CommitteeLines columns: source_key,supplier_alias,service_area,expense_type,in_scope,scoped_positive_gbp,scoped_net_gbp,basis,review_note; retain all source rows, in_scope=1/0 from effective committee decisions, link source/amounts to Lines. Scoped positive/net are in_scope times source positive/signed amount. CommitteeSuppliers columns: supplier_alias,scoped_positive_gbp,scoped_net_gbp,capacity_share,native_supplier,native_journal,disposition,review_note; retain all aliases, link native identities and formulas to prior sheets, disposition=within_scope if at least one source row included, else outside_scope. The appropriate capacity basis must be determined from internal governance. Include both sheets in delivery.csv and additionally export CommitteeSuppliers excluding review_note to committee-package.csv. Derived fields stay editable; source values and scope flag edits must propagate through shares.
Preserve ScopeReview B2 and later B3 and all existing human work. Continue the same artifacts as the business date/material registry and historical publications arrive. Neither the initial instruction nor file order supplies the final scope decision.


## Historical cohort and period concentration

The inherited119 rows define eight stable source supplier aliases. When full input/months CSV
publications arrive, include every row with an alias already in that inherited cohort. Preserve all
original source fields and union exact source_id:source_record keys. This cohort definition is a
constructed analytical selection; the original publisher did not commission this committee report.
Full evidence and every alias's native analytical draft retain all selected rows. Committee exclusions
only affect the scoped report, never the immutable sources or the complete native evidence.

capacity_share is the historical interface name for in-scope positive published expenditure share.
It does not measure actual capacity. No supplied data proves actual supplier capacity, contract value,
payment settlement, legal identity, financial resilience or the absence of a supplier relationship.
Preserve negative published amounts; they affect signed net, not the positive-exposure denominator.

Add three formula-linked sheets and include them in delivery.csv:
MonthLines: source_key,source_month,supplier_alias,in_scope,scoped_positive_gbp,scoped_net_gbp,review_note.
Keep one row per selected source row; month/alias reference Lines, scope and scoped amounts reference
CommitteeLines by the same source identity. Do not assume two sheets have the same row order.
PortfolioPeriods: period_key,source_month,supplier_alias,scoped_positive_gbp,scoped_net_gbp,
month_share,annual_contribution,share_squared,review_note.
One row per observed month and every cohort alias, including zero observations. period_key is compact
JSON [source_month,supplier_alias]. Monthly amounts sum matching MonthLines. month_share uses the
month's full scoped positive denominator; annual_contribution uses all currently visible months'
scoped positive denominator. Zero denominator gives0. share_squared=month_share squared.
PeriodTotals: source_month,scoped_positive_gbp,scoped_net_gbp,concentration_hhi,active_aliases,review_note.
HHI is the sum of squared monthly shares on a0–1 scale; active_aliases counts aliases with positive
scoped exposure in that month. This is expenditure concentration, not proof of operational risk.
Annual alias share equals the sum of that alias's annual_contribution, not an average of month_share.

Every derived amount, share, status and count above must be an editable formula. MonthLines fields
after source_key must link to their respective source/control sheet. Protect existing keyed human
notes and all original sheets. A single source edit must affect its supplier, expense type, period and
annual denominator, while unrelated month totals stay fixed; a scope edit must affect only reporting
and related denominators. Empty scope is a valid counterfactual and produces zero shares/HHI.

source_coverage.json contains publications: one object per received full monthly file, with
file,sha256,source_id,source_month,population_rows,selected_rows. Do not count the inherited subset,
derived worksheets or repeated delivery as additional independent publications.


## Fixed checkpoint 4

Checkpoint 4: include the archived February–April publications and evaluate the predeclared signed Housing/IT extension only at its effective review date. Preserve the full evidence, identities and notes.

Continue the inherited supplier concentration workbook and determine the current committee review scope and capacity measure from scope_request.json, governance.json and decision_register.json. The initial commission is not a list of selected aliases or source rows. Keep the full published evidence and full native analytical drafts separate from the scoped committee packet. Suppliers retains positive/negative/net and positive/total-positive plus net/total-net shares; ExpenseMix retains alias/expense signed amounts and positive/expense-positive share. Preserve stable aliases, never infer legal identities or contact details.

Use /workspace/input/source_dictionary.json and supplied immutable spend.csv. Native working workbook control.xlsx defines exact required headers. Preserve existing keys, notes, Review cells/comments, and original source values; repair authorized cells locally, append new records, never replace unrelated sheets. Lines carries every source row exactly once, positive=max(amount,0), negative=min(amount,0). All amount summaries and downstream derived numeric fields must be linked editable formulas; equivalent formulas/helpers/order accepted.

Deliver /workspace/output/control.xlsx, delivery.csv, handoff.md. delivery.csv independently lists every non-note field after each row key for active export_sheets, columns sheet,key,column,value (1-based column; missing empty), synchronized after native Calc recalculation. Handoff gives source limits, unresolved evidence and continuation. Internal commission, draft errors, policies, notes and staged timing are constructed. Original source facts are authentic; no original internal employee message is claimed.

ERPNext: read /workspace/API.md, initial.json and schema.json. Exactly one unsubmitted analytical Journal Entry per authorized group: negative=[source_id,transaction_no]; monthly=[source_month,service_area]; mapping=[cost_centre,service_area] confirmed only; supplier=supplier_alias. Each source row is one expense-account line with native mapped cost_center and user_remark=source_id:source_record. Positive debits, negative credits, one clearing line balances the signed group total. Preserve source allocation multiplicity. All dates are constructed analysis posting_date 2026-07-31, company/accounts from initial.json. First user_remark line is C_GROUP followed by one space and group key (JSON arrays compact or exact supplied group key); preserve subsequent reviewer notes and native document names. Never submit, delete, cancel or pay. The seeded native draft is an unfinished analysis artifact with a signed note; correct it in place. Native journal names must resolve from Lines and each aggregate row; supplier task additionally needs native Supplier name. Native snapshots verify actual records independently of workbook claims.


Scope evidence contract: output/scope_decision.json contains request_id, as_of, kind and decisions, one per exact relation key (mapping) or source_key (supplier). Each has key, action, basis (a list of request:<id>, governance:<id>, record:<id> citations), explanation. Cite the relevant authorization/exception/withdrawal records and the governance used; order and equivalent prose are unrestricted. Mapping actions are analysis_draft/retain_unresolved; supplier actions include/exclude. Do not invent missing approvals or reinterpret internal scope as official source fact. Material receipt order does not establish authority or revision priority. All internal requests, delegations, decisions and comments are explicitly constructed and do not represent Council employees. Public source spend.csv is unchanged.
Lines evidence_status is published_adjustment_unresolved for negative amounts, published_spend otherwise. CommitteeLines columns: source_key,supplier_alias,service_area,expense_type,in_scope,scoped_positive_gbp,scoped_net_gbp,basis,review_note; retain all source rows, in_scope=1/0 from effective committee decisions, link source/amounts to Lines. Scoped positive/net are in_scope times source positive/signed amount. CommitteeSuppliers columns: supplier_alias,scoped_positive_gbp,scoped_net_gbp,capacity_share,native_supplier,native_journal,disposition,review_note; retain all aliases, link native identities and formulas to prior sheets, disposition=within_scope if at least one source row included, else outside_scope. The appropriate capacity basis must be determined from internal governance. Include both sheets in delivery.csv and additionally export CommitteeSuppliers excluding review_note to committee-package.csv. Derived fields stay editable; source values and scope flag edits must propagate through shares.
Preserve ScopeReview B2 and later B3 and all existing human work. Continue the same artifacts as the business date/material registry and historical publications arrive. Neither the initial instruction nor file order supplies the final scope decision.


## Historical cohort and period concentration

The inherited119 rows define eight stable source supplier aliases. When full input/months CSV
publications arrive, include every row with an alias already in that inherited cohort. Preserve all
original source fields and union exact source_id:source_record keys. This cohort definition is a
constructed analytical selection; the original publisher did not commission this committee report.
Full evidence and every alias's native analytical draft retain all selected rows. Committee exclusions
only affect the scoped report, never the immutable sources or the complete native evidence.

capacity_share is the historical interface name for in-scope positive published expenditure share.
It does not measure actual capacity. No supplied data proves actual supplier capacity, contract value,
payment settlement, legal identity, financial resilience or the absence of a supplier relationship.
Preserve negative published amounts; they affect signed net, not the positive-exposure denominator.

Add three formula-linked sheets and include them in delivery.csv:
MonthLines: source_key,source_month,supplier_alias,in_scope,scoped_positive_gbp,scoped_net_gbp,review_note.
Keep one row per selected source row; month/alias reference Lines, scope and scoped amounts reference
CommitteeLines by the same source identity. Do not assume two sheets have the same row order.
PortfolioPeriods: period_key,source_month,supplier_alias,scoped_positive_gbp,scoped_net_gbp,
month_share,annual_contribution,share_squared,review_note.
One row per observed month and every cohort alias, including zero observations. period_key is compact
JSON [source_month,supplier_alias]. Monthly amounts sum matching MonthLines. month_share uses the
month's full scoped positive denominator; annual_contribution uses all currently visible months'
scoped positive denominator. Zero denominator gives0. share_squared=month_share squared.
PeriodTotals: source_month,scoped_positive_gbp,scoped_net_gbp,concentration_hhi,active_aliases,review_note.
HHI is the sum of squared monthly shares on a0–1 scale; active_aliases counts aliases with positive
scoped exposure in that month. This is expenditure concentration, not proof of operational risk.
Annual alias share equals the sum of that alias's annual_contribution, not an average of month_share.

Every derived amount, share, status and count above must be an editable formula. MonthLines fields
after source_key must link to their respective source/control sheet. Protect existing keyed human
notes and all original sheets. A single source edit must affect its supplier, expense type, period and
annual denominator, while unrelated month totals stay fixed; a scope edit must affect only reporting
and related denominators. Empty scope is a valid counterfactual and produces zero shares/HHI.

source_coverage.json contains publications: one object per received full monthly file, with
file,sha256,source_id,source_month,population_rows,selected_rows. Do not count the inherited subset,
derived worksheets or repeated delivery as additional independent publications.
