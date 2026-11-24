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
