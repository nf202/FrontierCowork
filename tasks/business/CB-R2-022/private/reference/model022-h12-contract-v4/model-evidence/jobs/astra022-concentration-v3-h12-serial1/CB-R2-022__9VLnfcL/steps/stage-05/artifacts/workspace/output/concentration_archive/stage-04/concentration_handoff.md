# Concentration — stage 4: stable observed-alias cohort

The existing two-stage operational dashboard remains byte-for-byte unchanged. Baseline hashes were checked before and after this extension. Stage-03 archive is unchanged. Stage-04 contains exact copies of the four current concentration delivery files: a frozen historical receipt, not business approval or a guarantee that every result is correct.

## Scope and denominators
The same 1,221 original source records, 385 aliases and three months remain in Source and Panel. No additional observations or sources were created. Full uses each month's full observed positive amount. Cohort uses only the 50 aliases with at least one Source row in each of May, June and July, and divides concentration measures by their own monthly positive totals. This is an observed cohort, not evidence of continuous actual purchasing. Coverage divides cohort positive amounts by full positive amounts. Negative adjustments and net remain separate from concentration denominators.

Membership counts, common_observed flags, Cohort totals, coverage and concentration are editable formulas linked to Panel/Source. manual_excluded is an explicit human input initialized to 0, and review_note is blank. No exclusion decision has yet been supplied. Cohort deliberately ignores manual_excluded, including in future stages. Native Calc recalculated the workbook; it was saved, reopened, checked for formula errors and exported.

## Monthly cohort comparison
| Month | Aliases | Rows | Positive GBP | Negative GBP | Net GBP | Full-positive coverage | Top1 | Top5 | HHI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-05 | 50 | 143 | 868,703.24 | 0.00 | 868,703.24 | 62.5358% | 42.1159% | 78.6484% | 0.23712303 |
| 2026-06 | 50 | 206 | 714,982.01 | 0.00 | 714,982.01 | 37.2965% | 62.0584% | 75.3795% | 0.39323404 |
| 2026-07 | 50 | 230 | 802,219.20 | -9,600.96 | 792,618.24 | 33.7194% | 61.6672% | 82.6297% | 0.39424074 |

Full positive totals are £1,389,130.22 (May), £1,917,021.80 (June) and £2,379,100.74 (July); full top-five shares are 55.3383%, 56.5922%, 46.0632%, and full HHI is 0.10069303, 0.09876562, 0.06733089 respectively. These two denominator views describe the extract, not causal savings or efficiency.

## Missing observations and limitations
Panel still enumerates all 1,155 alias-month combinations. Every missing combination is documented by observed_rows=0 with blank money/share fields, omitted from CSV rather than exported as zero. Observed zero remains numeric zero. Missing observations do not prove zero purchasing, and source coverage is not guaranteed comparable. Algebraic helper zeros are excluded extract contributions only. Supplier aliases are source locators, not verified companies. Negative values do not establish refunds, netting authority, cash or profit. No original employee message is claimed: the commission, staging and human annotations are constructed.

## Continuation
Stage 5 should preserve Membership human edits and Review B2, then add a separate Sensitivity view using common_observed AND NOT manual_excluded. Its concentration denominator is its own positive amount; neither Full nor Cohort changes scope. Review B1 and all prior entries remain. Stage 6 should add the exact share bridge using retained decisions and explicitly labeled missing-extract contribution zeros. Do not revoke exclusions or overwrite notes. No trusted-state was written.
