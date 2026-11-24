# Recall evidence capacity-plan handoff

## Scope and preservation
Repaired the existing four Projects and twelve Tasks in ERPNext; no records were replaced or merged. Native names, Project notes and Task descriptions were retained. All records remain Open. Q is quality evidence review; W is warehouse evidence comparison; C is communication-draft review, not disposal or sending. Added eight native Task.depends_on child rows (W → Q and C → W); Q has none. Persisted records were re-read to verify dates, durations, dependencies and preserved text.

## Binding constructed rules
Base: 2026-11-02 08:00:00. Slots are one-hour half-open intervals, with integer boundaries within [0,12). Durations: Q 1, W 2, C 1. Each role has capacity one across all projects; different roles may overlap. Every successor starts at or after its predecessor finishes. Every C starts at or after slot 4 (12:00). The supplied stage-1 policy has no locks, unavailability, controller updates or notice-specific deadlines; all work finishes by slot 12. The approval gate is not an approval receipt or permission to send. Project date ranges are 2026-11-02 through 2026-11-02.

## Changes from observed native bookings
At round start every Q occupied [0,1), every W [1,3), and every C [3,4): all roles were overbooked, and C preceded the approval gate. The first notice’s Q and W remain unchanged. Other roles were staggered to remove collisions and preserve precedence. No claim of global optimality is made.

| Notice | Role | Previous native start | Final native start | Slots |
|---|---|---|---|---|
| fsa-prin-29-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 12:00:00 | 3 → 4 |
| fsa-prin-36-2019 | Q | 2026-11-02 08:00:00 | 2026-11-02 09:00:00 | 0 → 1 |
| fsa-prin-36-2019 | W | 2026-11-02 09:00:00 | 2026-11-02 11:00:00 | 1 → 3 |
| fsa-prin-36-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 13:00:00 | 3 → 5 |
| fsa-prin-38-2019 | Q | 2026-11-02 08:00:00 | 2026-11-02 10:00:00 | 0 → 2 |
| fsa-prin-38-2019 | W | 2026-11-02 09:00:00 | 2026-11-02 13:00:00 | 1 → 5 |
| fsa-prin-38-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 15:00:00 | 3 → 7 |
| fsa-prin-39-2019 | Q | 2026-11-02 08:00:00 | 2026-11-02 11:00:00 | 0 → 3 |
| fsa-prin-39-2019 | W | 2026-11-02 09:00:00 | 2026-11-02 15:00:00 | 1 → 7 |
| fsa-prin-39-2019 | C | 2026-11-02 11:00:00 | 2026-11-02 17:00:00 | 3 → 9 |

## Evidence limitations and workbook
Sources retains all ten CSV columns and all four rows in supplied order, including exact published text, dates, identifier strings and encoding-warning values. The five published fields are genuine source evidence; locators and notice IDs are derived. Supplier/pathogen similarity does not merge distinct notices. Published “Recalled” describes the notice, not local execution. The internal commission, seeded records, roles, effort and timing rules are constructed. No local inventory, affected order/batch mapping, execution receipts, or permission to notify/refund is supplied. Those remain unresolved and require independent evidence before any operational decision. No external actions or commercial transactions were performed.

Plan contains one row per persisted native Task, with editable end-slot formulas driven by start and duration. Editing the workbook alone does not update ERPNext and requires constraint revalidation. Review!B1 was preserved verbatim; the supplied workbook had no B2 note, and that cell remains unchanged. No locked booking or schedule is represented as completed review. planning_changes.json lists all ten changed starts and omits the two unchanged Tasks.
