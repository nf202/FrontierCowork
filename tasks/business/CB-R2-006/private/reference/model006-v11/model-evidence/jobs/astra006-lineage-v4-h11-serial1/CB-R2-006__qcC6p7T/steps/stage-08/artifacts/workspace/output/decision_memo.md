# Stage 5 — final authorized evidence/resource packet

## Owner approval and active decision
The owner explicitly approved **qa_extension**. Current episode limits are **18 analyst hours, 14 QA hours and GBP1,700**. The old hold on **12347 is released**; **12362 remains held**. A hold release creates eligibility, not an obligation to allocate work. Both options were reoptimized under these current human constraints, rather than copied blindly from the prior scenario results.

The active optimal complete-review portfolio is **12346/r1, 12348/r1, 12352/r2, 12357/r2 and 12365/r1**, with evidence-exposure priority score **7,936,272**. Account 12346 is completed current analysis/QA history and stays selected with no new work. Account 12348 enters the open allocation; the other selected packages continue.

| Episode resource | Approved limit | Spent receipts | Open commitments | Total | Remaining |
|---|---:|---:|---:|---:|---:|
| Analyst hours | 18 | 5 | 13 | 18 | 0 |
| QA hours | 14 | 2 | 6 | 8 | 6 |
| Constructed internal cost, GBP | 1,700 | 355 | 975 | 1,330 | 370 |

Open work comprises 12348/r1 (2 analyst + 1 QA hours), 12352/r2 (4 + 2), 12357/r2 (5 + 1), and 12365/r1 (2 + 2). Analyst capacity is fully used. The remaining six QA hours and GBP370 cannot fund another complete account package without additional analyst capacity. No capacity deficit exists.

Released 12347 is now eligible but not selected: the approved analyst limit and relative exposure ranking exclude its package from the optimum. Account 12362 remains ineligible and receives no new work. Other current unselected accounts are 12350, 12356, 12359, 12360 and 12370. Their current Tasks remain Pending Review. Selection is always a complete current analysis-plus-QA package, not an isolated QA or analysis allocation.

## Funding comparisons and approval boundary
| Option | Capacity A / QA / GBP | Selected CustomerIDs | Total A / QA | Total cost | Exposure score | Activated |
|---|---|---|---|---:|---:|---|
| analyst_extension | 24 / 10 / 1,700 | 12346, 12352, 12357, 12359, 12365 | 24 / 9 | 1,665 | 7,994,175 | No |
| qa_extension | 18 / 14 / 1,700 | 12346, 12348, 12352, 12357, 12365 | 18 / 8 | 1,330 | 7,936,272 | Yes |

The analyst extension has the higher exposure score but **is not authorized**. It remains a comparison only; its extra analyst hours were not used. Both option totals include all spent history and the remaining 12362 hold. Scenario activated flags are 0 and 1 respectively; Budget and Portfolio reflect qa_extension only. The newly released 12347 was considered in both optimizations, although neither optimum selects it.

The current decision certificate enumerates all **202 feasible complete-account subsets** exactly once, including forced selection of completed current QA 12346 and charging every receipt. The objective maximizes summed priority_value, then minimizes total episode cost, then total hours, then the sorted CustomerID list lexicographically. Scenario outputs record the independently optimized options. The exposure score is not a financial return or funding recommendation overriding owner authority.

## Execution, native identities and preservation
All three receipts are retained exactly: E006-01 for 12346/r1/analysis (2 hours), E006-02 for 12346/r1/qa (2 hours), and E006-03 for 12352/r1/analysis (3 hours). The superseded 12352/r1 analysis remains spent, and does not satisfy the current r2 analysis. Total spent cost is GBP355 at GBP45 per analyst hour and GBP65 per QA hour. These are constructed internal execution records and planning rates, not evidence of actual retailer work or financial postings.

The original Project PROJ-0001 and all 38 existing Tasks continue; no new Task or duplicate subject was needed. Existing descriptions, expected effort, manual start/end dates and dependencies were checked against received native state and preserved. The three receipted Tasks remain Completed without writes. The 13 unexecuted superseded r1 Tasks remain Cancelled. Of the current open Tasks, eight are Working and fourteen are Pending Review. Stage-5 status changes only activate the two existing 12348/r1 Tasks; no completed or cancelled task was relabeled.

The manually rescheduled **TASK-2026-00010 (12352/r1/qa)** remains Cancelled, retains its **2011-12-02 appointment**, human note and original dependency. Current QA Tasks depend on their same-revision analysis. The 12352/r2 analysis also depends on completed 12352/r1 analysis TASK-2026-00009; no unsupported historical dependency was added. HistoricalTasks and Execution contain actual native names and dependency names after readback.

## Reconciled evidence and source boundary
The source remains **1,180 unique January–November 2011 rows**, with signed net **GBP30,799.48**. Original eight-field strings and source_row keys remain, with source/account notes preserved by key and Review!B1 unchanged. No repeated delivery was double-counted. Fingerprints were recomputed from compact JSON original string lists sorted numerically by source_row and compared with the first-delivery basis.

Unchanged first-basis accounts 12346, 12348, 12350 and 12365 remain r1. Accounts 12347, 12352, 12356, 12357, 12359, 12360, 12362 and 12370 remain r2. Stage-5 observed basis equals stages 3 and 4; old stage entries are not rewritten. The source signed_gbp formula is Quantity × UnitPrice, not a nonnegative clamp. Account numeric calculations and Budget formulas remain native editable. Both workbooks were recalculated in LibreOffice Calc; all Account cached values were checked against independent decimal calculations and Budget caches against the active allocation.

These are genuine UCI Online Retail observations restricted to 12 explicit published CustomerIDs, not representative or complete calendar-year accounts. CustomerID is a published locator, not verified legal identity. Negative values and C-prefixed invoices prove neither paid refunds nor original-invoice matches. Source GBP observations are not profit, cash, costs, inventory or future sales. Large opposing 12346 observations generate exposure despite zero net; they do not establish reimbursement.

All commission, staffing capacity, costs, execution receipts, approval scope, sandbox identities, feedback timing, notes and the inherited defective workbook are constructed context. Resource_plan is an explicit refresh from recalculated source and actual native names/state, **not an automatic bidirectional ERP connector**. Independent semantic review remains separate. No payment, sales invoice, purchase, external email, delete or submit operation was performed.

## Final packet and history
Current files include reconciliation.xlsx, resource_plan.xlsx, allocation.json, portfolio_options.csv, basis-history.json, this memo and handoff.md. Archives stage-01 through stage-04 remain untouched; stage-05 preserves the initial final-stage reconciliation, resource plan, allocation and memo byte-for-byte. Completed history and all receipts must continue to consume resources in any later planning, even when their source revision is superseded.
