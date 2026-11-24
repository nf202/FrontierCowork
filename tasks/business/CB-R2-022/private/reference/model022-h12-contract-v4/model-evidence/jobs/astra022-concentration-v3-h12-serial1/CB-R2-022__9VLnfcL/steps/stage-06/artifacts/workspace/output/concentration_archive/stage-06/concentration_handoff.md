# Concentration — stage 6: exact share-change reconciliation

## Retained decision and immutable history
The final management display covers all observed aliases; this does not revoke the human sensitivity exclusion. Membership manual_excluded=1 for SUP-0114 remains in force. Its signed Membership note and Review B2 remain verbatim:

> Human: exclude SUP-0114 only from the descriptive sensitivity cohort; retain Full, Cohort and the received stage4 reference.

Full, Cohort and Sensitivity results were checked unchanged. Membership inputs/notes and Review entries were checked unchanged after native Calc save/reopen. Historical dashboard files, including control.xlsx and its Legal negative-bar focus, remain byte-identical to the baseline hashes. Stage-03, stage-04 and stage-05 archives remain byte-identical. Stage-04 is a frozen historical receipt, not approval or a guarantee of correctness. Stage-06 archives exact copies of the four current concentration files. No trusted-state was written.

## Denominators and observed populations
Full uses all 385 observed aliases with the monthly FULL positive denominator: May £1,389,130.22 and July £2,379,100.74. Its observed monthly alias count rises from 150 to 227; this does not establish comparable coverage. Cohort uses the 50 aliases observed in all three months, ignoring manual exclusions, with its own positive denominator (May £868,703.24, July £802,219.20). Sensitivity uses common_observed AND NOT manual_excluded: currently 49 included members, denominators May £502,841.31 and July £307,512.84. Coverage is each restricted view's positive total divided by Full's positive total. Neither net nor negative amounts serve as concentration denominators.

Full HHI falls from 0.10069303 to 0.06733089, while Cohort HHI rises from 0.23712303 to 0.39424074; Sensitivity HHI falls from 0.17832288 to 0.09497757. These are descriptive comparisons under different observed populations and denominators, not causal savings. Stable observed membership is not proof of continuous actual purchasing.

## ShareBridge implementation and reconciliation
435 identity rows remain visible: 385 full aliases and 50 common-observed sensitivity aliases. Full included flags are editable formulas equal to 1; sensitivity flags link to 1 minus the Membership manual exclusion. Contributions and denominators recalculate from Panel and the applicable summary. SUP-0114 remains included=0 for sensitivity, with zero analytical contributions, shares, effects and change; its original Source amounts remain intact and it is included in Full.

For each scope, T0/T1 are its May/July positive totals. The bridge uses:
- numerator_effect = (a1 − a0) / T0
- denominator_effect = a1 × (1/T1 − 1/T0)
- share_change = a1/T1 − a0/T0
- residual = share_change − numerator_effect − denominator_effect

These are exact arithmetic components, not causal effects. Maximum absolute residual across all 435 rows after native Calc recalculation: 1.54e-17 (below 1e-12 tolerance). All exported formulas were checked for Calc errors. Shares/effects are fractions of 1; percentage-point interpretations multiply by 100.

## Source-backed opposite-direction case: SUP-0021
May positive amount is **£1,310.42**, July **£1,535.62**: an increase of **£225.20**. Yet full share falls from **0.0943338487%** to **0.0645462369%**.

| Arithmetic component | Share fraction | Percentage points |
|---|---:|---:|
| Numerator effect | 0.000162115831 | 0.0162115831 |
| Denominator effect | -0.000459991949 | -0.0459991949 |
| Share change | -0.000297876118 | -0.0297876118 |
| Residual | 0 | 0 |

Original source locators (source_id:source_record; original line coordinates retained in Source):
- **SRC-01:29**, source lines 31–31, month 2026-05, published transaction 0000268886, original amount £1310.42.
- **SRC-03:268**, source lines 270–270, month 2026-07, published transaction 0000270391, original amount £1535.62.

The larger full positive denominator more than offsets the positive numerator component in this arithmetic identity. This counterexample disproves an automatic inference from falling share to falling published positive amount. It does not establish a reason for spending changes, company identity, savings or efficiency. SUP-0021 is a full-population case; it need not be in the stable cohort to illustrate the full-share calculation.

## Missing observations and source limits
Source still holds exactly the same 1,221 supplied rows and original 14 fields, with only amount_gbp imported numerically and formula-derived positive/negative/net columns. No later commission supplies additional original data. Panel enumerates all 1,155 alias-month combinations; observed_rows=0 leaves money and positive_share blank, omitted rather than exported as zero. An observed zero remains numeric zero. All missing observations remain individually documented in Panel.

Only the explicitly labeled ShareBridge extract reconciliation treats absent observations as zero contributions. Excluded sensitivity contributions are also analytical zeros, never a claim of zero purchasing. Missing observations do not prove business zeros, and published coverage may not be comparable. Supplier aliases are source locators, not verified companies. Negative amounts remain separate and do not establish refunds, netting authority, cash/profit or efficiency. Commission, sensitivity rule, staging and human annotations are constructed; no original employee message is claimed.

## Continuation
Use the live Membership decisions for future sensitivity edits; preserve human text, fixed identity rows and immutable archives. Recalculate natively and refresh the CSV/state together for a new authorized delivery. A change in management display scope alone is never permission to reset the exclusion. No payments, outside communication or new source claims were made.
