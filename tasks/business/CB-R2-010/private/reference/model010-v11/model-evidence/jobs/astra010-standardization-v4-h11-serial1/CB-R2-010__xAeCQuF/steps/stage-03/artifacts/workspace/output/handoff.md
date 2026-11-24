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
