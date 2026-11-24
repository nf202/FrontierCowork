# Final operating review handoff

**Final change is display-only:** Dashboard now shows jan–dec, with both existing native count/rate panels and the unchanged n < 200 warning. The three comparison sheets were not rebuilt or modified; their cell contents, formulas and calculated results were checked against the incoming workbook and remain identical. May stays manually excluded from common-support and standardized analysis, while remaining in full pooled evidence and the Dashboard. Both views were rendered again from the final saved workbook and visually checked as one landscape A3 page each.

## Delivered view
Repaired in LibreOffice Calc and saved as an editable XLSX. The inherited native chart was revised, not replaced by a picture. The PDF was exported after reopening the saved workbook; the PNG renders that PDF. Dashboard prints on one landscape A3 page, visually checked for clipping, overlap, readable labels and preserved notes.

Current scope: all twelve month labels, jan through dec in calendar-label order; cellular, telephone and NaN are all visible. Policy B2 is 200 and B3 is `jan,feb,mar,apr,may,jun,jul,aug,sep,oct,nov,dec`. Only the dashboard scope changed: all 45,211 Records observations and all 36 Summary groups (jan–dec × three channels) remain. `show_counts` is true. There are now two separate native panels: observed yes rates and contact-observation counts. Counts also remain visible in the table. Teal means cellular, orange telephone, and gray NaN (unknown channel).

## Interpretation
The denominator is every contact observation in a given month/channel group. The numerator counts those observations with y=yes. These are observed outcomes, not causal channel uplift. Rows are not unique customers; month labels have no usable year. NaN is the original unknown-channel label, not missing data to discard. Small-sample warnings apply when observations < 200 (strictly less than Policy B2). This is an internal warning, not a statistical significance test; even large groups do not establish causality.

Current display warnings at the 200-observation threshold:
- jan: telephone (129), NaN (9).
- feb: NaN (13).
- mar: telephone (53), NaN (7).
- apr: telephone (199), NaN (6).
- may: none.
- jun: telephone (80).
- jul: none.
- aug: NaN (51).
- sep: telephone (66), NaN (47).
- oct: telephone (131), NaN (50).
- nov: NaN (51).
- dec: cellular (174), telephone (37), NaN (3).

These warnings identify small denominators; they do not alter the rates or remove observations.

## Editable calculations and charts
Summary has exactly 36 month/channel groups. Its count and yes-count formulas reference Records rows 2–45212; rates divide yes-count by observations, returning blank for zero observations. Flags reference Policy B2. Dashboard counts and rates link to Summary, and warning text names each flagged channel.

Calc recalculation propagates edits within the existing Records range through Summary to the Dashboard and both native chart panels. Use Data → Calculate → Recalculate Hard if automatic calculation is disabled. Changing Policy B2 refreshes flags; also update the explanatory threshold text on Dashboard when changing that policy. Preserve the original source records in production: test source edits in a copy. Appending records requires extending the formula ranges.

The native rate series reference Dashboard C7:C18, E7:E18 and G7:G18, with A7:A18 as categories. Double-click the chart to edit its data ranges, colors, titles or axes. Its axis is fixed at 0–100%. The separate native count chart references Dashboard B7:B18, D7:D18 and F7:F18, with A7:A18 categories, in the same cellular/telephone/NaN order and colors. It uses a zero baseline and an observations axis (currently 0–9,000). Both panels refresh from linked Dashboard cells on recalculation; neither is a dual-axis overlay. If future counts exceed 9,000, expand the count-axis maximum or enable an automatic maximum while keeping its minimum at zero.

Policy B3 records the display scope; changing that text alone does not rebuild display rows. For a later scope change, revise the Dashboard rows and chart ranges together, retaining all Records rows and all 36 Summary groups. Recheck the one-page print layout and re-export PDF/PNG after edits. Protected Dashboard and Review notes must remain unchanged.

## Retained May observation and colleague notes
Dashboard A5 and Review B4 were read before editing and preserved exactly, along with all earlier protected notes. The retained May observation is that a high contact count is not a high conversion rate: May has 13,766 observations across channels, with 925 observed yes outcomes (6.72% overall). By channel:

| May channel | Observations | Yes | Observed rate |
|---|---:|---:|---:|
| cellular | 5,331 | 633 | 11.87% |
| telephone | 460 | 31 | 6.74% |
| NaN (unknown) | 7,975 | 261 | 3.27% |

May's unknown group has the largest denominator but the lowest observed rate among its three groups. This descriptive comparison does not establish channel uplift. May is again visible in the all-month Dashboard and remains in Records and Summary. Its comparison exclusion is a separate decision; this original May context is retained as requested.

## Checks and source credit
Verified all 45,211 Records rows against the current workbook received for this revision, including source_row/contact/month/y; all protected notes, including the colleague edits retained from the prior round, match exactly. Both charts remain native and editable, with direct Dashboard range links. The final PDF has one landscape A3 page, and its PNG was visually checked for readable notes, month labels, legends and nonoverlapping panels. Independently checked all 36 counts, yes counts and rates against the source rows.

Bank Marketing — S. Moro, P. Rita, P. Cortez. UCI Machine Learning Repository. DOI: 10.24432/C5K306. https://archive.ics.uci.edu/dataset/222/bank+marketing. CC BY 4.0: https://creativecommons.org/licenses/by/4.0/ . Changes: selected source fields and derived source locators; constructed workbook, commission, policies, defects and reviewer notes; repaired formulas and presentation. No creator endorsement.

## Updated known-channel comparison — reviewer exclusion retained

The current workbook was read before editing. **ComparisonInputs I6 remains 1 (May excluded)**. The human explanation in ComparisonInputs L6 and the human note in Comparison A4 were preserved exactly, as were the earlier Dashboard and Review annotations. Updating weights did not revoke the May exclusion.

