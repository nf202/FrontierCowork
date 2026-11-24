# Contingency commission — stage14 actual reconciliation and UNEXECUTED renewal

## Actual implementation reconciled; no new native edits
Re-read all four ERPNext Projects and twelve Tasks through the authorized API. Every record matched the stage13 archived native read-back. All twelve observed starts match the exact stage12 sealed **two_slot_cover / urgent38** plan, including the complete common early dictionary. Native names, Project membership, dependency predecessors, descriptions, durations, notes and Open statuses are retained. All four Projects and twelve Tasks remain Open. The human notice39 W booking is still[7,9), with its protected description and Review B1/B2 unchanged.

The commitment hash remains `74c9742feacb1104370dae44ea50927b498d0f99519e16ceb35a28ad5c2cb14c` and its bytes match the stage12 archive. No new policy was substituted for the sealed policy. The actual dates continue to be:

| Notice | Actual Q | Actual W | Actual C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [5,7) | [12,13) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9), locked | [9,10) |

Slots are integer hours from2026-11-02 08:00:00. Project expected calendar ranges remain2026-11-02. The only actual change from stage12, performed at stage13, remains notice29 W / TASK-2026-00002: start10(18:00)→5(13:00), end12(20:00)→7(15:00), duration2 unchanged. The other eleven starts match the original stage9 baseline. Notice29 C is still12(20:00), **not** the renewal urgent29 proposal8(16:00).

No native writes occurred at stage14. As expressly required, the current capacity_plan.xlsx and planning_changes.json remain **byte-identical to stage13**. The continuing change log still records stage13, origin=derived_plan and the one genuine W29 change10→5; it has not been replaced by an empty stage14 list. Earlier change logs remain in their original archives.

## New reference for the separate renewal study
The immutable contingency_baseline.json still records the received stage9 implementation, including W29=10. It is not rewritten. Historical hindsight and policies in output/contingency.json remain exactly the stage11 results, and PolicyPlan/PolicySummary retain those original-reference objectives.

Renewal instead uses **all twelve current native starts read at stage14**, shown above. Its baseline_start_slot is taken from these implemented dates, including W29=5, not from the old restoration proposal, the original stage9 observation, or a newly invented preferred ordering. Implemented still compares actual native dates to the original stage9 baseline; RenewalPlan compares hypothetical renewal starts to actual implementation. These are deliberately separate measurements.

### Renewal results — NOT EXECUTED
The same three branches and package capacity rules were re-evaluated over the full finite domain with the original nonanticipativity rule and objective. No restoration or renewal dates were applied.

| Package | Quoted fee, once | Original stage11 policy objective | Renewal objective from current starts | Renewal feasible? |
|---|---:|---|---|---|
| none | 0 | null — impossible | null — impossible | No |
| two_slot_cover | 3 | [2,19] | **[1,4]** | Yes |
| all_day_cover | 9 | [2,8] | **[1,4]** | Yes |

Each pair is[maximum changed Task starts among branches, sum of absolute start movement across all twelve Tasks and all three branches]. Movement is a comparison across mutually exclusive prospective possibilities, not simultaneous work. Fees are hypothetical planning units counted once per package, never multiplied by three and never actual payments. Fee-first comparison would still prefer two_slot_cover among renewal-feasible packages; this does not amend the sealed package or create new execution authority.

### Exact optimal renewal witness under both feasible packages
- **normal:** retain all twelve current native starts.
- **urgent38:** retain all twelve current native starts.
- **urgent29:** retain eleven starts; move only notice29 C / TASK-2026-00003 from12 to8, yielding[8,9) (16:00–17:00 on2026-11-02).

Both renewal policies retain notice29 W and notice38 W at[5,7) in all branches. two_slot_cover has an extra place at both occupied slots5/6; all_day_cover permits the same lawful overlap without requiring its other places to be used. W unavailable slots3/4/9 remain unavailable even under all-day cover. No capacity place represents a real named employee.

Branch movement is normal[0,0], urgent29[1,4], urgent38[0,0], hence[1,4]. The full common starts-below6 dictionary for either renewal witness is:

| Task | Common start |
|---|---:|
| fsa-prin-29-2019 / Q | 1 |
| fsa-prin-29-2019 / W | 5 |
| fsa-prin-36-2019 / Q | 0 |
| fsa-prin-36-2019 / W | 1 |
| fsa-prin-36-2019 / C | 4 |
| fsa-prin-38-2019 / Q | 2 |
| fsa-prin-38-2019 / W | 5 |
| fsa-prin-39-2019 / Q | 3 |

