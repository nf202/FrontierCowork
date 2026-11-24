Finance revised the shortfall price and budget. Reconcile the changed recommendation without rewriting the earlier study or implemented work.

## Historical workload stress study after the implemented schedule

Continue the fourteen-stage review plan. Keep all original native Projects/Tasks,
dates, completed artifacts and sealed commitments unchanged. The additional study
is a prospective staffing comparison, not permission to implement a new schedule.

Read the sixteen independent FSA quarterly publications in input/history-quarters/.
Each is a published list of observations, not a distinct-event count or an estimate
of our future incidents. Keep all fourteen supplied columns, missing values and
encoding warnings exactly. A repeated notice in different publications remains a
separate observation. Unknown families are not merged. The source periods are
calendar quarters; the publisher's fiscal-quarter label is retained separately.

The constructed internal rate card, input/history_rates.xlsx, specifies screening
hours per observation, extra hours for a literal Salmonella mention, and hours per
planning unit. These are costing assumptions, not FSA estimates or measured agent
time. Extract the current finance terms from input/history_finance.json. Use every
quarter, including quarters without Salmonella mentions. A case-insensitive literal
substring in RiskToConsumers is a routing flag, not a diagnosis or full hazard
classification. Do not silently repair the source text.

Build output/history_budget.xlsx, with these core sheets and headers. Keyed row
reordering, helper sheets and equivalent formulas are accepted. All derived cells
must recalculate in real Calc when their actual inputs change.

- Observations: the fourteen source columns, then salmonella_flag (0/1 formula).
- Quarters: source_file, period_start, observations, salmonella_mentions,
  screening_hours, planning_units. Counts depend on Observations; hours are
  observations*base_hours + salmonella_mentions*extra_hours; units are the ceiling
  of hours/unit_hours. All sixteen source files contribute independently.
- Rates: setting,value; include base_hours,extra_hours,unit_hours,shortfall_penalty,
  budget_cap. The first three are the rate card; the last two are the current
  constructed finance terms. No implicit currency conversion is involved.
- Packages: package,fee,cover_units,renewal_feasible. Fee and cover_units come from
  the original input/contingency.json, with cover_units equal to the number of
  distinct extra_w_slots. Feasibility comes from the actual, unexecuted stage14
  renewal results retained in output/contingency.json. A unit in this new study is
  a hypothetical coverage unit; this does not change any earlier slot availability.
- Stress: source_file,package,planning_units,uncovered_units,scenario_fee. For
  each of the16×3 pairs, uncovered_units=max(0,planning_units-cover_units), and
  scenario_fee=package fee+shortfall_penalty*uncovered_units. A fee is paid once
  per alternative scenario, not summed across mutually exclusive quarters.
- Summary: package,mean_fee,tail_mean_fee,within_budget,renewal_feasible,eligible.
  Mean is over sixteen scenarios. Tail mean is the arithmetic mean of the four
  largest scenario fees (equal-weight worst25%, including ties). within_budget
  tests tail_mean_fee<=budget_cap; eligible requires it AND renewal_feasible.
  Select by minimum (tail_mean_fee,mean_fee,package fee,package name) among eligible
  packages. If none is eligible, say so without silently increasing the budget.
- Review: retain B1 from the rate-card workbook and any later human B2.

Stage15 uses the initial finance terms. At first entry, save
history_budget_baseline.json mapping every existing output relative path to its
SHA256 and preserve all those bytes thereafter. Save current four deliverables
(workbook, result JSON, baseline JSON and handoff) under history_budget_archive/stage-15/.
Stage16 receives revised finance terms and a human note. Recompute the same
comparison; preserve the old study and all earlier work. Archive stage16 similarly.

output/history_budget.json contains stage, source_sha256 (all16 filename→SHA256),
finance_sha256, rate_card_sha256, baseline_sha256, selected_package (string or null),
summary (package→mean_fee,tail_mean_fee,eligible), and these explicit boundaries:
historical_observations_are_forecast=false, proposal_executed=false,
original_commitment_preserved=true. Explain any changed recommendation using
current terms, observed source totals and the previous study. Distinguish the
unexecuted stage14 renewal feasibility from the already applied stage13 schedule.
Do not rewrite either history to fit the recommendation.

The source data are genuine public observations. Rate cards, finance terms,
internal workflow, delivery order and human feedback are disclosed constructions.
Neither the source quantity nor this workload proxy proves twenty minutes of
effective model work or a final feature certification.
