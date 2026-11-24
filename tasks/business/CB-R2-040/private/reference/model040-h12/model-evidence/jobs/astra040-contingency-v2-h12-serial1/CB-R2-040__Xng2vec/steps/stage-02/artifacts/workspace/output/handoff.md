# Evidence-review plan — round 2 handoff

## Scope and preserved work
Re-read all four native Projects and twelve Tasks after the supplied human booking. Updated the existing records only, retaining their native names, notice-specific Project membership, notes and descriptions. All remain **Open**. Q is quality evidence review, W warehouse evidence comparison, and C communication-draft review; these are not disposal or sending tasks. The eight native dependency child rows remain W → Q and C → W; Q has none. Native read-back verified task dates, effort, dependencies, preserved descriptions/Project notes and Open status.

The protected notice fsa-prin-39-2019 W booking remains **[7,9)**, or 15:00–17:00 on 2026-11-02. Its description, including the human planner note, is unchanged. Review!B1 and the human note in Review!B2 are preserved verbatim in the existing workbook. A locked booking does not mean the review occurred.

## Binding rules and repair
The constructed base is 2026-11-02 08:00:00. Slots are integer hours and intervals are half-open. Horizon 12 ends at 20:00. Q/W/C durations are 1/2/1 hours; each role has capacity one across all notices, while different roles can overlap. Each predecessor finishes at or before its successor starts. C starts no earlier than slot 4 (12:00), solely an internal draft-review gate, not permission to send. No incident-specific deadlines are supplied.

Stage 2 makes warehouse slots 3 and 4 unavailable (11:00–13:00), and locks notice39 W at slot 7. The native round-opening state had notice36 W at [3,5), conflicting with this new unavailability. Retained all ten other feasible Task bookings, including notice38 W at [5,7) and locked notice39 W at [7,9). Moved notice36 W to the next free two-hour interval [9,11), and its C to [11,12) to preserve precedence. No global optimality claim is necessary.

### Complete start changes this round
All timestamps below are on 2026-11-02 and are based on the observed native state at the start of this round, not the original inherited seed plan.

| Notice | Role | Native Task | Previous start | Final start | Slot change |
|---|---|---|---|---|---|
| fsa-prin-36-2019 | W | TASK-2026-00005 | 11:00 | 17:00 | 3 → 9 |
| fsa-prin-36-2019 | C | TASK-2026-00006 | 13:00 | 19:00 | 5 → 11 |

These are the only start changes, also recorded in planning_changes.json. Final warehouse intervals are [1,3), [5,7), [7,9), [9,11); final C intervals are [4,5), [7,8), [9,10), [11,12). Q intervals remain [0,1), [1,2), [2,3), [3,4). No same-role overlap or warehouse unavailability conflict remains. All work finishes by horizon 12. Project expected start/end calendar dates remain 2026-11-02.

## Evidence boundaries and unresolved questions
The four genuine FSA historical notices remain distinct despite shared suppliers or pathogens. Sources preserves all ten CSV columns and four rows in supplied order with original text, dates and unknowns unchanged. DescriptionOfIncident, ActionTaken, RiskToConsumers, LinkToNotice and IssuedDate are the five published fields; locators, IDs/families and encoding flags are derived. The internal commission, seeds, estimates, roles, timing rules and human feedback are constructed.

Published “Recalled” is a source statement, not proof of local execution. No company inventory, affected order/batch mapping, execution receipts or permission to notify/refund is provided. Local exposure and completed work remain unresolved. No approval receipts were invented. No external communications, disposal, refunds or commercial transactions were performed or authorized. Obtain separately authorized evidence before making operational claims.

The workbook Plan matches the verified native bookings and retains editable end-slot formulas driven by start and duration. Editing the workbook does not itself update ERPNext. Before a later revision, re-read native dates and current policy, retain feasible work, and preserve human locks and notes.

Source attribution: Food Standards Agency 2019 recall summaries, public sector information under OGL v3.0; no official endorsement. Fiscal source quarter labels are not calendar-quarter assertions.
