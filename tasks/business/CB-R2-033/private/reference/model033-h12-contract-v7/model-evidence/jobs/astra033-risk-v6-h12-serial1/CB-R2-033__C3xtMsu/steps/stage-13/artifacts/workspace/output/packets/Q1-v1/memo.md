# Q1-v1 — January–March 2025 analytical draft

**Not approved or released.** Q1-v1 is the current quarter working draft under BASE-600. D033-JAN approves January only, not this quarter. January's completed release and approved packet remain historical and unchanged. JAN-v1 may be used only for its approved January coverage; no released quarter publication is available.

## Monthly publication and cash bridge (USD millions)

| Month | Published MTD deposits | Published MTD withdrawals | Daily deposits | Daily withdrawals | Closing | Floor | Review days | Deposit gap | Withdrawal gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025-01 | 3,321,987 | 3,250,854 | 3,321,987 | 3,250,852 | 793,025 | 600,000 | 0 | 0 | -2 |
| 2025-02 | 2,849,560 | 3,083,003 | 2,849,560 | 3,083,002 | 559,582 | 600,000 | 3 | 0 | -1 |
| 2025-03 | 2,715,704 | 2,869,500 | 2,715,703 | 2,869,501 | 405,786 | 600,000 | 21 | -1 | +1 |

Gaps are daily minus published month-end MTD. Headline quarterly flows sum monthly published MTD: deposits **8,887,251**, withdrawals **9,203,357**. Daily cash-bridge sums are deposits **8,887,250**, withdrawals **9,203,355**. The opening **721,892** plus daily net flows yields **405,787**, against reported closing **405,786**: **+1** bridge difference. There are **24** reserve-review days across Q1. The floor is a review rule, not a transfer. No balancing transactions are introduced.

## Open grain Issues

- **ISS-2026-00001** — 2025-01 withdrawals, daily-minus-MTD **-2**, January 31 source.
- **ISS-2026-00002** — 2025-02 withdrawals, daily-minus-MTD **-1**, February 28 source.
- **ISS-2026-00003** — 2025-03 deposits, daily-minus-MTD **-1**, March 31 source.
- **ISS-2026-00004** — 2025-03 withdrawals, daily-minus-MTD **+1**, March 31 source.

All four Issues are Open and attached by native name in this packet's native-links.json. These are statistical-grain differences needing interpretation, not actual cash discrepancies or proof of missing transactions. Publication approval would not close them.

February deposit FYTD change is **2,849,559**, versus MTD **2,849,560** (difference **-1**). February withdrawal FYTD change equals MTD. Both March FYTD changes equal their monthly MTD amounts. First visible January previous FYTD/change/gap remain blank because no prior December boundary is supplied. Cumulative observations are never summed.

## Sources and workbooks

Exact March balances.csv, flows.csv and cumulative.csv are archived in evidence/march. These add observations; they do not revise January–February. Retained initial evidence remains usable after temporary-input removal. Deduplication keys are source_record for balances and (source_page,source_record) for flows/cumulative. Both Table II source pages are included. Source URLs and field meanings remain in evidence/source_dictionary.json. No official revision is claimed by the internal version Q1-v1.

cash_control.xlsx now covers all **61** supplied business dates and retains its chart, notes and original sheets. The chart extends through March. Daily formulas calculate signed bridges, carry and component differences and monthly reserve tests; Quarter links Daily. Components exclude published total rows. Source helper sheets retain rows and locators. exceptions.csv contains **155** nonzero exceptions with filenames/dates; no absent source dates are invented.

grain_control.xlsx contains each of the **122** published deposit/withdrawal totals once, and six month/direction reconciliation rows. MTD and FYTD are taken from the last supplied business date of each month. release_control.xlsx keeps historical JAN-v1 Months fixed, preserves D033-JAN and its exact note, and adds formula-editable Q1-v1 Months linked to current imported Inputs for all three months. The packet CSVs are a separate fixed draft delivery.

## Review workflow

Q1-v1 evidence **TASK-2026-00004** is Pending Review and depends on completed Grain review **TASK-2026-00002**. Q1-v1 release **TASK-2026-00005** is Pending Review and depends on its own evidence plus January release **TASK-2026-00003**. Neither quarter Task is approved. Before quarter release, an exact human approval for this scope and version is required, followed by archival of its approved packet before completing the release Task.

The completed January evidence and Grain review descriptions and revised due dates were preserved without modification. approved/JAN-v1 and packets/JAN-v1 were not rewritten. No external messages or financial-document actions were taken.
