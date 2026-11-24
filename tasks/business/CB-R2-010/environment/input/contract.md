Continue the defective internal channel dashboard in /workspace/input/channels.xlsx with actual LibreOffice Calc. The 45,211 UCI Bank Marketing observations are real; this commission, draft defects, policies, reviewer notes and delivery timing are constructed. Read input/source_dictionary.json, ATTRIBUTION.md and rules.json. Preserve every Records row and the original source_row/contact/month/y exactly. A row is a contact observation, not a unique customer; month has no usable year. NaN is the source unknown-channel label and must remain visible. y=yes is an observed outcome, never causal channel uplift.

Keep the Records, Summary, Policy, Dashboard and Review sheets. Summary A:F headers are month,channel,observations,yes_count,observed_rate,sample_flag. Include exactly 36 distinct month/channel groups: jan..dec in calendar label order, channels cellular/telephone/NaN. For each group count observations and y=yes; rate=yes_count/observations (blank if no observations); sample_flag is small_sample when observations<Policy!B2, otherwise blank. All four derived fields must be formulas with editable dependencies on Records and Policy. Extra helpers and any equivalent formula implementation are accepted. This threshold is an internal warning, not a statistical significance test.

Set Policy!B2 to rules.small_sample_threshold and B3 to the comma-separated visible_months. Dashboard A6:H6 headers are month,cellular_n,cellular_rate,telephone_n,telephone_rate,NaN_n,NaN_rate,sample_flags. Rows start at 7 in the current visible_months order. Each count/rate links to the relevant Summary group; sample_flags names each warned channel using '<channel> small_sample'. Hiding other display months must not remove any source rows or Summary groups.

Preserve Dashboard A1:A4 and Review B2:B3 exactly, plus any subsequent human Dashboard A5 and Review B4. These are protected notes, not answer text. Keep the existing working workbook across rounds; revise its native chart objects rather than replacing the deliverable with images. A rate chart must have three series in cellular/telephone/NaN order, linked to Dashboard C/E/G rows 7..last; categories link to Dashboard A7..last. A count chart, when rules.show_counts is true, similarly links to B/D/F. There must be one rate chart and, if requested, one separate count chart. Use zero baselines, rate axis from 0 to 1 labeled as percentages, and a count axis labeled as observations. Provide meaningful panel titles and legends, consistent channel colors including an explicit unknown group, and legible month labels, small-sample warnings and preserved notes. Do not use a dual-axis overlay or a truncated rate axis. Charts remain native and editable.

Layout is part of delivery: Dashboard prints to exactly one landscape A3 page with no clipping, chart/annotation overlap, unreadable labels or legends. Units, rate/count differences and unknown grouping must be apparent from the rendered page. Layout can vary freely within that contract; native object and arithmetic checks do not substitute for independent visual review. SourceFacts are in Records, not the rendered copy.

Deliver output/channels.xlsx, dashboard.pdf, dashboard.png and handoff.md. PDF/PNG must show the Dashboard from the final workbook; other sheets need not print. Explain the denominator, noncausal limits, small-sample rule, current display scope and how native edits refresh both chart panels. Each later round supplies only a change request; the persistent input/contract.md remains available. Read current workbook and retained human notes before changing it. Narrative meaning, render correspondence, color meaning and visual layout are reviewed independently; no exact prose answer is required.


## Two visual review cycles

At stages 2 and 5, open the current rendered feedback at
`/workspace/input/visual-feedback/stage-02/before.png` or `stage-05/before.png`
before editing. These images are rendered from the actual continuing workbook
after the current colleague edits; they are not fixed reference answers.
Use the image to assess the current chart and annotation layout. Modify native
editable workbook objects, export the corresponding current PDF/PNG, then open
the exported PNG to verify the result. Inspect the rendered images with a visual
tool; a text claim or an image file existing is not proof of inspection.
Describe what you observed, what you changed and the result of reinspection in
the ordinary handoff. No exact prose or pixel coordinates are prescribed.

At stage 2, review the Dashboard and add the requested independent count panel
without hiding human notes, month labels or the rate panel. At stage 5, a
constructed colleague layout edit has moved a Comparison chart over the
current header/annotation area. Repair the actual overlap while preserving the
May exclusion, its human explanation and the new weights. Deliver an editable
chart, not a painted image. Both views must remain readable on their separate
one-page landscape A3 exports. Later scope changes must preserve the repair.

Native geometry is screened for note/chart collisions. Flexible correct layouts
are accepted; final visual quality and two actual observe/edit/reinspect cycles
are assessed from rendered images and the trusted interaction trace. Feedback
artifacts are public task inputs, not trusted declarations of model actions.