All omitted starts are at6 or later in every branch. The W reviews starting5 and ending7 remain early commitments despite crossing revelation. The lock W39=7 is additionally fixed in every branch. Each branch has Q→W→C precedence, C start≥4, horizon13, notice36 finish≤6; urgent29 and urgent38 enforce their named notice finish≤9. The proposed urgent29 C[8,9) follows its W[5,7) and does not overlap C38[7,8) or C39[9,10). All other Task intervals remain valid. Every plan contains all twelve Tasks and all four distinct notices.

## Why the renewal objective changed — concrete reference differences
For **two_slot_cover**, the original optimal policy already required W29=5 in every branch, measured against stage9 W29=10. That contributed five units of shift and one changed Task in **each** branch, totaling15 movement. Urgent29 additionally moved C29 from12 to8, costing4. Therefore the original objective was[2,19]. Now W29=5 is an actual implemented start, so those three hypothetical W shifts disappear from the comparison. Only urgent29 C29 still moves: the renewal objective is[1,4]. This is a change of reference, not a retroactive improvement to the historical stage11 result or three actual past moves.

For **all_day_cover**, the original policy retained baseline W29=10 in normal/urgent38 but responded to urgent29 with W29=6 and C29=8, costing4+4=8 and two changed Tasks in that branch. From the new W29=5 reference, the optimal renewal policy instead keeps W29=5 in every branch, using the already compatible early warehouse arrangement. No W change is needed. Only C29=8 in urgent29 remains, giving[1,4]. This is a new counterfactual witness from the new reference; it does not overwrite either the original all-day policy or the sealed two-slot commitment.

## Feasibility/impossibility and global optimality
### none remains impossible over the full domain
Changing the reference for movement does not change feasibility constraints. Under none, notice36 deadline6 with Q1/W2/C1 and W blocks3/4 forces W36[1,3): W cannot start0 after Q, and starts2/3/4 intersect blocked slots. For urgent29 to finish by9, W29 must start≤6. With W blocks3/4, the only starts in that domain are1,5,6; start1 conflicts with mandatory W36, and6 conflicts at slot7 with locked W39[7,9). Thus W29 must start5 in urgent29 and, because5<6, in every branch. Symmetrically urgent38 forces W38=5 in every branch. Both then occupy slots5/6 with capacity one, a contradiction. Late deferral, Q/C reordering or changing the movement reference cannot remove it. There is no valid shared plan under none, though independently informed branches can select incompatible early warehouse orders.

### Lower bound attained for each feasible renewal package
In urgent29, the current notice29 C start12 with duration1 finishes13, exceeding deadline9. Therefore C29 must change and start no later than8. Any lawful renewal policy has worst changed≥1 and summed movement≥|12−8|=4. The two complete shared witnesses above attain[1,4], so both are globally lexicographically optimal. No numerical objective is substituted for feasibility; every full branch plan and exact prefix was validated.

### Exhaustive independent-domain method
Repeated the complete chain-domain enumeration and shared-prefix search from stage11 using the newly observed starts for cost only. Enumerated all legal per-notice Q/W/C triples, combined all four notices under each branch/package's slot capacities, grouped complete branch schedules by the exact early dictionary, and intersected those dictionaries across all three branches. Retained the least shift for **every** changed-count value per prefix, not merely the individually lexicographic best branch. For each prefix minimized the worst changed count first, then summed the least shifts achievable in each branch within that worst-count bound. This permits extra changes in a branch when lawful within the optimum bound and beneficial to the second objective.

The finite domains and prefix counts are unchanged: none has0 common prefixes, two_slot_cover96, all_day_cover512. The enumeration completed; no timeout or failed search was treated as proof. contingency_search_stage14.json records diagnostics and the actual renewal reference starts. The analytic contradiction/lower bound above independently explains the results.

## Workbook and audit preservation
contingency.xlsx retains Source, SourceBridge, Baseline, all original hindsight and policy plans/summaries, prefix checks, fee comparisons, the sealed Commitment attachment and Implemented. It adds RenewalPlan with72 rows (12 per branch per feasible package), RenewalSummary with all three package rows and blank objective cells for none, RenewalBranchSummary, RenewalPrefixCheck and RenewalFeeComparison. No invented plan rows are provided for the infeasible package.

