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