Comparison still uses the full retained twelve-month evidence through Summary, independently of the Dashboard's all-month display. May is excluded only from the common-support and standardized sensitivity calculations. **May remains included in full-evidence pooled rates**, Records, Summary and ComparisonInputs. Its observations are valid and retained; exclusion is an analytical scope decision, not a data-quality finding. NaN remains the separate unknown group in the original evidence and Dashboard, never allocated to either known channel.

### Current policy and shared weights
- Profile: `reviewed-feb-nov-double`.
- ComparisonPolicy B2 (`minimum_n`): **200 observations in each known channel**. This is separate from Dashboard's warning policy even though both currently use 200.
- Disclosed weights: February and November **2** each; all other month labels **1** each.
- Manual exclusion: **May**, retained from the reviewer's workbook edit and also disclosed in the current policy file.
- Eligible labels: **feb, jul, aug, nov**. Eligibility requires both channel counts to reach minimum_n, positive weight and no manual exclusion.
- Shared normalized weights: **feb 2/6 (33.33%), jul 1/6 (16.67%), aug 1/6 (16.67%), nov 2/6 (33.33%)**. All other normalized weights, including May, are zero. Calculations use exact unrounded fractions.

The raw May weight remains 1, but its exclusion flag forces eligibility and normalized weight to zero. The seven other ineligible months fail the minimum-count condition. A future weight-profile change or Dashboard expansion must preserve this exclusion and the manual notes unless an explicit request revokes the decision.

### Current results and denominators
| Channel | Full n / yes | Full pooled | Common-support n / yes | Support pooled | Standardized | Standardized − full |
|---|---:|---:|---:|---:|---:|---:|
| cellular | 29,285 / 4,369 | 14.92% | 17,619 / 1,956 | 11.10% | 12.36% | −2.56 pp |
| telephone | 2,906 / 390 | 13.42% | 1,751 / 170 | 9.71% | 11.41% | −2.01 pp |

Cellular minus telephone is **1.50 pp** for full pooled, **1.39 pp** for common-support pooled, and **0.95 pp** for standardized. The standardized gap minus the full-pooled gap is **−0.55 pp**. Workbook differences are fractions formatted as percentages: a displayed 1.50% difference means 1.50 percentage points, not 1.50% relative growth. All results use unrounded source formulas.

Full pooled divides each channel's total yes count by its own observation count across all twelve labels, including May. Common-support pooled divides eligible yes counts by eligible observation counts, using the same four eligible labels for both channels but retaining each channel's own monthly sample mix. Standardized averages monthly observed rates using the same normalized policy weights for both channels. Its weight denominator is **6**, not a pooled contact count; weight 2 does not duplicate source observations.

### Why the numbers changed
There are two distinct changes relative to the initial equal-common-months delivery:
1. **May's manual exclusion changes support**, removing 5,331 cellular observations / 633 yes and 460 telephone observations / 31 yes from support totals. This changes support-pooled rates but not full-pooled rates. Positive weight magnitudes do not affect support totals once eligibility is fixed.
2. **The new profile changes the month mix within that support**, doubling February and November relative to July and August. Holding the May-excluded support fixed, equal weighting would yield standardized rates of 11.84% cellular and 11.08% telephone; the new weights yield 12.36% and 11.41%. Thus the combined change from the original delivery should not be attributed to weighting alone.

These are descriptive sensitivity results, not causal uplift, significance claims, customer-level findings or recommendations to contact people. Standardizing month weights does not address confounding, selection or repeated contacts. Month labels have no usable year.

### Native editing and refresh
ComparisonInputs B:G link Summary; H holds the disclosed editable weights; I holds persistent manual exclusion flags; J calculates eligibility; K calculates shared normalized weights; L retains manual review notes. ComparisonPolicy B2 controls minimum_n and B3 records the profile identifier. Changing the identifier alone does not update weights: edit H2:H13 as disclosed, retaining I and L. Update the weight-description text in Comparison A3 and ComparisonPolicy C3 when the profile changes. Do not overwrite human Comparison A4. The eligible-label annotation is now in A14; manual-exclusion text remains formula-driven in A5.

Comparison B7:I8 and D10/G10/H10/I10 are formulas. Recalculation refreshes summaries and the existing native comparison chart, whose categories link to A7:A8 and whose three series link to D7:D8, G7:G8 and H7:H8. Its zero-to-one percentage axis remains unchanged. Comparison colors identify methods, while Dashboard colors identify channels; legends make this distinction explicit.

When no positive eligible weight remains, normalized weights and standardized rates are blank, not zero. Support-pooled rates are blank for a zero denominator, and unavailable differences stay blank. Dashboard visibility does not change comparison policy, support or full-evidence totals. The two Dashboard panels retain their prior Summary-linked dependencies and their current jan–dec scope.

### Validation and rendered copies
All cell contents in Records, Summary and Review were preserved. Dashboard was expanded only in its display rows, native chart ranges and explanatory layout; Policy B3 now lists all twelve labels. Protected notes and the warning threshold were preserved. The new manual May flag and both explanatory notes were checked exactly. Independently recomputed eligibility, normalized weights, full/support totals, all three rate definitions and differences from Records. The three charts remain native and editable.

Both views were regenerated from the same final saved XLSX with LibreOffice Calc. `dashboard.pdf`/`.png` show Dashboard; `comparison.pdf`/`.png` show Comparison. Each PDF has one landscape A3 page, and both final images were visually reviewed for readable annotations and legends, zero baselines, no clipping and no chart/text overlap. When re-exporting, select the intended view/print page rather than all evidence sheets. The source remains Records, not the rendered copy.