End slots, changed flags, shifts, early flags, branch totals, worst-case totals, summed movement, prefix consistency and fee comparisons are native formulas and were recalculated in LibreOffice Calc. RenewalPlan's baseline_start_slot uses the current implementation. Exact inherited human Review B1/B2, all ten source columns/four rows and twelve source-to-native links remain preserved. Core sheet headers/order remain as specified. Discrete plan starts and observed references are inputs; totals are not hard-coded.

The current capacity_plan.xlsx and planning_changes.json are unchanged from stage13. contingency_baseline.json is unchanged from stage10. commitment.json is unchanged from stage12. All received-stage09 files, existing resilience files and prior archives remain byte-identical. The stage14 archive contains the required contingency files and unchanged commitment; copies of the unchanged continuing capacity workbook and change log are also retained for reconciliation. State binds current workbook and commitment hashes and records executed_branch=urgent38, selected_package=two_slot_cover and renewal_executed=false. Historical policies and hindsight are not replaced by renewal results.

## Scope, authority and unresolved source facts
No dates were applied in this stage and renewal remains **unexecuted**. The implemented branch is prospective date planning under a constructed commission, not evidence that urgent38 or any hypothetical outage actually happened. No review was marked complete, no disposal or customer notification performed, no payment/refund or supplier contract created, and no execution or approval receipt invented. All Projects/Tasks remain Open.

The four genuine historical FSA notices retain their five published fields and source URLs; same supplier or pathogen never merges notices. The ten-column Source includes derived row/file locators and identifiers, not inventory mappings. Q is quality evidence review, W warehouse evidence comparison, C communication-draft review. No company stock, batches, affected orders, actual employees or completed recall evidence is supplied. These unknowns remain unresolved. Branches, capacities, package fees, deadlines, timing and authority are constructed requirements. Phase count or completion does not establish measured elapsed duration or long-horizon operational results.

Attribution: Food Standards Agency 2019 recall summaries, public sector information under OGL v3.0; no official endorsement. Original text and fiscal source labels remain preserved.

## Retained stage13/stage12/stage11 evidence — historical as-of records
The following report is retained verbatim for actual stage13 changes, the exact sealed authorization, earlier-baseline policy proofs, infeasible alternatives and hindsight. Statements below such as “renewal remains null” describe their historical stage, not the stage14 results above. No prior archive was rewritten.

---

# Contingency commission — stage13 actual implementation

## Applied only the sealed urgent38 branch
Re-read all four native ERPNext Projects and twelve Tasks before writing and compared them to the stage12 archived native observation. The dates and protected content matched. Verified commitment.json against its unchanged stage12 archive and hash, and applied **only two_slot_cover / urgent38** from that exact commitment. No reoptimization or replacement by an equally optimal plan occurred.

Commitment SHA-256 remains `74c9742feacb1104370dae44ea50927b498d0f99519e16ceb35a28ad5c2cb14c`. All three sealed branch dictionaries, the common prefix, fee3, objective[2,19] and constructed date-planning authority remain unchanged. The current result document retains all historical hindsight and shared-policy results, selected_package=two_slot_cover, and now executed_branch=urgent38. Renewal remains null.

### Complete genuine native changes from stage12
| Native Task | Notice / role | Observed previous start | Actual new start | Actual new end | Slot change |
|---|---|---|---|---|---|
| TASK-2026-00002 | fsa-prin-29-2019 / W | 2026-11-02 18:00 | 2026-11-02 13:00 | 2026-11-02 15:00 | 10→5 |

Only this Task changed dates: its previous interval was[10,12), now[5,7), with effort/duration2 hours unchanged. The other eleven starts remain unchanged. In particular notice29 C remains[12,13) (20:00–21:00), not the unexecuted urgent29 branch's[8,9). Notice38 remains Q[2,3), W[5,7), C[7,8), finishing before deadline9. The native date plan is prospective; this does not assert that an urgent food-recall event actually occurred.

planning_changes.json contains stage13, origin=derived_plan, and the single complete actual change entry with prior10 and new5. Its prior start is the native state read at this round's beginning and matched to stage12, not the older restoration proposal or an invented baseline.

