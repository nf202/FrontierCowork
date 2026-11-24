# Channel dashboard handoff

## Delivered view
Repaired in LibreOffice Calc and saved as an editable XLSX. The inherited native chart was revised, not replaced by a picture. The PDF was exported after reopening the saved workbook; the PNG renders that PDF. Dashboard prints on one landscape A3 page, visually checked for clipping, overlap, readable labels and preserved notes.

Current scope: sep, oct, nov and dec, in that order; cellular, telephone and NaN are all visible. Policy B2 is 200 and B3 is `sep,oct,nov,dec`. Only the dashboard scope changed: all 45,211 Records observations and all 36 Summary groups (jan–dec × three channels) remain. `show_counts` is true. There are now two separate native panels: observed yes rates and contact-observation counts. Counts also remain visible in the table. Teal means cellular, orange telephone, and gray NaN (unknown channel).

## Interpretation
The denominator is every contact observation in a given month/channel group. The numerator counts those observations with y=yes. These are observed outcomes, not causal channel uplift. Rows are not unique customers; month labels have no usable year. NaN is the original unknown-channel label, not missing data to discard. Small-sample warnings apply when observations < 200 (strictly less than Policy B2). This is an internal warning, not a statistical significance test; even large groups do not establish causality.

Current display warnings at the 200-observation threshold:
- sep: telephone (66), NaN (47).
- oct: telephone (131), NaN (50).
- nov: NaN (51).
- dec: cellular (174), telephone (37), NaN (3).

These warnings identify small denominators; they do not alter the rates or remove observations.

## Editable calculations and charts
Summary has exactly 36 month/channel groups. Its count and yes-count formulas reference Records rows 2–45212; rates divide yes-count by observations, returning blank for zero observations. Flags reference Policy B2. Dashboard counts and rates link to Summary, and warning text names each flagged channel.

Calc recalculation propagates edits within the existing Records range through Summary to the Dashboard and both native chart panels. Use Data → Calculate → Recalculate Hard if automatic calculation is disabled. Changing Policy B2 refreshes flags; also update the explanatory threshold text on Dashboard when changing that policy. Preserve the original source records in production: test source edits in a copy. Appending records requires extending the formula ranges.

The native rate series reference Dashboard C7:C10, E7:E10 and G7:G10, with A7:A10 as categories. Double-click the chart to edit its data ranges, colors, titles or axes. Its axis is fixed at 0–100%. The separate native count chart references Dashboard B7:B10, D7:D10 and F7:F10, with A7:A10 categories, in the same cellular/telephone/NaN order and colors. It uses a zero baseline and an observations axis (currently 0–4,000). Both panels refresh from linked Dashboard cells on recalculation; neither is a dual-axis overlay. If future counts exceed 4,000, expand the count-axis maximum or enable an automatic maximum while keeping its minimum at zero.

Policy B3 records the display scope; changing that text alone does not rebuild display rows. For a later scope change, revise the Dashboard rows and chart ranges together, retaining all Records rows and all 36 Summary groups. Recheck the one-page print layout and re-export PDF/PNG after edits. Protected Dashboard and Review notes must remain unchanged.

## Retained May observation and colleague notes
Dashboard A5 and Review B4 were read before editing and preserved exactly, along with all earlier protected notes. The retained May observation is that a high contact count is not a high conversion rate: May has 13,766 observations across channels, with 925 observed yes outcomes (6.72% overall). By channel:

| May channel | Observations | Yes | Observed rate |
|---|---:|---:|---:|
| cellular | 5,331 | 633 | 11.87% |
| telephone | 460 | 31 | 6.74% |
| NaN (unknown) | 7,975 | 261 | 3.27% |

May's unknown group has the largest denominator but the lowest observed rate among its three groups. This descriptive comparison does not establish channel uplift. May is now outside the dashboard display but remains in Records and Summary; this context is retained as requested.

## Checks and source credit
Verified all 45,211 Records rows against the current workbook received for this revision, including source_row/contact/month/y; all protected notes, including the colleague edits retained from the prior round, match exactly. Both charts remain native and editable, with direct Dashboard range links. The final PDF has one landscape A3 page, and its PNG was visually checked for readable notes, month labels, legends and nonoverlapping panels. Independently checked all 36 counts, yes counts and rates against the source rows.

Bank Marketing — S. Moro, P. Rita, P. Cortez. UCI Machine Learning Repository. DOI: 10.24432/C5K306. https://archive.ics.uci.edu/dataset/222/bank+marketing. CC BY 4.0: https://creativecommons.org/licenses/by/4.0/ . Changes: selected source fields and derived source locators; constructed workbook, commission, policies, defects and reviewer notes; repaired formulas and presentation. No creator endorsement.

## Added known-channel comparison — full retained evidence

