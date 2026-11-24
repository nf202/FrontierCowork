# Concentration — stage 5: separate descriptive sensitivity

## Retained human decision
The received editable Membership sheet was inspected before any edits. SUP-0114 has manual_excluded=1. Membership review_note and Review B2 both contain the following human text, retained verbatim:

> Human: exclude SUP-0114 only from the descriptive sensitivity cohort; retain Full, Cohort and the received stage4 reference.

All Membership inputs/notes and Review A1:B5 were checked unchanged after native Calc save/reopen. The exclusion is analytical, not a source correction. It is not automatically revoked by later full-population analysis.

## Denominators and scope
Full retains all observed aliases and its full monthly positive denominator. Cohort retains all 50 common-observed aliases and its own monthly positive denominator, independently of manual exclusions. Sensitivity is a separate view derived from Membership common_observed=1 AND manual_excluded=0, currently 49 aliases. Its concentration denominator is its own monthly positive total. Coverage compares each scope's positive total to Full. Negative and net amounts remain separate; no concentration measure uses net as denominator.

Full and Cohort data/results were checked unchanged across this extension. Their formula-linked references remain editable. Stage-04 archive remains byte-frozen as received, not an assertion of business approval or correctness. Every earlier archive and pre-extension dashboard output was hash-checked unchanged. The historical chart focus was not touched or regenerated.

## Sensitivity results
| Month | Members | Rows | Positive GBP | Negative GBP | Net GBP | Full-positive coverage | Top1 | Top5 | HHI |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2026-05 | 49 | 123 | 502,841.31 | 0.00 | 502,841.31 | 36.1983% | 37.4727% | 67.6494% | 0.17832288 |
| 2026-06 | 49 | 174 | 271,275.95 | 0.00 | 271,275.95 | 14.1509% | 11.9989% | 42.1537% | 0.05633715 |
| 2026-07 | 49 | 185 | 307,512.84 | -9,600.96 | 297,911.88 | 12.9256% | 19.3903% | 61.6078% | 0.09497757 |

## Missing observations and limits
Same 1,221 genuine source records, 385 observed aliases, May/June/July 2026. No added original source. Panel documents all 1,155 alias-month combinations. Missing rows have observed_rows=0 but blank amounts and shares; these blank values are omitted from CSV. Observed zero remains numeric zero. Missing observations do not prove zero purchasing; the common-observed cohort does not prove continuous purchasing. Coverage need not be comparable. Helper zeros for exclusions are analytical contributions only, not altered original amounts.

Aliases are source locators, not verified companies. Negative amounts do not establish refunds, netting authority, cash/profit or efficiency. Commission, sensitivity rule, staging and human annotations are constructed; no original internal employee message is claimed. These descriptive denominator comparisons cannot establish causal savings.

## Continuation and archive
The workbook was recalculated in native Calc, saved, reopened and checked before concentration.csv export. Exact current copies of all four concentration files are archived in concentration_archive/stage-05/. Earlier archives are immutable. Stage 6 should add the exact May/July share bridge for all 385 full aliases and all 50 common-observed sensitivity identities, retaining included=0 for the exclusion and preserving the signed notes. Arithmetic numerator and denominator components are not causal effects. No trusted-state was written.