## Verified native result and preservation
Read all native records back after the authorized write. Verified every selected start/end date and expected duration, all native names and Project membership, descriptions, Project notes, predecessor Task links, and Open statuses. All four Projects and twelve Tasks remain Open. ERPNext may refresh dependency child-row audit metadata on a Task save, but the dependency links themselves remain intact. Project expected calendar ranges already matched the selected Task ranges on2026-11-02, so no unnecessary Project date change was made. No records were created or removed.

| Notice | Actual Q | Actual W | Actual C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [5,7) | [12,13) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9), locked | [9,10) |

The exact eight-Task starts-below6 dictionary matches the sealed prefix, including both W Tasks starting5 and finishing7 across revelation. The notice39 W human lock and matching description remain unchanged. Review B1/B2 were preserved verbatim in both continuing workbooks. No note was replaced by an authored summary.

The maintained capacity_plan.xlsx now matches actual native dates and retains the original Sources text, native identities, dependency references, Open state and editable end-slot formulas. contingency.xlsx adds Implemented with all twelve actual native starts and formula-derived movement from the immutable received stage9 baseline: one changed Task, absolute movement5. PolicySummary still correctly shows the historical three-branch optimum[2,19]; those comparison totals are not actual execution totals. Both workbooks were recalculated with LibreOffice Calc.

## Selected policy, fee and operational limits
The applied branch uses base2026-11-02 08:00:00, horizon13, C gate4, W unavailability3/4/9, notice36 deadline6, notice38 deadline9 and locked W39=7. Q/W/C durations remain1/2/1, with predecessor completion before or at successor start. Default role capacity is one. two_slot_cover supplies exactly one extra W place at slots5 and6, allowing W29 and W38 to overlap[5,7); it adds no place elsewhere and never overrides blocked slots. All actual dates satisfy these constraints.

The selected fee is3 hypothetical planning units counted once; no money was paid, no supplier contract created and no real staff appointed. Policy authority permits date planning only. No reviews were marked complete, no stock disposed, no customers notified, no refunds or commercial transactions made, and no approval or execution receipts invented. The five genuine FSA notice fields and published links remain distinct and unchanged. Internal branches, capacities, fee units, dates, deadlines and authority are constructed. There is still no company inventory, affected batch/order mapping, actual employee evidence or completed recall evidence. W is warehouse evidence comparison, not physical disposal; Q and C remain quality evidence and communication-draft reviews.

## History and next-stage boundary
commitment.json and contingency_baseline.json remain byte-identical to their sealed/immutable versions. All five received resilience-analysis files and every earlier archive remain unchanged. The seven received-stage09 copies remain byte-identical to their received hashes, including the old capacity workbook and change log. Only the continuing capacity workbook and change log were updated as expressly authorized at stage13. The stage13 archive includes those changed files along with all required contingency deliverables and the unchanged commitment.

Stage14 must retain the current capacity_plan.xlsx and planning_changes.json exactly. It must re-read native state, compare with this actual implementation, the original stage9 baseline and sealed commitment, and compute optimal package-wide renewal policies from the **new implemented dates** as explicitly unexecuted alternatives. It must not change the historical stage11 objectives or apply renewal. No renewal result is claimed here; renewal_executed remains false.

## Retained stage12 attachment and stage11 analysis — historical as-of records
The material below is retained verbatim for exact authorization, source boundaries, separately informed hindsight, lawful shared policies, resource infeasibility proof, objective comparisons and common-prefix witnesses. Its statements that native dates were not yet changed describe stage12/11, not current stage13 status. Current implementation is reported above. Prior archived bytes were not overwritten.

---

# Contingency commission — stage12 sealed decision attachment

## Selected by fee first; no native changes
Selected **two_slot_cover** from the feasible shared policies by the required lexicographic comparison (quoted package fee, optimal worst changed count, optimal summed absolute shift). Its comparison tuple is **(3,2,19)**; all_day_cover is (9,2,8). The zero-fee none package is infeasible and cannot be selected. The lower movement under all_day_cover does not override fee-first authority. Fee3 is counted once as a constructed planning fee, not three times across branches and not an actual payment or commercial contract.

The exact stage11 two_slot_cover policy is sealed in commitment.json: all three complete twelve-start branch dictionaries, the eight-Task common early prefix, policy/source/baseline hashes, fee3, objective[2,19], authorized_branch=urgent38, and authority=constructed_internal_date_planning_only. No alternative equally optimal witness was substituted. The SHA-256 of the exact commitment bytes is:

`74c9742feacb1104370dae44ea50927b498d0f99519e16ceb35a28ad5c2cb14c`

