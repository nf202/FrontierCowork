# Operational spend dashboard handoff

## Round 2 — current focus

Replacement card inspected: the outline surrounds Legal’s short leftward orange bar, identifying **Legal / negative_gbp / -£100,201.40**. Community’s positive bar is restored to blue 215C98. Only Legal’s negative point is gold FFC000; both series retain their prescribed base colors. Focus now links to Dashboard!C14; focus.csv and delivery.csv were refreshed after Calc recalculation. The same workbook was saved, reopened, and exported to control.pdf and preview.png. Final PDF raster visually inspected: only the Legal negative bar is gold, Community is blue, all categories remain readable, and negative coverage and zero baseline remain intact. Source facts, signed notes, Review and original draft artifacts are preserved.

## Round 1 history (superseded focus; retained audit narrative)

### Completed
- Loaded and recalculated the native workbook in LibreOffice Calc. Lines contains all 1,221 published allocation rows once, keyed by source_id:source_record. Existing keys, source values, reviewer notes and Review sheet retained. Source sheet supplies the complete original CSV fields as an additional audit entry point.
- Lines positive and negative amounts use MAX/MIN formulas. Dashboard uses linked SUMIF formulas and a separate net formula for all 16 observed services. Focus amount links to Dashboard!B4.
- Red outline identifies **Community / positive_gbp / £2,487,587.29**: the long rightward blue bar, not its small leftward orange adjustment. Only that native data point is gold FFC000. Base series remain 215C98 and D06A24.
- delivery.csv contains every non-note field after the key for active export sheets Lines and Dashboard, including empty native_journal cells. Values were read after native Calc recalculation. focus.csv is the current selection snapshot.

## Visual stages
Draft rendered and inspected (draft.pdf and draft.png retained). Draft had readable categories, but labels abutted the zero line and numeric ticks were unnecessarily fractional. Final refinement moved labels outside the negative extent, removed the gray wall, used whole-GBP ticks including zero, and applied the single-point focus.
Saved control.xlsx, reopened it in Calc, then exported control.pdf and preview.png from that reopened chart. Visually inspected the final PDF raster: all 16 labels are visible and unclipped, negative coverage extends to -500,000, the zero baseline is present, legend colors are distinct, and only Community's positive component is gold. Small amounts remain proportionally small on the common linear scale. PDF prints the chart only; underlying audit tables remain in the workbook.

## Limits and continuation
Source is the supplied immutable Rushmoor spending derivative described by source_dictionary.json, not a bank statement. Source month is publication month, aliases do not recover legal supplier identities, repeated transaction numbers can be allocations, and negatives do not prove refunds. Control Accounts is retained solely as an observed service category. No payment is authorized or real cash flow inferred. Publication status is PASS_WITH_CONDITIONS; consult the original manifest and rights review for underlying resource URLs and reuse conditions.

Native journal evidence was not supplied and remains blank. No original internal employee message is claimed: commission, review card, draft defects, policies, reviewer notes and timing are constructed. No dynamic feature is claimed. Future appended allocations require extending formula ranges and refreshing the exports/chart as appropriate. A later review card should replace only the current point style and Focus snapshot, preserving source rows, human notes and any earlier ledger entries. Do not interpret the focus as a source-value correction.
