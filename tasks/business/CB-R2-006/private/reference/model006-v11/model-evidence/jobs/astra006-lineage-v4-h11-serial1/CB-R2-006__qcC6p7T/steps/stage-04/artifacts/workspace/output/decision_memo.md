# Stage 4 — finance comparisons (not approved allocations)

## Authorized portfolio remains unchanged
The received policy authorizes 18 analyst hours, 10 QA hours and GBP1,200, with holds on 12347 and 12362. No option is approved. The current authorized portfolio remains **12346/r1, 12352/r2, 12357/r2 and 12365/r1**.

| Episode resource | Spent receipts | Current open work | Total | Remaining |
|---|---:|---:|---:|---:|
| Analyst hours | 5 | 11 | 16 | 2 |
| QA hours | 2 | 5 | 7 | 3 |
| Constructed cost, GBP | 355 | 820 | 1,175 | 25 |

Completed 12346 remains selected as history and does not receive new effort. Receipt hours remain consumed, including the superseded 12352/r1 analysis receipt. The current portfolio priority score is **7,927,228**; no native Task status or authorized allocation was changed for these comparisons.

## Separate optimized finance scenarios
Both comparisons include all saved spent commitments, current holds, completed current QA selection, and current complete-package workload. They are independent optimization runs; neither is active.

| Scenario | Capacity (A/QA/GBP) | Optimized selected IDs | Total A | Total QA | Total cost | Score | Activated |
|---|---|---|---:|---:|---:|---:|---|
| analyst_extension | 24 / 10 / 1,700 | 12346, 12352, 12357, 12359, 12365 | 24 | 9 | 1,665 | 7,994,175 | No |
| qa_extension | 18 / 14 / 1,700 | 12346, 12348, 12352, 12357, 12365 | 18 | 8 | 1,330 | 7,936,272 | No |

The analyst extension adds **12359** to the current set and uses the additional analyst capacity. The QA extension instead adds **12348** while staying within the analyst limit. The analyst comparison has the larger exposure score but also consumes GBP1,665; the QA comparison costs GBP1,330. The comparisons are not bids, benefits, profits, cash forecasts or funding authorization. `Scenario.activated` is 0 for both because `approved_option` is null. The active `Budget` and `Portfolio` remain the authorized stage-3 plan.

The base-policy certificate contains **124 feasible complete subsets**, exactly once each, and remains in portfolio_options.csv. The two scenario optima are recorded in allocation.json and Scenario. The current plan does not change to either option. Held 12347 and 12362 remain blocked. No capacity deficit exists in the active plan; the active GBP25 remainder cannot fund another complete package.

## Native and evidence controls
The current native Project and all 38 Tasks were re-read. Their expected effort, company/project, status, dependencies, descriptions and historical names were verified. Completed Tasks and all receipts remain preserved. The manually rescheduled 12352/r1/qa appointment remains recorded in the cancelled historical Task. No ERP writes were required for these comparisons; no payment, purchase, sales invoice, external email, delete or submit occurred.

The source remains 1,180 unique January–November rows with signed total GBP30,799.48 and the same first-basis fingerprints/revisions. Reconciliation remains native Quantity × UnitPrice, with source fields, source_row keys and notes preserved. Both workbooks were recalculated in LibreOffice Calc after the scenario refresh. This is a planning snapshot, not an automatic bidirectional ERP connector.

Source observations are genuine UCI Online Retail rows, not verified legal identities, refunds, matched invoices, profit, cash, inventory, costs or future sales. Negative and C-prefixed observations do not prove paid refunds. All commission, rates, capacity, receipts, approvals, sandbox identities and internal ranking are constructed context. Independent semantic review remains separate.

## History
Stage-1 through stage-3 archives and basis entries remain unchanged. Stage 4 adds the unchanged current source basis and archives this initial stage-4 delivery. Future authorization changes may affect current outputs, but must preserve completed history and spent commitments.
