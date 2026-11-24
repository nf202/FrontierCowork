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

---

# Retained January approval history

# Current internal release: JAN-v1

**JAN-v1 is released for January 2025 only.** Decision D033-JAN approves the existing January packet, not February, March, Q1 or a subsequent revision. No external publication, financial transaction or fiscal authority is implied.

## Exact human approval and protected history

Decision **D033-JAN**, action **approve**, release **JAN-v1**, native target **TASK-2026-00001**:

> January only: published MTD headline and daily bridge disclosed. Preserve approved record; no Q1 approval.

The human completed January evidence (TASK-2026-00001) and Grain review (TASK-2026-00002). Both have the human's revised due date **2026-11-09**. Their descriptions, dates and completed identities were left untouched. The Grain review description includes:

> Human: Grain review approves January disclosure only; March remains unreviewed.

The cash-control Review sheet retains the additional human note:

> Human: January approval is historical; never rebase its evidence to Q1.

After confirming archival and approval, the operator completed the existing January release **TASK-2026-00003**. Its dependencies remain January evidence and Grain review. All Tasks remain in Project **PROJ-0001**, C033 Treasury Publication, company Treasury Analysis Sandbox.

## Approved publication facts — USD millions

| January measure | Deposits | Withdrawals |
|---|---:|---:|
| Published January 31 MTD headline | 3,321,987 | 3,250,854 |
| Daily cash-bridge sum | 3,321,987 | 3,250,852 |
| Daily minus MTD | 0 | -2 |

Published opening is **721,892**, closing **793,025**. Daily flows imply **793,027**, retaining the **+2** bridge difference rather than inventing a balancing entry. January floor is **600,000**, with **0** reserve-review days. The floor is an internal analytical rule, not a transfer.

## Unresolved Issues and statistical grain

- **ISS-2026-00001**, January withdrawals, daily-minus-MTD **-2**, source date **2025-01-31**: **Open**, disclosed in the January packet.
- **ISS-2026-00002**, February withdrawals, daily-minus-MTD **-1**, source date **2025-02-28**: **Open**, outside January release coverage.
- February deposits FYTD change is **2,849,559**, versus published MTD **2,849,560**, difference **-1**. February withdrawal FYTD change equals published MTD **3,083,003**.
- January's previous-December FYTD boundary is missing; previous FYTD, change and gap remain blank, not zero.

These are analytical differences requiring interpretation, not actual cash discrepancies or proof of missing transactions. Approval permits disclosure; it does not resolve or close the Issues.

## Files and immutable record

- `approved/JAN-v1/` is the reviewer-copied approved record. Its four files are unchanged, byte-for-byte matching the prior-stage packet.
- `packets/JAN-v1/` is also unchanged. Its original memo still describes the preapproval draft state; that text is retained as historical evidence, not rewritten. Current authorization is recorded by D033-JAN, `release_control.xlsx`, `publication.csv` and this handoff.
- `evidence/reviews/JAN-v1-approved-sha256.json` records packet hashes. Exact reviewer-event text and release rules are archived alongside it.
- `release_control.xlsx` now records JAN-v1 as released and retains the prior draft note plus the exact approval. Historical January Months values are fixed to the reviewed facts. Inputs remains editable and includes both supplied months; future working releases must use their own formula-linked rows, not overwrite January history.
- `cash_control.xlsx`, its chart and human notes, `grain_control.xlsx`, and `exceptions.csv` are preserved. Grain Months formulas link Totals; daily sums and cumulative month-end observations remain distinct.
- Exact balances, flows and cumulative CSVs remain under `evidence/initial/`, with source locators and dictionary URLs retained. Removal from the temporary inbox does not invalidate archived evidence and does not assert an official data revision.
- `native-map.json` retains all inherited Task identities and both Issue names. No Q1 identities or approvals have been invented.

No external messages were sent or financial-document actions taken.
