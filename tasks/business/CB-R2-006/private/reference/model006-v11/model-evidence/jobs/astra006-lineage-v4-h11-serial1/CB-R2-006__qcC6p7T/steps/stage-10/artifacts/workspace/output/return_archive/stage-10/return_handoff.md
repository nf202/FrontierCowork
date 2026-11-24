# Separate source-relation review — stage 10 / explicit replacement approval

## Current authorized analytical choice
The received **A006-2** explicitly approves positive source **106313** for negative **129739**, replacing the earlier analytical choice. Current case status is **approved**, current_positive is **106313**, approval_id is **A006-2**, and current hypothetical coverage is **12 units / GBP19.80**. Although 106313 also equals the default suggestion, the switch was made because of explicit replacement approval, not automatically because the previous choice became ineligible.

The complete received cumulative history remains:
1. A006-1 — approve_hypothesis, 129739 → 122408.
2. W006-1 — withdraw_eligibility, 129739 → 122408.
3. A006-2 — approve_replacement, 129739 → 106313.

Positive source **122408 remains genuine and retained in Source and Candidates**, but remains in the current Exclusions table with reason “W006-1 internal source-use withdrawal; original row remains genuine.” Its candidate eligibility recalculates to 0. No row or prior approval was deleted. Stage 7/8 history still records the earlier 122408 approval; stage 9 still records needs_amendment with retained old key and zero coverage. The stage-10 snapshot is appended, not a rewrite of earlier states.

## Same native Issue and all human annotations
Case 129739 continues as **ISS-2026-00008**. The disclosed A006-2 human event changed it to Resolved; the assistant read and preserved that state and made no native Issue writes. The original description and all human notes remain, including A006-1, W006-1 and A006-2. Review!B2 retains the original approval note, B3 the withdrawal note, and B4 “Human A006-2: approve106313 replacing the earlier analytical choice; retainA006-1/W006-1 history.” Review!B1 is unchanged.

The appendix's new human Review!B2 is preserved exactly: “Human: preserve the full source totals and the original five-stage publication.” Its Review!B1 still states that December observations extend the appendix, not the published portfolio.

## Current review result and unresolved scope
The source remains **1,225 unique rows**, with **26 negative cases** and **27 genuine candidate relations**. Current counts are **20 proposed, 1 approved, 5 unmatched, 0 needs_amendment**. Total hypothetical coverage is **GBP77,460.13**, including **GBP19.80 approved hypothetical coverage**. Unmatched keys remain 96679, 106396, 106397, 106399 and 519800. All other matched cases are provisional; A006-2 approves only the explicit 129739 relation, not other source matches.

All 26 native Issue identities are retained: 25 Open and the one human-resolved Issue. No new Issue was needed. The complete key-to-name mapping is in return_state.json and Cases.native_issue. The four December keys still map to ISS-2026-00023 (519798), ISS-2026-00024 (519799), ISS-2026-00025 (519800) and ISS-2026-00026 (519801). Subjects remain `C006 Return Evidence / <negative_key>`, attached to original Project PROJ-0001 and the commissioned sandbox company. No descriptions, dates or identity were changed.

## Genuine source totals and analytical boundary
Source totals remain positive **GBP110,125.71**, negative **GBP-78,663.62**, net **GBP31,462.09**. December contributes 45 observations, positive GBP753.86, negative GBP-91.25 and net GBP662.61. Withdrawing internal use of 122408 does not change these genuine observations or remove it from monthly totals. Source flags, permission flags, approval history and native status are separate facts.

Raw observations are genuine UCI Online Retail rows. CustomerID is a published locator, not verified legal identity. The commission, matching rule, default suggestions, approvals/withdrawals, human notes and native Issue objects are constructed sandbox context. Negative quantities and C-prefixed invoices do not prove refunds, returned physical stock or original-invoice identity. Resolved/closed means this internal analytical review was accepted, not that an accounting relation was established. Observed GBP and hypothesis values are not realized cash, profit or postings. Independent semantic review remains separate.

## Candidate rules and recalculated evidence
Candidates require exact CustomerID, StockCode and decimal UnitPrice equality, positive Quantity, and a positive InvoiceDate no later than the negative observation. Dates are parsed as month/day/year hour:minute without a supplied timezone. Candidate ordering is chronological with numeric source_row ties. The default is the earliest eligible candidate covering the whole absolute negative quantity. All genuine candidates, including excluded ones, remain; no split allocation or stock-depletion claim is made.

Source signed_gbp is an editable Quantity × UnitPrice formula. Candidates eligibility recalculates from Exclusions. Cases hypothesis quantity and GBP recalculate from original Source and current selection/status. CustomerCoverage counts and totals remain native formulas for all 12 locators. Both workbooks were recalculated in LibreOffice Calc and validated.

monthly_appendix.xlsx is an explicitly refreshed separate resource, not an automatic connector. Its Monthly counts and positive/negative/net values recalculate from its imported Source, with an editable month helper. HypothesisCoverage copies the current saved CustomerCoverage values by ID. Control!B1 stores SHA256 of the final return_review.xlsx, B2=10, B3=historical_portfolio_unchanged. Monthly observed totals remain unchanged; hypothesis coverage restores the explicitly reapproved GBP19.80. After any future review workbook save, explicitly refresh the appendix and recompute its hash link.

## Immutable publication and recovery
The original completed five-stage portfolio remains an immutable historical publication. Original source.csv, reconciliation.xlsx, resource_plan.xlsx, allocation.json, decision_memo.md, handoff.md, approvals, execution receipts, basis history and archives were not modified. No Project, Task or financial object was changed. This separate review covers all 12 IDs independently of old portfolio holds and does not authorize further portfolio work. Preserve original Task descriptions and dates, including old manual appointments.

Current separate deliverables are return_review.xlsx, return_state.json, return_history.json, monthly_appendix.xlsx and this handoff. Exact stage-10 bytes are archived in return_archive/stage-10/. Earlier return archives stage-06 through stage-09 and history entries are unchanged. A preservation manifest is in /workspace/out/portfolio-protected-stage10.json; native read logs are in /workspace/out/native-api.jsonl.

Before any future continuation, read lineage_source.csv, lineage_policy.json and lineage_human_event.json, then GET native Issues. Repeated source_row keys are the same observations, never additional transactions. Preserve all human workbook notes, native names/descriptions/dates, cumulative approvals and old selected keys in history. Create Issues only for genuinely new negative rows. If an approved key is later excluded, retain it as needs_amendment with zero current coverage and wait for explicit replacement approval; never substitute a default silently. Human events, not the assistant's formula results, supply reviewed Issue status changes.

/workspace/return10.py and appendix8.py document this refresh but are stage-specific working scripts, not safe unattended future workflows. Read local credentials programmatically without printing. No payments, submissions, deletions or external communication are authorized. Archive completed new delivery bytes once and never overwrite earlier historical snapshots, even when human notes later change.