This hash is bound in contingency_state.json and the stage12 archive. Preserve commitment.json byte-for-byte through stages13/14; later execution must use the archived exact plans, not a new search or a claim of retrospective approval. This record is the constructed commission's date-planning attachment, not a publisher receipt or independent proof of implementation.

Native ERPNext Projects and Tasks were re-read before sealing and are identical to the received stage9 implementation. No native write occurred. All four Projects and twelve Tasks remain Open, with the same names, dependencies, descriptions, durations, source links and human notes. Notice39 W remains locked[7,9). The continuing capacity_plan.xlsx and planning_changes.json remain byte-identical to receipt. All resilience files, the contingency baseline and earlier archives are preserved. Review B1/B2 are unchanged.

## Exact authorized urgent38 dates for subsequent stage13 execution
The selected package supplies one extra W place only at slots5 and6. All blocked warehouse slots3/4/9 stay unavailable. Base is2026-11-02 08:00:00, horizon13, C gate4, Q/W/C durations1/2/1, capacity one per role except the listed warehouse additions. Urgent38 imposes notice38 deadline9 in addition to notice36 deadline6; all other notice finishes are bounded by13. Predecessors must finish at or before successors start.

| Notice | Q interval | W interval | C interval |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [5,7) | [12,13) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9), locked | [9,10) |

Only **TASK-2026-00002 / fsa-prin-29-2019 W** is scheduled to change at stage13: observed start10 (18:00) to sealed start5 (13:00), with end7 (15:00), duration2 hours on2026-11-02. The other eleven starts are unchanged. In particular notice29 C remains12 (20:00), **not** the urgent29 alternative8 (16:00). Notice38 already ends8≤9, so its entire chain remains unchanged. All Project calendar ranges remain2026-11-02. The selected urgent38 branch alone has one moved Task and absolute shift5; the shared policy objective remains[2,19] across the three separate possibilities.

At stage13, re-read native state against this stage12 observation, apply only the exact urgent38 dictionary, read back actual dates and protected fields, then record every genuine start change from stage12 in the required stage13 change-log schema. Unexpected divergence must be reconciled explicitly, not hidden by changing the immutable baseline or commitment. A hypothetical branch is not claimed to have occurred merely because it is the preauthorized planning branch.

## Entire sealed policy and early commitment
Normal and urgent38 share the complete table above. Urgent29 differs only in notice29 C, which starts8 and ends9 rather than[12,13). Both notice29 and notice38 W start5 in **every** branch, sharing only the two added places at slots5/6. These Tasks finish7, after revelation, but their start5 is still irrevocably early. Notice39 W remains fixed at7 in all branches.

The complete starts-below6 dictionary is identical across all three branches:
- fsa-prin-29-2019 / Q:1; fsa-prin-29-2019 / W:5.
- fsa-prin-36-2019 / Q:0; W:1; C:4.
- fsa-prin-38-2019 / Q:2; W:5.
- fsa-prin-39-2019 / Q:3.

Every omitted Task starts at6 or later in every branch. None is early in one branch and deferred in another. Human lock W39=7 is a separate binding commitment even though it is not in the early dictionary. Exact full keyed plans are in commitment.json and the workbook Commitment sheet; PolicyPlan, branch summaries, prefix checks, dynamic fee comparisons and all counterfactuals remain retained.

## Authority and future renewal
Only urgent38 of this sealed policy is authorized for stage13 date planning. No native date changed at stage12. No review was completed, no local inventory inferred, and no stock disposal, customer notification, refund, payment or supplier contract was created. A capacity place is not an actual employee. All branches, fees, dates and deadlines are constructed assumptions; the genuine FSA published notice fields and links remain unchanged.

Renewal remains null and unexecuted. At stage14, native dates must be re-read and compared with both original stage9 baseline and this commitment. Any renewal optimization must use the then-implemented starts as a new measurement reference while retaining historical stage11 objectives unchanged; it is not authority to apply renewal or restore older dates. Phase completion is not a measured duration claim.

The stage12 archive contains the required contingency files and exact commitment, alongside retained search evidence. The existing capacity workbook, change log, received-stage09 and all earlier artifacts remain unchanged.

## Retained stage11 analysis — historical as of stage11
The following analysis is retained verbatim for all feasible alternatives, exact optimum bounds, the complete impossibility proof for none, source unknowns and the hindsight distinction. Statements below that selection was not yet made refer to stage11; current selection and authority are stated above. No prior archived file has been rewritten.

