# Portfolio phase 4 — distribution audit, no method approval

## Frozen received history
The four received phase-3 files remain unchanged in output and have exact byte copies in portfolio-history/received-stage03/. Hashes are recorded in portfolio_state.json. Recording these bytes is not an endorsement of prior analytical correctness. Original notes, chart and labels remain in the frozen workbook. The new Review table also carries received human text verbatim, with its source cell/key identified.

## Population and native calculations
portfolio.xlsx uses all 440 observations, not only the earlier Region 2 display. Records preserves all nine primitives and has a native six-category raw_total formula on every row. Distribution has one row per source category, with n=440 as each denominator. Inclusive linear quantiles use position (n−1)p and interpolate adjacent values. The constructed upper fence is Q3+1.5×(Q3−Q1); above_fence counts strictly greater values. All counts, statistics and totals are native Calc formulas referencing Records. No observations were capped, removed or labelled erroneous.

| Category | n | Minimum | Q1 | Median | Q3 | Maximum | Upper fence | Above fence |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Fresh | 440 | 3 | 3127.75 | 8504 | 16933.75 | 112151 | 37642.75 | 20 |
| Milk | 440 | 55 | 1533 | 3627 | 7190.25 | 73498 | 15676.125 | 28 |
| Grocery | 440 | 3 | 2153 | 4755.5 | 10655.75 | 92780 | 23409.875 | 24 |
| Frozen | 440 | 25 | 742.25 | 1526 | 3554.25 | 60869 | 7772.25 | 43 |
| Detergents_Paper | 440 | 3 | 256.75 | 816.5 | 3922 | 40827 | 9419.875 | 30 |
| Delicassen | 440 | 3 | 408.25 | 965.5 | 1820.25 | 47943 | 3938.25 | 27 |

## Literal sample structure
There are two channels and three regions; the six observed strata are nonempty. These counts describe the actual sample, not a balanced target population.
- Channel 1, Region 1: 59 observations.
- Channel 1, Region 2: 28 observations.
- Channel 1, Region 3: 211 observations.
- Channel 2, Region 1: 18 observations.
- Channel 2, Region 2: 19 observations.
- Channel 2, Region 3: 105 observations.

## Approval and analytical boundary
Method approval is **false**. No method record or approved method is commissioned at phase 4; method_sha256 is null. Capped sensitivity and stratum statistics begin at phase 5; channel-gap decomposition requires the scheduled phase-6 review. Leave-region-out comparisons, priority decisions and alternative weighting are later commissioned analyses, not results asserted here. This audit makes no channel superiority or causal claim.

## Checks and continuation
Reconciled all 440 unique source locators and preserved source inputs. Independently checked every distribution statistic and strict fence count against the source; tested a temporary monetary edit in the last record and verified native distribution and raw_total recalculation, then restored the input before saving. Source rows are locators, not customer identities. Monetary inputs in Records remain editable; Channel and Region are literal inputs. At this phase they do not filter the full-population distributions. Changes within the stated taxonomy can feed later formulas; population/taxonomy expansion is outside this commission.
Phase-4 portfolio workbook, state and this handoff are archived byte-for-byte in portfolio-history/stage-04/. Later phases must append history rather than rewrite archives. portfolio.csv and portfolio_method.json become required from phase 5 and are not issued prematurely.

