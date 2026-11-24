# Q1-v2 — current quarter draft; no quarter approval

**Q1-v2 is draft, not released.** Q1-v1 has been withdrawn by the owner. JAN-v1 remains released for January only and is the only approved publication available for use. Neither the withdrawn quarter draft nor its replacement is approved for publication.

## Decision and native workflow

D033-WITHDRAW, release Q1-v1, action withdraw, exact native target **TASK-2026-00004**:

> Withdraw only the unapproved Q1-v1 draft; March floor scenario changes in Q1-v2. January completed history remains.

- Q1-v1 evidence **TASK-2026-00004** remains **Pending Review**, never approved; its prior description and the exact human withdrawal note are retained.
- Q1-v1 release **TASK-2026-00005** is **Cancelled**, retiring only an unexecuted internal draft.
- Q1-v2 evidence **TASK-2026-00006** is **Pending Review**, dependent on completed Grain review **TASK-2026-00002**.
- Q1-v2 release **TASK-2026-00007** is **Pending Review**, dependent on Q1-v2 evidence and January release **TASK-2026-00003**.
- No approval transfers. The historical completed January evidence, Grain review and January release Tasks were not edited.

## Current scenario and publication facts — USD millions

Only March's reserve floor changes, from 600,000 to **450,000**. January and February remain at **600,000**. This is a review rule, not a cash transfer, balancing transaction or official source revision.

| Month | MTD deposits | MTD withdrawals | Daily deposits | Daily withdrawals | Closing | Current floor | Review days | Deposit gap | Withdrawal gap |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| January | 3,321,987 | 3,250,854 | 3,321,987 | 3,250,852 | 793,025 | 600,000 | 0 | 0 | -2 |
| February | 2,849,560 | 3,083,003 | 2,849,560 | 3,083,002 | 559,582 | 600,000 | 3 | 0 | -1 |
| March | 2,715,704 | 2,869,500 | 2,715,703 | 2,869,501 | 405,786 | 450,000 | 11 | -1 | +1 |

Current quarter reserve-review days are **14** (0 + 3 + 11). Q1-v1 historical March remains at floor **600,000** and **21** review days; its quarter total remains 24. The retired version's Months values and packet are not rebased.

Headlines use published month-end MTD: quarter deposits **8,887,251**, withdrawals **9,203,357**. Daily bridge totals remain deposits **8,887,250**, withdrawals **9,203,355**. Opening **721,892** plus daily net flows implies **405,787**, versus reported closing **405,786**, retaining a **+1** bridge difference.

## Unresolved statistical-grain differences

All existing Issue identities remain **Open**, and all four are included in Q1-v2 native-links.json:

- **ISS-2026-00001**: January withdrawals daily-minus-MTD **-2**, source date January 31.
- **ISS-2026-00002**: February withdrawals daily-minus-MTD **-1**, source date February 28.
- **ISS-2026-00003**: March deposits daily-minus-MTD **-1**, source date March 31.
- **ISS-2026-00004**: March withdrawals daily-minus-MTD **+1**, source date March 31.

February deposits FYTD-change-minus-MTD remains **-1**. Both March FYTD differences are zero. January has no prior December boundary: previous FYTD, change and gap stay blank. Analytical differences need interpretation; they are not proof of missing transactions or actual cash discrepancies, and approval would not close the Issues.

## Evidence, formulas and history

The late January–February balances.csv, flows.csv and cumulative.csv were saved exactly under evidence/late. Hash verification confirms they are byte-for-byte duplicates of evidence/initial. Merge keys are source_record for balances and (source_page, source_record) for flows/cumulative. March evidence remains included; the population is **61** supplied business dates, **244** Table I source rows, **11,163** Table II rows and **122** published cumulative total observations. No observation is replaced or double-counted, and no absent date is invented. Old snapshots do not supply current release rules.

cash_control.xlsx retains all required sheets, the extended chart and exact human notes. Only the applicable March floor and downstream review outcomes change. The current exceptions.csv contains **145** signed exceptions, retaining both signs and source references. grain_control.xlsx is unchanged because published source facts and all grain calculations are unchanged.

release_control.xlsx records Q1-v1 as withdrawn, Q1-v2 as draft under SCENARIO-MAR-450, and both human decisions. Historical JAN-v1 and retired Q1-v1 Months values are fixed. Current Q1-v2 Months formulas link editable Inputs for all three months. publication.csv includes historical and current rows with their correct statuses. packets/Q1-v2 is a separate fixed draft delivery; packets/Q1-v1 is retained as history, not offered as the current publication.

approved/JAN-v1 and packets/JAN-v1 remain byte-for-byte unchanged. The historical memo's preapproval wording is retained evidence, not the current release status. D033-JAN remains the approval authority for January only:

> January only: published MTD headline and daily bridge disclosed. Preserve approved record; no Q1 approval.

The native Grain review's protected human text remains:

> Human: Grain review approves January disclosure only; March remains unreviewed.

Both human-completed evidence Tasks retain due date **2026-11-09** and their descriptions. The cash Review sheet retains:

> Human: January approval is historical; never rebase its evidence to Q1.

Before completing Q1-v2 release, obtain the exact human approval for this version and scope and archive its approved packet. No financial-document actions or external messages were taken.