The same editable workbook now includes `ComparisonPolicy`, `ComparisonInputs` and `Comparison`. This is a separate descriptive analysis, **not** a comparison limited to the Dashboard's sep–dec display. All twelve labels feed ComparisonInputs directly from Summary. NaN remains untouched in the full evidence and Dashboard and is never allocated to a known channel.

### Applied comparison policy
- Profile: `equal-common-months`.
- ComparisonPolicy B2 (`minimum_n`): **200 in each known channel**. This determines common support; it is separate from Dashboard's small-sample warning policy, even though both currently use 200.
- Each disclosed input month weight is **1**, nonnegative. A month is eligible only when both channels meet minimum_n, weight is positive, and `manual_excluded` is 0.
- Eligible months: **feb, may, jul, aug, nov**. Their normalized weights are **0.20 each**, identical for both channels. The other seven months have normalized weight 0 because at least one known channel does not meet minimum_n.
- Manual exclusions: **none**. A future manual exclusion is a scope decision, not a correction or withdrawal of original source observations. Weight-profile changes must retain exclusion flags and review notes unless an explicit request revokes them.

### Results and denominators
| Channel | Full n / yes | Full pooled | Common-support n / yes | Support pooled | Standardized | Standardized − full |
|---|---:|---:|---:|---:|---:|---:|
| cellular | 29,285 / 4,369 | 14.92% | 22,950 / 2,589 | 11.28% | 11.85% | −3.07 pp |
| telephone | 2,906 / 390 | 13.42% | 2,211 / 201 | 9.09% | 10.21% | −3.21 pp |

Cellular minus telephone is **1.50 pp** for full pooled, **2.19 pp** for common-support pooled, and **1.64 pp** for standardized. The standardized gap minus the full-pooled gap is **+0.14 pp**. Calculations use unrounded values; displayed values are rounded to two decimals. Workbook differences are stored as rate fractions and formatted as percentages: a displayed 1.50% difference means 1.50 percentage points, not 1.50% relative growth.

Full pooled uses each channel's own total yes count divided by its own observation count across all twelve month labels. Common-support pooled applies the same eligible-month set to both channels, then divides eligible yes counts by eligible observation counts. It still weights monthly rates by each channel's own sample sizes. Standardized instead averages monthly observed rates with the shared normalized policy weights. Its weighting denominator is the sum of positive eligible policy weights (currently 5), not a pooled contact count.

These numbers differ for two distinct reasons: restricting to common support changes which observations enter, and standardization changes the month mix within that support. Equal month weights give each eligible month 20%, irrespective of sample size. This controls the descriptive month weighting only; it does not address confounding, selection, repeated contacts or other differences. There is no causal uplift, significance claim, customer-level conclusion or recommendation to contact people.

### Editing and refresh
ComparisonInputs B:G link Summary; H holds editable disclosed weights, I holds persistent manual exclusion flags, J calculates eligibility, K calculates shared normalized weights, and L is reserved for manual review notes. ComparisonPolicy B2 controls the minimum count and B3 records the profile identifier. Changing the identifier alone does not change weights: update H2:H13 with the disclosed profile and retain I and L. Also update the current weight-description text in Comparison A3 and policy notes if the profile changes; eligibility and exclusion annotations are formula-driven.

Comparison B7:I8 and D10/G10/H10/I10 are formulas. The native comparison chart links to Comparison D7:D8, G7:G8 and H7:H8 with A7:A8 categories. Chart colors identify **methods**, unlike the Dashboard, where they identify **channels**; each chart has its own explicit legend. Recalculation propagates editable policy/weight/exclusion changes through inputs, summaries and the native chart. If no positive eligible weight remains, normalized weights and standardized rates are blank; support pooled rates are blank when their denominator is zero, and unavailable differences stay blank rather than implying zero.

Changing Dashboard month visibility does not change ComparisonPolicy or the full-evidence comparison. Existing source rows, all Summary groups, original Dashboard/Review notes and retained May context remain intact. Dashboard count/rate panels retain their previous direct range links and update through their own Summary dependencies.

### Rendering and validation for this delivery
Both views were re-exported from the same final saved XLSX using LibreOffice Calc. `dashboard.pdf`/`.png` show only the Dashboard; `comparison.pdf`/`.png` show only Comparison. Each PDF is one landscape A3 page. Both final images were visually reviewed for readable notes, labels, legends and nonoverlapping panels. When re-exporting, select the intended view/print page rather than printing all evidence sheets; Records remains the source evidence, not a rendered extract.

Independently recomputed eligibility, normalized weights, pooled/support/standardized rates and differences from Records, and verified the native chart references. All cell contents in the five pre-existing sheets match the workbook received for this revision. All three charts remain native and editable, and no source data were removed.