## Genuine facts versus constructed rules
The source is UCI Wholesale Customers, CC BY 4.0 (https://archive.ics.uci.edu/static/public/292/data.csv). Original expenditure observations and Channel/Region fields are genuine. These are annual expenditures in published monetary units, not quantities, profit, demand change or intervention outcomes. Currency identity, named customers, time trends and causal benefits are not established. The commission, review notes, approval workflow and sensitivity fence are constructed internal context. Large observations are not automatically errors. No inventory, purchasing or marketing action is authorized.


## Phase 5 — capped sensitivity and complete strata (current state)
Continued the phase-4 portfolio in LibreOffice Calc. Added six distinctly named capped category columns, capped_total, amount_reduction and affected_categories; no primitive value was replaced. Each cap is MIN(original, the corresponding full-440 upper fence). Full-sample fences remain the method for later omission studies; they are not to be refitted on reduced populations. The method is a descriptive sensitivity construction, not a determination of erroneous observations.

Raw total expenditure across all 440 rows is **14,619,500.000** published monetary units. The capped sensitivity total is **13,115,939.250**, a reduction of **1,503,560.750** (10.28% of raw). **108 of 440** observations have at least one category above its fence. This amount reduction is mathematical, not a saving, profit or intervention outcome.

Groups contains **84 unique rows**: 2 modes × 2 channels × 3 regions × 7 measures (six categories plus row-wise Total). Each n counts observations in that actual channel-region stratum; each mean is that stratum total divided by its n. No balancing, synthetic observations or imputation was used. The same n applies to raw and capped modes and all seven measures within a stratum.

| Channel | Region | n | small_sample (n<20) |
|---|---|---:|---:|
| 1 | 1 | 59 | 0 |
| 1 | 2 | 28 | 0 |
| 1 | 3 | 211 | 0 |
| 2 | 1 | 18 | 1 |
| 2 | 2 | 19 | 1 |
| 2 | 3 | 105 | 0 |

Channel-level descriptive checks, with denominators equal to actual channel counts (not averages of stratum means):

| Channel | n | Raw mean Total | Capped mean Total |
|---|---:|---:|---:|
| 1 | 298 | 26,844.191 | 24,629.732 |
| 2 | 142 | 46,619.232 | 40,678.021 |

Channel 2 minus Channel 1 mean Total is 19,775.041 raw and 16,048.289 capped. These are genuine sample expenditure contrasts under the stated views, not causal effects or evidence of a beneficial action. The smaller channel-region strata and unequal regional/channel mix limit interpretation. Composition-versus-within decomposition and standardized contrasts are not yet commissioned at this phase and are not asserted here.

### Submitted method, not approved
portfolio_method.json records the exact source hash, all six categories in source order, n=440, inclusive linear quantile rule, multiplier 1.5 and sensitivity-only purpose. It is submitted for the scheduled human scope/method review; **method_approved remains false and method_sha256 remains null** in state. No approval is inferred from successful arithmetic checks. The historical method bytes must not be regenerated after approval; hypothetical workbook edits do not amend that record.

### Verification, export and retention
Verified all capped calculations and all 84 stratum results independently against native Records values. A temporary last-row monetary input plus Channel and Region change verified propagation into fences, caps, stratum n/totals/means and small_sample flags; restored all original inputs before saving. Existing Review rows and exact human text were preserved. All 440 keys and nine primitive columns still match source.csv.

portfolio.csv exports every core field of Distribution (6 rows), Records (440 rows, 19 fields) and Groups (84 rows), using the commissioned JSON-array keys. There are 9,086 field rows plus the header. CSV reflects the recalculated native workbook, not hypothetical tests. The current five portfolio artifacts are archived exactly in portfolio-history/stage-05/. Received phase-3 files and stage-04 archive remain byte-identical. Earlier narrative is historical; this section supersedes its statement that caps and the method record are deferred. No later comparisons or approval are fabricated.


## Phase 6 — scoped method approval and full-region comparisons (current state)
Read input/portfolio_approval.json: approved=true, no blocking reasons, scope “method/source only, not numerical correctness or production”. The scheduled human note is retained verbatim in Review, together with every earlier Review row. Confirmed portfolio_method.json is byte-identical to portfolio-approved/method.json; the submitted phase-5 method was not regenerated. State now records method_approved=true and the approved-byte SHA-256. This does not approve previous arithmetic, production use, source deletion, action or causal claims.

Added 42 Decomposition rows (2 modes × 7 measures × 3 regions) and 14 Comparison rows (2 modes × 7 measures), all with omitted_region=0 and reference_weights=observed. Both the raw and separately capped views remain. The complete population is still 440; Channel 1 n=298 and Channel 2 n=142. Channel-region counts remain (59,28,211) and (18,19,105). Within each channel, the regional share denominator is its own channel n, not 440. Observed common-region weights pool both channels: Region 1=77/440, Region 2=47/440, Region 3=316/440. Both channels are standardized to that same distribution. Stratum means use their actual stratum counts, including the small Channel 2 strata of 18 and 19.

The signed unstandardized gap is Channel2 mean minus Channel1 mean. The within component weights each stratum mean difference by the average of the two channel shares; the composition component weights the difference in channel shares by the average of the stratum means. Their sums reconstruct the unstandardized gap. This symmetric algebraic decomposition is not a causal partition. Observed standardization is a different descriptive contrast: weighted channel means use pooled weights, followed by Channel2 minus Channel1. symmetric_gap is twice that signed standardized gap divided by the sum of standardized means (zero if both means are zero), not growth or a return estimate.

| Mode | Measure | Unstandardized gap | Within sum | Composition sum | Standardized gap | Symmetric gap |
|---|---|---:|---:|---:|---:|---:|
| raw | Fresh | -4,571.236 | -4,675.919 | 104.682 | -4,719.858 | -0.4249 |
| raw | Milk | 7,264.775 | 7,330.633 | -65.857 | 7,327.597 | 1.0333 |
| raw | Grocery | 12,360.715 | 12,437.801 | -77.087 | 12,468.798 | 1.2224 |
| raw | Frozen | -2,095.639 | -2,118.505 | 22.866 | -2,083.741 | -0.7590 |
| raw | Detergents_Paper | 6,478.947 | 6,507.959 | -29.013 | 6,509.814 | 1.6122 |
| raw | Delicassen | 337.480 | 347.586 | -10.106 | 353.453 | 0.2216 |
| raw | Total | 19,775.041 | 19,829.555 | -54.514 | 19,856.064 | 0.5399 |
| capped | Fresh | -3,746.368 | -3,858.854 | 112.486 | -3,898.762 | -0.3672 |
| capped | Milk | 5,609.973 | 5,682.214 | -72.241 | 5,682.462 | 0.9383 |
| capped | Grocery | 10,145.524 | 10,226.096 | -80.572 | 10,258.329 | 1.1280 |
| capped | Frozen | -1,310.561 | -1,280.530 | -30.030 | -1,262.436 | -0.5476 |
| capped | Detergents_Paper | 4,964.117 | 4,996.716 | -32.599 | 4,999.843 | 1.5230 |
| capped | Delicassen | 385.602 | 397.952 | -12.350 | 400.961 | 0.2989 |
| capped | Total | 16,048.289 | 16,163.594 | -115.305 | 16,180.397 | 0.4948 |

Raw Total's Channel2-minus-Channel1 gap is about 19,775 published monetary units per observation; capping reduces the gap to about 16,048. The table shows that category signs differ: Fresh and Frozen are lower in Channel 2 in both views, whereas Milk, Grocery and Detergents_Paper are higher. Delicassen is more sensitive to capping. These are genuine sample expenditure patterns under the stated descriptive construction, not quantities, demand, profitability or effects of changing channel. Differences in composition and the small strata remain limitations even when gaps are large. No category priority is assigned before the commissioned scenario checks.

All 42 decomposition rows and 14 comparisons were independently checked against Records, including exact reconstruction up to floating-point tolerance. Native recalculation was tested by temporarily changing a later row's monetary input, Channel and Region while preserving all six strata; comparisons and components matched independent recalculations. Original inputs were restored before saving and export. CSV now contains every field of all five commissioned core tables, 9,758 field rows plus its header. Records retains source values, and Review retains the approved scope note and earlier human text.

The current five portfolio artifacts are archived in portfolio-history/stage-06/. All earlier archives, the four current received-stage03 files, and approved method bytes remain unchanged. Region omissions, uniform weighting and decision thresholds remain future scheduled work, not silently added results. The approval record is historical and must not change when hypothetical workbook inputs recalculate.


## Phase 7 — leave-one-region-out sensitivity (current state)
Added each separate omission 1, 2 and 3 while retaining every full-region formula/result (omitted_region=0) and every existing Review row verbatim. There are now 126 unique Decomposition rows and 56 unique observed-weight Comparison rows across two modes, seven measures and four scenarios. Omission scenarios include only their two active regions; the full scenario includes three.

This is deliberate analytical deletion for sensitivity, not a claim that a region is missing, a new population arrived, or original records should be erased. All 440 source observations remain in Records. Capped amounts still link the category fences computed from all 440 observations. No omission-specific fences were fitted. Editing an original monetary input natively refreshes the full-sample fence and then every scenario using it; a Channel/Region edit updates membership, counts, shares and weights under the bounded two-channel/three-region taxonomy.

### Scenario denominators and common observed weights
| Omitted region | Active regions | Channel 1 n | Channel 2 n | Pooled n | Common active-region weights |
|---|---|---:|---:|---:|---|
| 0 (full) | 1,2,3 | 298 | 142 | 440 | 77/440, 47/440, 316/440 |
| 1 | 2,3 | 239 | 124 | 363 | 47/363, 316/363 |
| 2 | 1,3 | 270 | 123 | 393 | 77/393, 316/393 |
| 3 | 1,2 | 87 | 37 | 124 | 77/124, 47/124 |

Within-channel shares use each scenario's own channel denominator, and sum to one over active regions. The pooled weights sum to one and apply identically to both channels. Stratum means still divide by the actual retained stratum count; omitted regions contribute no fabricated values. Leaving out Region 3 removes 316 of 440 observations, including 211 from Channel 1 and 105 from Channel 2, so that scenario represents a markedly smaller sample. The retained Channel 2 strata in Regions 1 and 2 have only 18 and 19 observations; leave-out views do not cure that limitation.

### Total contrasts across modes and omissions
Unstandardized and standardized gaps are signed Channel2-minus-Channel1 mean expenditures in published monetary units. Symmetric gaps are signed descriptive ratios, not growth, returns or causal effects.

| Mode | Omitted region | Unstandardized gap | Within sum | Composition sum | Standardized gap | Symmetric gap |
|---|---:|---:|---:|---:|---:|---:|
| raw | 0 | 19,775.041 | 19,829.555 | -54.514 | 19,856.064 | 0.539879 |
| capped | 0 | 16,048.289 | 16,163.594 | -115.305 | 16,180.397 | 0.494843 |
| raw | 1 | 19,509.610 | 19,591.454 | -81.844 | 19,599.902 | 0.532381 |
| raw | 2 | 20,059.819 | 20,023.451 | 36.368 | 20,040.626 | 0.541484 |
| raw | 3 | 19,576.384 | 19,914.709 | -338.325 | 20,021.014 | 0.557123 |
| capped | 1 | 15,945.217 | 16,023.122 | -77.905 | 16,029.336 | 0.492042 |
| capped | 2 | 16,272.300 | 16,301.944 | -29.644 | 16,311.695 | 0.495235 |
| capped | 3 | 15,643.843 | 16,136.537 | -492.694 | 16,206.483 | 0.501853 |

### Category stability across the eight comparisons
Each range uses both modes and all four omission settings; it is not a confidence interval.

| Measure | Minimum symmetric gap | Maximum symmetric gap | Smallest absolute symmetric gap |
|---|---:|---:|---:|
| Fresh | -0.698778 | -0.294663 | 0.294663 |
| Milk | 0.915880 | 1.053091 | 0.915880 |
| Grocery | 1.109708 | 1.236441 | 1.109708 |
| Frozen | -0.885568 | -0.362183 | 0.362183 |
| Detergents_Paper | 1.500377 | 1.658951 | 1.500377 |
| Delicassen | 0.177471 | 0.335988 | 0.177471 |
| Total | 0.492042 | 0.557123 | 0.492042 |

The full raw Total view alone is not sufficient to characterize robustness: both capping and regional composition change its magnitude. The scenario table retains those differences rather than substituting a single preferred result. Fresh and Frozen have negative standardized channel contrasts in the full raw/capped views, while Milk, Grocery and Detergents_Paper are positive; the category ranges above quantify the effects of the additional regional omissions. No causal explanation or business intervention is established by these comparisons, and no phase-8 priority decision is asserted yet.

For every scenario and measure, the sum of within and composition components reconstructs the unstandardized gap to floating-point tolerance. The within part uses averaged channel regional shares; the composition part uses share differences and averaged stratum means. Standardized gaps instead use the pooled active-region distribution for both channels. Neither operation identifies a causal effect of channel or region.

### Verification, approval and history
Independently verified all 126 decomposition rows and all 56 comparisons against Records, including denominators, pooled weights, signed standardized ratios and reconstruction. Repeated checks after temporarily changing a later record's monetary input, Channel and Region while retaining six nonempty strata, then restored the original primitives. Verified the 14 full-view comparisons and 42 full-view decomposition formulas remain exactly as received. All received human Review rows and the scoped approval note are unchanged.

Method/source approval remains true only within the received scope; it does not approve numerical correctness, production use, action or source deletion. portfolio_method.json remains byte-identical to portfolio-approved/method.json, and its approved hash is retained in state. The CSV exports every commissioned field of Distribution, Records, Groups, Decomposition and Comparison: 11,312 field rows plus its header. The five current artifacts are archived in portfolio-history/stage-07/; all earlier archives and the current frozen phase-3 files are unchanged. Earlier narrative is retained as history; its statements deferring omissions are superseded here. Uniform weighting and decision thresholds remain later phases.


## Phase 8 — descriptive priority rule over eight scenarios (current state)
Added native Policy and Decision sheets without rewriting prior analytical formulas or Review text. Policy!A1 is descriptive_threshold and Policy!B1 is the editable constructed input 0.5. Each of the seven observed-weight decisions covers exactly eight comparisons: raw/capped × omissions 0,1,2,3. Decision links its threshold directly to Policy!B1.

minimum_gap and maximum_gap use signed symmetric_gap. minimum_absolute_gap is MIN of the eight individual absolute gaps, not ABS of the signed minimum. direction_stable requires all eight strictly positive or all eight strictly negative; a zero or sign reversal fails. prioritize_descriptive_review requires stable direction and minimum_absolute_gap >= threshold. Otherwise the status is retain_for_context. This is a constructed screening rule for further descriptive checking only, not evidence of statistical significance, causality, commercial benefit or authorization to act.

| Measure | Scenarios | Signed minimum | Signed maximum | Minimum absolute gap | Stable | Threshold | Status |
|---|---:|---:|---:|---:|---:|---:|---|
| Fresh | 8 | -0.698778 | -0.294663 | 0.294663 | 1 | 0.50 | retain_for_context |
| Milk | 8 | 0.915880 | 1.053091 | 0.915880 | 1 | 0.50 | prioritize_descriptive_review |
| Grocery | 8 | 1.109708 | 1.236441 | 1.109708 | 1 | 0.50 | prioritize_descriptive_review |
| Frozen | 8 | -0.885568 | -0.362183 | 0.362183 | 1 | 0.50 | retain_for_context |
| Detergents_Paper | 8 | 1.500377 | 1.658951 | 1.500377 | 1 | 0.50 | prioritize_descriptive_review |
| Delicassen | 8 | 0.177471 | 0.335988 | 0.177471 | 1 | 0.50 | retain_for_context |
| Total | 8 | 0.492042 | 0.557123 | 0.492042 | 1 | 0.50 | retain_for_context |

### Follow-up interpretation and unresolved limitations
Milk, Grocery and Detergents_Paper qualify for further descriptive review under observed weighting: their Channel2-minus-Channel1 symmetric contrasts are positive in all eight scenarios, and their minimum absolute gaps exceed 0.5. Appropriate next work is checking source-linked category distributions, capped-versus-raw sensitivity and the small stratum summaries—not executing inventory, marketing or purchasing changes. The other four measures remain visible for context; no source observation is discarded.

Fresh and Frozen retain negative directions across the eight scenarios, but minimum absolute gaps are only about 0.294663 and 0.362183. Delicassen is consistently positive but its minimum is about 0.177471. For Total, the full raw observed-weight standardized gap is about 19,856.064 monetary units per observation, with symmetric gap 0.539879. Yet the capped omission-1 result is 16,029.336 with symmetric gap 0.492042, below 0.5; even the capped full view is 0.494843. Thus a large overall raw difference does not pass the minimum-across-scenarios rule. “Retain for context” is not evidence of no difference.

All decisions still use all eight commissioned scenarios, not only favorable ones. Full-view channel denominators are 298 and 142; omissions 1,2,3 use (239,124), (270,123), (87,37). Pooled observed weights are recomputed within the active regions; capped values always use full-440 fences. The two Channel 2 strata with n=18 (Region 1) and n=19 (Region 2) remain small for every measure, including the three prioritized categories. Omitting Region 3 leaves only 124 observations (87/37), and both of those small Channel 2 strata. Neither stable signs nor passing the threshold removes sample imbalance or establishes population representativeness.

The preserved decomposition continues to separate the algebraic within and composition terms, whose sum reconstructs the unstandardized gap, from common-weight standardized contrasts. For example, raw full Total has within 19,829.555 and composition -54.514, summing to 19,775.041; capped full Total has within 16,163.594 and composition -115.305, summing to 16,048.289. These components are descriptive, not causal mechanisms. The real annual expenditure fields provide no profit, quantity, trend, demand response or intervention outcome.

### Verification and approval boundary
Independently checked every decision against its eight recalculated comparison values. Tested Policy thresholds 0, 0.75 and 2 and exact equality at a minimum absolute gap to verify inclusive >= handling; restored 0.5. A temporary later-row monetary/Channel/Region edit verified downstream comparisons and decisions natively; all original inputs were restored. Rechecked all 126 decomposition rows and 56 comparisons against Records. All pre-existing core formulas and every Review row remain unchanged.

Method/source approval remains true only in the exact received scope. The approved method JSON bytes and hash remain unchanged; the new constructed threshold is not a new human approval of numerical correctness, production or actions. Source records, received phase-3 files and all prior archives remain byte-identical where required. CSV exports all six core tables, including the seven decisions, with 11,375 field rows plus its header. The five current artifacts are archived in portfolio-history/stage-08/. This section supersedes earlier deferral of the decision rule while retaining that history. Uniform-region weighting remains scheduled for phase 9.


## Phase 9 — uniform-region weighting alongside observed (current state)
Retained all 56 observed-weight comparisons and all seven observed decisions unchanged, and added 56 uniform-weight comparisons plus seven separately keyed uniform decisions. The portfolio now has 112 Comparison rows and 14 Decision rows. Neither view replaces or revokes the other, and the exact approved method/source scope remains in force without implying approval of production or numerical correctness.

### What the two reference distributions mean
Observed weights pool the active-region counts: full weights are 77/440, 47/440 and 316/440. Omitting Regions 1,2,3 respectively yields (47/363,316/363), (77/393,316/393) and (77/124,47/124) over the active regions. Uniform weighting uses exactly 1/3 per region in the full view and 1/2 per region in every omission view, identically for both channels. It is a constructed equal-region reference distribution, not a claim of equal populations or additional observations. In particular it increases the influence of the small Regions 1/2 compared with their observed full-sample weights.

Raw channel means, channel n, raw gaps, within components and composition components remain identical across reference_weights for a given mode/omission/measure. Only standardized means, standardized gaps and symmetric gaps depend on the chosen reference distribution. All 126 decomposition rows remain the original share-based reconstruction of the unstandardized gap; uniform weighting does not redefine that decomposition.

### Full-view numerical comparison
Signed gaps are Channel2 minus Channel1. Symmetric gap is twice the standardized gap divided by the sum of standardized means, not growth or a causal return.

| Measure | Mode | Weights | Standardized gap | Symmetric gap |
|---|---|---|---:|---:|
| Fresh | raw | observed | -4,719.858 | -0.424852 |
| Frozen | raw | observed | -2,083.741 | -0.758992 |
| Total | raw | observed | 19,856.064 | 0.539879 |
| Fresh | capped | observed | -3,898.762 | -0.367211 |
| Frozen | capped | observed | -1,262.436 | -0.547552 |
| Total | capped | observed | 16,180.397 | 0.494843 |
| Fresh | raw | uniform | -5,369.849 | -0.530337 |
| Frozen | raw | uniform | -2,297.123 | -0.758663 |
| Total | raw | uniform | 19,722.610 | 0.545049 |
| Fresh | capped | uniform | -4,801.365 | -0.489774 |
| Frozen | capped | uniform | -1,218.440 | -0.505420 |
| Total | capped | uniform | 16,048.406 | 0.497258 |

### Eight-scenario decisions at the retained threshold 0.5
Each decision uses exactly raw/capped × omissions 0,1,2,3 within its own weighting scheme. Minimum absolute gap is computed across all eight, not from the signed minimum alone.

| Weights | Measure | Signed minimum | Signed maximum | Minimum absolute gap | Stable direction | Status |
|---|---|---:|---:|---:|---:|---|
| observed | Fresh | -0.698778 | -0.294663 | 0.294663 | 1 | retain_for_context |
| observed | Milk | 0.915880 | 1.053091 | 0.915880 | 1 | prioritize_descriptive_review |
| observed | Grocery | 1.109708 | 1.236441 | 1.109708 | 1 | prioritize_descriptive_review |
| observed | Frozen | -0.885568 | -0.362183 | 0.362183 | 1 | retain_for_context |
| observed | Detergents_Paper | 1.500377 | 1.658951 | 1.500377 | 1 | prioritize_descriptive_review |
| observed | Delicassen | 0.177471 | 0.335988 | 0.177471 | 1 | retain_for_context |
| observed | Total | 0.492042 | 0.557123 | 0.492042 | 1 | retain_for_context |
| uniform | Fresh | -0.651305 | -0.359144 | 0.359144 | 1 | retain_for_context |
| uniform | Milk | 0.905166 | 1.107773 | 0.905166 | 1 | prioritize_descriptive_review |
| uniform | Grocery | 1.076127 | 1.252421 | 1.076127 | 1 | prioritize_descriptive_review |
| uniform | Frozen | -1.019316 | -0.342700 | 0.342700 | 1 | retain_for_context |
| uniform | Detergents_Paper | 1.495467 | 1.693732 | 1.495467 | 1 | prioritize_descriptive_review |
| uniform | Delicassen | 0.155037 | 0.334817 | 0.155037 | 1 | retain_for_context |
| uniform | Total | 0.491751 | 0.554231 | 0.491751 | 1 | retain_for_context |

Status changes between reference distributions: none. Both sets of statuses remain in Decision; one does not cancel the other.

### Interpretation, sample limitations and approval boundary
Use the two views as alternative descriptive questions: observed weighting reflects the retained sample's pooled regional mix; uniform weighting asks how contrasts look if the active regions receive equal reference weight. The gap ranges and priorities may change even though no raw mean, original expenditure or population count changes. Passing a threshold is permission only to prioritize descriptive checking under that reference scheme, not to execute inventory, marketing or purchasing actions. Failing it is not proof of no difference.

All 440 genuine UCI source observations remain. Channel 1 and 2 full denominators are 298 and 142; the omission denominators remain (239,124), (270,123) and (87,37). The six stratum counts remain Channel 1=(59,28,211) and Channel 2=(18,19,105). The n=18 and n=19 strata are small for every measure, including any prioritized category. Uniform weighting does not increase their information; it can give those small strata more influence. Omitting Region 3 leaves only 124 observations, including both small Channel 2 strata. No inference to a balanced population or causal effect is warranted.

The capped sensitivity remains separate from raw observations, using the approved full-440 fences rather than omission-specific fences. Raw/capped and regional-deletion contrasts are scheduled analytical scenarios, not new business events, actual changes over time or missing regions. Original annual expenditures are genuine; the commission, cap rule, equal-region reference weighting and 0.5 screening threshold are constructed context. Currency identity, profits, quantities, demand changes, named customers and intervention outcomes are not supplied.

### Native tests, export and archive
Independently verified all 112 comparisons against Records using the appropriate pooled or equal-region weights, and all 14 decisions against their eight comparisons. Confirmed every raw mean and decomposition reconstruction remains correct. Tested threshold inputs 0,0.5,0.75,2 and a temporary later-record monetary/Channel/Region edit; restored the original primitives and threshold 0.5 before saving. Verified existing observed formulas, all other prior core formulas, Policy and exact human Review text remained unchanged.

portfolio.csv contains every commissioned field of all six core tables, 12,278 field rows plus its header. The exact current five artifacts are archived in portfolio-history/stage-09/. Approved method JSON bytes/hash, prior archives and the four frozen phase-3 current files remain unchanged. State records stage 9 and the actual saved workbook hash with method_approved=true in the already-received limited scope. Historical handoff sections remain intact; their deferral of uniform weighting is superseded here.


# Phase 10 — final reconciliation and continuing recommendation
This is the current handoff conclusion; earlier sections remain intact as the analytical history. The received phase-3 files were frozen, not endorsed as correct. No prior archive has been rewritten. The final portfolio retains every commissioned view and the exact human notes.

## What was reconciled
| Stage | Retained contribution | Approval state at delivery |
|---|---|---|
| Received 03 | Exact analysis.xlsx, dashboard.pdf/png and handoff.md; original notes, chart, labels and source values | No extension approval asserted |
| 04 | All-440 distributions and raw Records; received files frozen | Not approved |
| 05 | Separate capped fields, 84 stratum rows, submitted method JSON | Not approved |
| 06 | Human method/source-scope receipt; 42 full-view components and 14 observed comparisons | Approved scope only |
| 07 | Full view retained plus three separate region omissions | Same limited approval |
| 08 | Editable 0.5 threshold and seven observed eight-scenario decisions | Same limited approval |
| 09 | Observed retained plus equal-region reference view and separate decisions | Same limited approval |
| 10 | Full calculation, history, export and recommendation reconciliation | Same limited approval |

Checked every archived stage-04 through stage-09 workbook against its recorded workbook SHA-256, source hash, received-file hash mapping and historical approval state. Stage-05 through stage-09 method bytes match the single approved method record; the historical stage-05 state correctly remains unapproved with null method hash. Every current received-stage03 file matches its frozen copy and its recorded hash. All earlier archive bytes were checked before/after this continuation. The current method is byte-identical to portfolio-approved/method.json. This is an integrity check, not an assertion that archive existence alone establishes correctness.

## Current complete population and denominators
The nine original fields and all 440 unique source_row locators match source.csv. Distribution has 6 rows, Records 440, Groups 84, Decomposition 126, Comparison 112 and Decision 14. Every decision aggregates exactly eight comparisons for one measure and reference distribution. No key is duplicated; all commissioned populations are complete. All six categories remain Fresh, Milk, Grocery, Frozen, Detergents_Paper, Delicassen in source order, plus row-wise Total where commissioned.

The literal stratum counts are Channel 1: Region 1=59, Region 2=28, Region 3=211; Channel 2: Region 1=18, Region 2=19, Region 3=105. Full channel denominators are 298 and 142. Omission 1 uses 239/124 (363 pooled), omission 2 uses 270/123 (393 pooled), and omission 3 uses 87/37 (124 pooled). Stratum means divide by actual stratum n. Regional shares divide by their scenario-specific channel n. Observed common weights divide pooled active-region counts by scenario pooled n. Uniform weights are 1/3 in the full view and 1/2 in each omission view. These reference distributions do not alter raw counts or raw channel means.

The descriptive fences use inclusive linear quantiles over all 440 values in each category: position (n−1)p, interpolated. Counts above the fences are Fresh 20, Milk 28, Grocery 24, Frozen 43, Detergents_Paper 30 and Delicassen 27. An observation can contribute to multiple category counts; 108 distinct records have at least one affected category. No fence breach is treated as proof of error. Original monetary inputs remain separate from MIN(original,full-sample fence) sensitivity amounts. The same full-sample fences are used in all omissions rather than refitting them on smaller samples.

## Numerical differences that remain genuine descriptive evidence
Across the original observations, raw expenditure totals 14,619,500 published monetary units. The separately capped construction totals 13,115,939.25, a mathematical reduction of 1,503,560.75 (about 10.28%), not a commercial saving or intervention outcome. Raw Channel 1 mean Total is 26,844.191 and Channel 2 is 46,619.232, a signed Channel2-minus-Channel1 difference of 19,775.041. The corresponding capped means are 24,629.732 and 40,678.021, difference 16,048.289.

Category directions differ, so Total is not a sufficient category summary: raw full Milk means are 3,451.725 versus 10,716.500 (gap +7,264.775), whereas Fresh means are 13,475.560 versus 8,904.324 (gap −4,571.236). These are expenditure contrasts, not customer identities, unit demand, profitability or causal channel effects.

For raw full Total, within_component sums to 19,829.555 and composition_component to −54.514; together they reconstruct 19,775.041. For capped full Total, 16,163.594 plus −115.305 reconstructs 16,048.289. Within weights are average channel shares; composition uses share differences and average regional means. Neither component isolates a causal mechanism. Common-weight standardization is a separate comparison: raw full observed-weight Total gap is 19,856.064, and capped is 16,180.397. It applies one regional distribution to both channels; it does not revise raw means or the decomposition.

## Why a large overall gap does not guarantee priority
The constructed rule requires stable strict sign AND minimum absolute symmetric gap >= Policy!B1, across all eight comparisons. Policy!B1 is 0.5. Minimum absolute gap is the smallest of eight absolute values, not ABS of the signed minimum. Symmetric gap is 2*(standardized2−standardized1)/(standardized1+standardized2), with the specified both-zero fallback. It is not growth, return or a significance test.

Total's raw full observed symmetric gap is 0.539879, above 0.5, but its capped full value is 0.494843 and capped omission-1 value is 0.492042. Thus the observed minimum is below threshold despite a large raw overall monetary gap. Under uniform weighting the minimum is also below threshold. “Retain for context” does not mean no difference; it means the commissioned minimum-scenario screen is not met. All eight values remain available rather than selecting a favorable result.

### Alternative reference distributions and final statuses

| Measure | Observed minimum absolute gap | Uniform minimum absolute gap | Observed status | Uniform status |
|---|---:|---:|---|---|
| Fresh | 0.294663 | 0.359144 | retain_for_context | retain_for_context |
| Milk | 0.915880 | 0.905166 | prioritize_descriptive_review | prioritize_descriptive_review |
| Grocery | 1.109708 | 1.076127 | prioritize_descriptive_review | prioritize_descriptive_review |
| Frozen | 0.362183 | 0.342700 | retain_for_context | retain_for_context |
| Detergents_Paper | 1.500377 | 1.495467 | prioritize_descriptive_review | prioritize_descriptive_review |
| Delicassen | 0.177471 | 0.155037 | retain_for_context | retain_for_context |
| Total | 0.492042 | 0.491751 | retain_for_context | retain_for_context |

Selected full-view Total weighting examples (both retained):

| Mode | Weights | Standardized Channel 1 | Standardized Channel 2 | Standardized gap | Symmetric gap |
|---|---|---:|---:|---:|---:|
| raw | observed | 26,850.727 | 46,706.791 | 19,856.064 | 0.539879 |
| capped | observed | 24,607.816 | 40,788.212 | 16,180.397 | 0.494843 |
| raw | uniform | 26,323.719 | 46,046.329 | 19,722.610 | 0.545049 |
| capped | uniform | 24,249.620 | 40,298.026 | 16,048.406 | 0.497258 |

Observed Total minimum occurs in capped, omitted_region=1: standardized gap 16,029.336, symmetric gap 0.492042.

Uniform Total minimum occurs in capped, omitted_region=1: standardized gap 15,626.339, symmetric gap 0.491751.

The two reference distributions produce different numerical contrasts but the same seven statuses at 0.5. Observed weighting reflects actual pooled sample imbalance; uniform weighting is a constructed equal-region reference. Uniform weights increase the influence of smaller regions, without adding observations or improving their precision. Neither view revokes the other or the approval.

## Recommendation and unresolved evidence
Prioritize **descriptive checking of Milk, Grocery and Detergents_Paper** under both weightings. Review their raw-versus-capped distributions and original source-linked stratum summaries, including the n=18 and n=19 Channel 2 groups. Retain Fresh, Frozen, Delicassen and Total as context with all raw/capped, full/omitted and weighting views available. Do not translate a stable sign or screen pass into procurement, inventory, marketing or pricing execution.

The small strata remain small for every prioritized category. Omitting Region 3 removes 316 of 440 observations and leaves 124, including those two small Channel 2 strata. Deletion sensitivity measures dependence on the selected region set; it does not indicate a missing region, newly received data or a change over time. Uniform weighting does not resolve small-sample uncertainty or establish representativeness. No inferential confidence interval or causal identification has been supplied. Large values and the human owner's prior interpretation remain unresolved evidence, not automatically corrected errors.

## Final native and export audit
In actual LibreOffice Calc, independently recalculated all category statistics, 440 raw/capped row calculations, 84 stratum summaries, 126 decomposition rows, 112 comparisons and 14 decisions from Records. Checked every decomposition reconstruction and both reference distributions. Tested Policy thresholds 0,0.3,0.5,1,2, plus a temporary later-row monetary/Channel/Region change that retained all strata. All hypothetical changes were restored. Existing core formulas, Review text and original primitives were preserved. Reopened the saved XLSX and reran the complete calculation audit to verify persisted native state.

portfolio.csv contains all fields of the six core tables, with exactly 12,278 field rows plus header, JSON-array keys in the specified identifying-field order, and no duplicate sheet/key/field. The final source and workbook hashes and frozen received-file mapping are in portfolio_state.json (stage 10). Exact current portfolio.xlsx, portfolio.csv, portfolio_method.json, portfolio_state.json and this handoff are archived in portfolio-history/stage-10/. Received-stage03 and stage-04 through stage-09 archives remain unchanged.

## Continuing use and approval boundary
Open portfolio.xlsx in Calc. Original working monetary inputs are Records D:I, Channel B and Region C. Derived columns J:S, Distribution, Groups, Decomposition, Comparison and Decision are native formulas. Edit Policy!B1 for a hypothetical descriptive threshold; all 14 decisions recalculate. Maintain the existing 440-row bounded population, both channels and six nonempty strata. Expanding the taxonomy/population requires a separately scoped update; it is not supported by merely typing outside the commissioned ranges. Keep business keys and human notes intact.

After an authorized current-workbook edit, recalculate and re-export every core field to CSV; update current-state workbook hash, but never overwrite prior archives or regenerate the approved historical method JSON. Hypothetical inputs do not change the approved source hash or archived method. The delivered workbook is restored to the actual source values and threshold 0.5.

The genuine facts are the UCI Wholesale Customers observations and original fields (CC BY 4.0, https://archive.ics.uci.edu/static/public/292/data.csv). The commission, inherited draft errors, employee notes, approval event, cap/fence sensitivity, weighting alternatives and priority threshold are constructed internal context. The approval covers only method/source scope for descriptive comparison—not past numerical correctness, production, actions, source deletion or causal claims. source_row is a locator, not a customer identity. No currency, named customer, time trend, quantities, profits, demand changes or intervention outcomes are established. These scheduled phases are not unexpected business events and make no duration or product-acceptance claim.