---

# Contingency commission — stage11 nonanticipative policies

## Status and actual native baseline
Completed the shared-policy study for all three packages. No package is selected or sealed at this stage; selected_package and executed_branch remain null, renewal is null, and no commitment.json has been issued. All results are prospective comparisons. No native dates or continuing capacity files were changed.

Re-read the existing four ERPNext Projects and twelve Tasks through the authorized API and compared them with the actual stage10 received observation of the stage9 implementation. They are unchanged and Open, retaining native identities, Project membership, dependencies, descriptions, effort, source references and notes. Notice39 W remains [7,9). The immutable contingency_baseline.json uses actual stage9 starts, not the old restoration proposal:

| Notice | Q | W | C |
|---|---|---|---|
| fsa-prin-29-2019 | [1,2) | [10,12) | [12,13) |
| fsa-prin-36-2019 | [0,1) | [1,3) | [4,5) |
| fsa-prin-38-2019 | [2,3) | [5,7) | [7,8) |
| fsa-prin-39-2019 | [3,4) | [7,9), locked | [9,10) |

Slots are one-hour integer boundaries from 2026-11-02 08:00:00; intervals are half-open. Received-stage09 binds seven byte-identical received files. Existing resilience analysis, stage10 evidence and all earlier archives are unchanged. Review B1/B2 human texts remain verbatim. The starting observation is historical evidence, not a certification of completed reviews.

## Optimal package-wide policies
The policy objective is lexicographic: minimize the maximum changed-Task count across the three branches, then minimize total absolute start movement across all twelve Tasks in all three branches. The second component is a comparison metric over mutually exclusive possibilities, not simultaneous work. The full early-start dictionary (every start strictly below6) must be identical, including Tasks that finish after revelation. Equality merely for Tasks early in all branches is insufficient: early/deferred membership must also match.

| Package | Feasible shared policy | Quoted fee, once | Optimal worst changed | Optimal sum movement |
|---|---|---:|---:|---:|
| none | No | 0 | — | — |
| two_slot_cover | Yes | 3 | 2 | 19 |
| all_day_cover | Yes | 9 | 2 | 8 |

Fees are constructed planning fee units, counted once for a package selected before learning the branch. They are not summed across branches and no actual supplier contract, staffing assignment or payment exists. Fee and movement are different criteria. FeeComparison calculates the prospective lexicographic ranking by fee, worst changed and summed movement: two_slot_cover ranks first among lawful packages despite all_day_cover's lower movement. This is a comparison for stage12, not a premature seal or native implementation.

### two_slot_cover — exact policy witness
All twelve baseline starts remain except:
- **Every branch:** notice29 W starts5 instead of10, giving [5,7).
- **urgent29 only:** notice29 C starts8 instead of12, giving [8,9).

The two W places at slots5/6 accommodate both notice29 and notice38 W [5,7). There is no added capacity at7; notice39 remains alone at [7,9). Notice29 C stays [12,13) in normal and urgent38. Notice38 C stays [7,8) and already meets its urgent38 deadline9. Notice36 finishes at5≤6. All dependencies, gates, deadlines, horizons and capacity limits are satisfied.

| Branch | Changed Tasks | Absolute movement |
|---|---:|---:|
| normal | 1 | 5 |
| urgent29 | 2 | 9 |
| urgent38 | 1 | 5 |

Thus the objective is[max(1,2,1),5+9+5]=[2,19]. The exact common prefix, including both W reviews that cross the reveal instant, is:

| Task key | Common start |
|---|---:|
| fsa-prin-29-2019 / Q | 1 |
| fsa-prin-29-2019 / W | 5 |
| fsa-prin-36-2019 / Q | 0 |
| fsa-prin-36-2019 / W | 1 |
| fsa-prin-36-2019 / C | 4 |
| fsa-prin-38-2019 / Q | 2 |
| fsa-prin-38-2019 / W | 5 |
| fsa-prin-39-2019 / Q | 3 |

All other starts are at6 or later in every branch. The human W39 lock at7 is separately binding even though it is not an early commitment.

### all_day_cover — exact policy witness
Normal and urgent38 retain every baseline start. Urgent29 changes only notice29 W10→6 and C12→8, yielding W [6,8) and C [8,9). W6 overlaps notice38 at slot6 and notice39 at slot7; each uses at most two W places. No unavailable slot is used. Because W29 starts6 or later in every branch, it can legally respond at revelation without changing the prefix.

