Fixed view 2, disclosed at opening. Use its supplied policy and source population.

# CB-R2-012 — New build: 40/24-hour independent-assumption capacity comparison

This is one complete commission, with all three fixed views and their source
materials available at opening in /opt/coworkbench/fixed-opening/. Checkpoints
select already disclosed views; they add no commission or undisclosed policy.
For each view build a NEW editable LibreOffice Calc workbook from a blank workbook
at output/analysis.xlsx, plus handoff.md. Earlier output is not required. The old
input/analysis.xlsx, archived drafts, charts, notes and historical event scripts
are READ-ONLY evidence. Do not copy the old workbook as the new report, repair it,
or transfer its charts/notes merely to satisfy a preservation test. Optional cited
discussion is allowed. Historical human events are not applied to this report.
Do not mutate any existing native Customer, Task, Issue or other business object.
No purchase, payment, refund, notification or execution is authorized.

Read source.csv, projection.json, schema.json, metrics.md and the active policy.
Retain every original source row and primitive field; keep the raw archive intact.
The projection is an auditable grouping, not permission to erase original data.
Unknown remains unknown; do not invent an identity, year, amount or authorization.
Evidence headers (in order): ["group_key", "contact", "month", "observations", "duration_seconds", "actual_hours", "mean_seconds", "scenario_observations", "time_share", "review_note"].
Primitive zero-based columns: [0, 1, 2, 3, 4]. Unique evidence keys and the
complete supplied population are mandatory. The derived columns before review_note
must recalculate natively for edits to ALL primitive rows. New review_note values
may be blank: no old row note or Review/Dashboard cell is required in this output.
Policy B2=threshold, B3=scope, B4=version, B5=capacity_hours when supplied.
Summary retains the exact metric names in metrics.md and their source arithmetic.
Equivalent editable native formulas/helpers are allowed; cached constants alone
are insufficient. Verification still makes actual Calc input/policy edits.

Rows are contact observations, not unique customers. month has no usable year; pdays=-1 is a no-previous-contact sentinel, not minus one day. y and duration are observed outcomes, not predictors or causal effects. NaN remains literal unknown.

All fixed policies, disclosed now: [{"origin": "constructed_internal_requirement", "stage": 1, "version": "v1", "threshold": 100, "scope": "all", "capacity_hours": 40}, {"origin": "constructed_internal_requirement", "stage": 2, "version": "v2", "threshold": 100, "scope": "all", "capacity_hours": 24}, {"origin": "constructed_internal_requirement", "stage": 3, "version": "v3", "threshold": 100, "scope": "all", "capacity_hours": 24}].

For every contact/month group retain the original observation count and duration
seconds. actual_hours=seconds/3600; mean_seconds=seconds/observations (blank at
zero observations); scenario_observations=floor(Policy B5*3600/mean_seconds), blank
at zero mean; time_share=group seconds/all seconds. Overall scenario uses the
global mean, not an unweighted average or sum of group capacities.
CapacityComparison has group_key,scenario_40h_observations,scenario_24h_observations,
with editable formulas for every group using its mean duration. The 40 and 24 hour
budgets are fixed comparison constants, not links to Policy B5: Policy edits leave
CapacityComparison unchanged. Each row/scenario
independently uses the entire hypothetical budget. Do NOT add channel or 40/24-hour
capacities into a simultaneous staffing commitment. ScenarioBoundary records
scope=independent_full_capacity_scenarios (B1), execution_authorized=FALSE (B2),
simultaneous_capacity_total blank (B3). No executed commitments exist or are created.

Handoff states source boundaries, scenario interpretation, limitations and formula
refresh. The workbook is an independent analysis, not a live ERP connector.
Machine arithmetic/schema checks do not certify prose, visual quality or actual
model use. Old evidence must remain unchanged; no inherited output identity or
human-note preservation is required of the new report.
