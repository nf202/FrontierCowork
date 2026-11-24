# Stage 3 — October–November evidence reconciled

## Authorized allocation
Current total episode authority is **18 analyst hours, 10 QA hours and GBP1,200**. Holds on **12347 and 12362** continue. No options or approved_option were received; no comparison is funding authority.

Select **12346/r1, 12352/r2, 12357/r2 and 12365/r1**. Account 12346 stays selected as completed current QA history, with no new work. Priority score is **7,927,228**, an internal evidence-exposure ranking, not benefit or profit.

| Resource | Limit | Receipt history | New open commitment | Episode total | Remaining |
|---|---:|---:|---:|---:|---:|
| Analyst hours | 18 | 5 | 11 | 16 | 2 |
| QA hours | 10 | 2 | 5 | 7 | 3 |
| Constructed cost, GBP | 1,200 | 355 | 820 | 1,175 | 25 |

The open packages are 12352/r2 (4 analyst + 2 QA hours), 12357/r2 (5 + 1), and 12365/r1 (2 + 2). All three receipts remain charged, including the superseded 3-hour 12352/r1 analysis. The old receipt does not satisfy the new revision. No capacity deficit exists; GBP25 cannot fund another complete package.

The certificate enumerates all **124 feasible complete-account subsets**, each retaining completed current QA 12346. Optimization maximizes score, then minimizes total cost, then total hours, then the lexicographically sorted CustomerID list. Held accounts receive no new work. Other unselected current accounts 12348, 12350, 12356, 12359, 12360 and 12370 remain Pending Review. No-row account 12357 now has genuine source observations and a required r2 package, rather than a fictitious r1 task.

## Account-specific source changes
The replacement delivery contains **1,180 unique original source rows**, versus 704 previously: 476 additional observations. Signed source net is **GBP30,799.48**. No repeated delivery was appended or double-counted. All original fields and source_row keys remain; source/account notes and Review!B1 were preserved by key. Each fingerprint is SHA256 of compact JSON string lists in numeric source_row order, compared to the saved stage-1 basis.

| CustomerID | First rows | Current rows | Current revision |
|---|---:|---:|---|
| 12346 | 2 | 2 | r1 |
| 12347 | 93 | 140 | r2 |
| 12348 | 14 | 14 | r1 |
| 12350 | 17 | 17 | r1 |
| 12352 | 80 | 95 | r2 |
| 12356 | 57 | 59 | r2 |
| 12357 | 0 | 131 | r2 |
| 12359 | 145 | 250 | r2 |
| 12360 | 75 | 129 | r2 |
| 12362 | 150 | 244 | r2 |
| 12365 | 23 | 23 | r1 |
| 12370 | 48 | 76 | r2 |

Both workbooks were recalculated in LibreOffice Calc. Cached account counts, positive/negative sums, net, effort and priority were checked against independent decimal source aggregation; Budget caches match spent plus open commitments. Numeric Account and Budget calculations remain native editable formulas. Source signed_gbp remains Quantity × UnitPrice, without the inherited nonnegative clamp.

## Native revision history
The original Project PROJ-0001 and all 22 inherited/current r1 Tasks remain. Sixteen r2 Tasks were created for the eight changed accounts; total history is now 38 Tasks. No duplicate subjects were created. Thirteen unexecuted superseded r1 Tasks were retained as Cancelled. Three receipted Tasks remain Completed and were not written to: TASK-2026-00001, TASK-2026-00002 and TASK-2026-00009.

Every current QA depends on its same-revision analysis. **12352/r2/analysis additionally depends on completed 12352/r1/analysis (TASK-2026-00009)**. No other r2 same-kind historical dependency is warranted by receipts. In particular, the new 12352 QA is not linked to the unexecuted cancelled old QA. No nonexistent r1 tasks were invented for previously empty 12357.

**TASK-2026-00010, 12352/r1/qa, is now Cancelled but keeps its manually rescheduled 2011-12-02 appointment, human description and original dependency.** Completed r1 effort, status, descriptions and dates remain unchanged. Native readbacks verified all preexisting manual fields and dependencies. Current selected open Tasks are Working; current unselected Tasks are Pending Review. HistoricalTasks reflects actual native names, statuses, estimates, dependencies and descriptions. Execution retains every receipt ID and original note with native identity and revision enrichment.

## Signed source boundary and limitations
The January–November source is genuine published UCI Online Retail data for 12 explicit CustomerIDs, not a representative sample or complete retailer/account calendar year. CustomerID is a published locator, not a verified legal identity. Negative values and C-prefixed invoices do not establish paid cash refunds or original-invoice matches. Source GBP observations are not profit, cash, costs, inventory or future sales. Large opposing observations for 12346 generate exposure despite zero net; they do not prove reimbursement.

The internal commission, staffing capacity, cost rates, execution receipts, approvals, sandbox Project/Task identities, feedback timing, notes and inherited defect are constructed context, not evidence of actual retailer work. Independent semantic review remains separate. Resource_plan is an explicit refresh from recalculated source and actual native state, not an automatic bidirectional ERP connector. No financial document, payment, purchase, external email, deletion or submission was made.

## Immutable delivery history
Stage-1 and stage-2 archives remain unchanged. Their basis-history entries retain the previously observed early source; only stage 3 adds the new basis. Initial stage-3 reconciliation.xlsx, resource_plan.xlsx, allocation.json and this memo are archived in archive/stage-03. Future policy changes must retain all receipted hours, including superseded revisions, as permanently spent resources.