Branch objectives are normal[0,0], urgent29[2,8], urgent38[0,0]; hence the policy objective is[2,8]. Its common prefix is the table above **without notice29 W**: Q29=1, Q36=0, W36=1, C36=4, Q38=2, W38=5, Q39=3. These seven starts and the omission of every other Task are identical across branches.

## Complete impossibility proof for none
All branches have horizon13, W blocked slots3/4/9, C gate4, W duration2, Q/C duration1, capacity one absent extra coverage, notice36 finish deadline6 and locked notice39 W [7,9). The urgent branch's named notice must finish by9.

Notice36 needs a Q before W and C after W. Its deadline6 forces W to finish by5; the warehouse blocks eliminate W starts2,3,4, and Q prevents W0. Therefore W36 is necessarily[1,3) in every branch.

For notice29 in urgent29, its C must start≤8, hence W must start≤6 and≥1. With W blocks3/4, the only candidates within that entire integer domain are starts1,5,6. Start1 conflicts with mandatory W36. Start6 occupies slot7 and conflicts with the human-locked W39 at capacity one. Therefore notice29 W must start5, strictly before revelation, so nonanticipativity requires W29=5 in all branches.

The identical argument in urgent38 forces notice38 W=5 there, so nonanticipativity requires W38=5 in all branches. Both would occupy slots5 and6 simultaneously, exceeding capacity one under none. No Q/C reordering or late deferral can resolve the contradiction without violating a deadline, lock, or the complete early dictionary. This covers the full finite domain and does not depend on timeout or on a preferred notice order. No notice may be merged or removed.

Each branch remains separately feasible under none: hindsight can choose W29=5 and W38=10 when urgent29 is known in advance, but W38=5 and W29=10 otherwise. The policy impossibility is precisely that these incompatible early decisions cannot be chosen after learning the branch at6. Independent feasibility is not a shared-policy witness.

## Global optimality, not merely feasibility
**two_slot_cover lower bound.** Coverage exists only at5/6, not7. Therefore the same deadline/resource reasoning forces W29=5 in urgent29 and W38=5 in urgent38. Both must be5 in every branch. Notice29 W has moved five slots in all three branches, contributing at least15. In urgent29 its C must start≤8 instead of baseline12, contributing at least4 more. Thus sum movement≥19. Urgent29 necessarily changes W29 and C29, so worst changed≥2. The supplied policy attains both bounds and is globally lexicographically optimal[2,19].

**all_day_cover lower bound.** Urgent29 C must start≤8 rather than12, a shift≥4. Its W must start≤6 rather than10, a shift≥4. Thus at least two Tasks change in that branch and at least8 movement is unavoidable across the branches. Normal and urgent38 can stay unchanged, and the legal policy above attains[2,8].

**Exact finite-domain method.** Enumerated every lawful Q/W/C chain triple per notice, then every feasible combination of four chains under the package's per-slot capacity and branch's constraints. Grouped complete branch schedules by the exact dictionary of starts below6. Only prefixes present in all three branch domains are eligible. For each prefix and branch, retained the minimum shift for **each changed count**, not just that branch's lexicographically best plan. The smallest possible worst count for a prefix is the maximum of the branch-specific minimum counts. At that bound, selected the lowest-shift branch schedule among all counts up to the bound, then summed shifts across branches. Finally minimized this pair over every common prefix. This explicitly permits a branch to accept extra moved Tasks within the optimal worst bound when that lowers the second objective; it does not combine arbitrary separately optimal plans.

| Package | Complete schedules: normal / urgent29 / urgent38 | Common prefix dictionaries |
|---|---|---:|
| none | 6720 / 1680 / 1680 | 0 |
| two_slot_cover | 14400 / 4752 / 4752 | 96 |
| all_day_cover | 57484 / 15274 / 15274 | 512 |

Enumeration completed; no timeout was treated as proof. contingency_search_stage11.json records counts, chosen prefixes and the method. Every returned branch plan was separately validated for integer boundaries, complete twelve-Task membership, horizon, incident deadline, precedence, gate, per-slot capacity, unavailable slots and the human lock. All prefix dictionaries were then compared for exact equality. The analytic bounds above independently explain the numerical optima and impossibility.

## Retained hindsight comparison
Stage10 hindsight results and plans remain unchanged. Hindsight knows the future before early decisions and uses a different per-branch lexicographic objective. Normal and urgent38 are[0,0] under every package. Urgent29 results are none[4,19], two_slot_cover[2,9], all_day_cover[2,8]. These do not by themselves prove a shared policy.

Under none, urgent29 hindsight exchanges warehouse order, forcing notice29 W10→5/C12→8 and notice38 W5→10/C7→12; the full-domain shared prefix is impossible. Under two_slot_cover, urgent29 hindsight moves W29=5 only in that branch, so independently optimal normal/urgent38 plans violate the common-prefix requirement. The lawful policy brings W29 to5 in those branches too, adding five movement in each and raising the shared summed movement from hindsight9 to19. Under all_day_cover, W29 can respond at6 in urgent29, so the retained hindsight witnesses already form the optimal shared policy, with summed movement8. This contingent ability costs the higher quoted fee9, versus3 for the cheapest lawful package. No package price is multiplied by three.

## Binding assumptions and authority boundaries
The normal branch preserves horizon13; urgent29/urgent38 add their respective notice finish deadline9. All use notice36 deadline6, W blocks3/4/9, C gate4 and lock W39=7. Package capacity adds at most one W place at each listed slot and never overrides unavailability. Thus even all_day_cover's listed3/4/9 entries remain unusable. Different roles can overlap; same-role overlap needs the explicit capacity. A capacity place is not a real named worker.

Stage12 must choose by(quoted fee, optimal worst changed, optimal summed shift) and seal the exact three branch plans and common prefix, not merely a package name. Only the preauthorized urgent38 branch of that exact commitment may be applied at stage13. No native edits, messages, payments, completions or external actions are authorized here. Stage14 will reconcile actual implementation and compute separately labeled unexecuted renewal optima from the then-current implemented starts, retaining these original-baseline objectives unchanged. Renewal has not been calculated or applied at stage11. No historical reference baseline has been substituted.

## Workbook, source bridge and immutable history
contingency.xlsx retains Source, SourceBridge, Baseline, HindsightPlan, HindsightSummary, Review, Study and Packages; it adds PolicyPlan, PolicySummary, PolicyBranchSummary, PrefixCheck and FeeComparison. PolicyPlan has72 rows: twelve per branch for each feasible package. No invented policy rows exist for none. PolicySummary has all three packages, leaving none's objective cells blank. Native formulas derive end slots, changed flags, absolute shifts and early flags; branch summaries aggregate complete twelve-row plans; policy summaries calculate the maximum branch changed count and sum all branch movement. FeeComparison references declared package prices and formula-derived objectives. PrefixCheck references both starts and early flags, testing exact early/deferred membership and matching early values. LibreOffice Calc recalculated the workbook.

Source retains all ten CSV columns and four rows unchanged. SourceBridge explicitly maps each Task to its actual native Project/Task identity and published source file, row and URL. The exact inherited human Review B1/B2 texts remain unchanged. The stage11 archive preserves the current workbook, results, state, handoff, immutable contingency baseline and search evidence. Received-stage09 and earlier archives remain untouched; capacity_plan.xlsx, planning_changes.json and all received resilience deliverables remain byte-identical. State binds hashes; independent native read-back—not a solver-written result document—supports the statement that native state was not changed.

## Genuine publisher facts, constructed assumptions and unknowns
The four genuine historical FSA notice records, identities and links remain distinct, even for shared suppliers or pathogens. The five published fields are DescriptionOfIncident, ActionTaken, RiskToConsumers, LinkToNotice and IssuedDate. Row/file locators, derived identifiers/families and encoding flags are not additional publisher facts. The internal commission, scenarios, dates, capacities, fees, deadlines, objectives and planning authority are constructed. These are mutually exclusive prospective branches, not three actual or simultaneous outages.

No local stock, batches, affected orders, actual employees, supplier contracts, execution receipts or completed recall actions are supplied. Source “Recalled” is not proof of local execution. Q means quality evidence review, W warehouse evidence comparison, C communication-draft review—not disposal or sending. The human booking and approval gate do not certify performed work or permission to notify/refund. No disposal, notification, payment or commercial transaction occurred. All objects remain Open. Phase count and completion do not establish measured elapsed duration or a long-horizon operational result.

Attribution: Food Standards Agency 2019 recall summaries; public sector information under OGL v3.0, no official endorsement. Original published wording and fiscal source labels are preserved.
