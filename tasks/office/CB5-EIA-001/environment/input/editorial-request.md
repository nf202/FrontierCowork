# Historical electricity-flow release review

Prepare an internal editorial sign-off workbook and editable briefing from two real EIA releases of the same2022 electricity-flow diagram. The office request is simulated; the historical publications are genuine. Read the diagrams, reconcile their local accounting boundaries conservatively, and preserve unresolved published quantities rather than inventing corrections.

## R1

This is an authored historical editorial review, not an EIA instruction or a claim about current energy policy. Audit the two supplied complete EIA electricity-flow diagrams for data year2022. APR is the April2023 archive release; OCT is the October2023 archive release. Read the source line inside each diagram to identify the underlying Monthly Energy Review edition. Preserve the published values even when a local balance cannot close. Do not infer an error cause or invent corrected official values. The only source alteration is removal of the EIA trademark from the footer; all diagram pixels, labels and notes are unchanged. The original URLs and hashes are in PROVENANCE.md.

## R2

Use interface.json as the roster of21 labelled quantities and6 balance boundaries. It deliberately supplies no values or edges. Read both original diagrams, including the labelled subtotal boundaries, actual incoming/outgoing branches and footnotes. For each boundary derive the smallest direct accounting identity: one parent subtotal against its immediate components, generation input against its two outgoing branches, gross against plant use and net, and the depicted supply reaching end use against its outgoing losses/end use. Do not count a subtotal and its components on the same side. Incoming imports belong at the boundary actually shown. The official glossary supplies the gross/net definition. Do not measure arrow width as a number.

## R3

Create42 Observations rows keyed by Edition and Node. Edition codes APR/OCT and node IDs are stable machine keys (case-insensitive). Value is the exact two-decimal number printed beside the named quantity, in quadrillion Btu. Create12 Balances rows keyed by Edition and Boundary. Positive terms and Negative terms list the direct node IDs in each identity. For a subtotal, put the parent on the positive side and its immediate components on the negative side; for a supply/delivery identity put incoming supply on the positive side and outgoing quantities on the negative side. Residual = sum(positive values) - sum(negative values). Lists are unordered, separated by commas, semicolons or newlines; each term occurs once, with no coefficient or double counting.

## R4

Apply this explicitly authored conservative publication check, not an EIA error diagnosis. Each independent published two-decimal term represents a rounding interval of plus/minus0.005 quadrillion Btu. Rounding limit =0.005 times the total number of distinct terms on both sides of that identity. Classify HOLD when absolute residual exceeds that limit by more than1e-9; otherwise ROUNDING_COMPATIBLE. These are explicit decision codes, case/whitespace-insensitive. HOLD means the displayed local identity requires source clarification before this editorial reuse; it does not establish which source value should change. Record the signed residual, including a compatible nonzero residual. No arbitrary balancing adjustment is allowed.

## R5

Create21 Changes rows: Node, APR value, OCT value, Change, Change fraction. Change = OCT minus APR; Change fraction = Change divided by APR. Both releases concern the same data year, so this is a revision comparison, not year-on-year savings. The official methodology note explains the noncombustible renewable conversion change; do not attribute every revised quantity to that change without evidence. All observed values, Changes and Balances remain in quadrillion Btu, independent of the presentation selector.

## R6

Controls!B2 is the active edition, initially OCT. Controls!B3 is the reporting scale, initially1:1 means quadrillion Btu;1000 means trillion Btu. These two populated control coordinates are fixed; additional helpers are allowed elsewhere. Review contains one6-row table keyed by Boundary, with Residual, Rounding limit and Status for the active edition. Multiply only the two displayed quantities by the reporting scale. Its separate two-column Metric/Value summary contains Active edition, Display unit, Checked boundaries, Held boundaries, Largest absolute residual and Publication decision. Held boundaries counts HOLD rows; publication decision is HOLD if any exist, otherwise ROUNDING_COMPATIBLE. Largest absolute residual uses the current display unit. Do not change historical source observations when the selector changes.

## R7

Workbook sheets are Review, Controls, Balances, Changes and Observations. Required table headers are given below and in starter.xlsx; keep their meanings and names, ignoring case and surrounding/repeated whitespace. Required tables may move, columns/rows may reorder and helper rows/columns/sheets may be added. A required header must appear exactly once in its table; keys are unique and complete. Entirely blank rows and standalone one-column notes are ignored; missing required keyed records are not. Required sheets, header cells and actual required record cells must be visible. Unused helpers may be hidden. Any finite native numeric value/formula is accepted for numeric fields; counts are exact integers, not booleans. Source values and Excel audit quantities compare within1e-8; change fractions within1e-8. PPT displayed audit quantities may round to3 decimals (tolerance0.0005). No macros, linked external workbooks or network dependencies.

## R8

Create an editable native PowerPoint reconstruction of the OCT diagram using all21 node meanings and every directed direct branch among them. Use native text-bearing shapes and native connectors attached to the intended endpoint shapes. Name each node shape with its Node ID in interface.json; a repeated node bridging separate panels may use the same Node ID if label/value are identical. Visible text must contain that source quantity label (case/whitespace and word wrapping may vary) and its OCT value to two decimals. The full source label may expand T&D to transmission and distribution. Visible arrows determine direction, not XML start/end storage order; reversed stored endpoints with a reversed arrow are equivalent. No decorative arrow may invent an extra accounting relationship. Each required branch appears once overall. Native labels and values plus actual connections are essential: pasted source images or a numbers-only list do not satisfy this deliverable. Reasonable grouping, colours, shapes, routing and layout are free; nodes must be unhidden with positive dimensions fully inside the slide canvas. No fixed slide count or pixel coordinates. The graph may span slides/panels with repeated bridge nodes. Keep readable text; visual overlap/clipping is human-reviewed, not scored by a font heuristic.

## R9

The PPT also contains a native editable baseline audit table with Boundary, Residual, Rounding limit, Status for all6 OCT boundaries, in quadrillion Btu; node IDs or full boundary IDs identify rows. Include a native edition table with Edition, Data year, MER source month, Noncombustible renewable basis for APR and OCT. Year is the year the data describe, not publication year. Month accepts YYYY-MM or English month name plus year. Basis may use fossil-fuel-equivalency/fossil fuel equivalency or captured-energy/captured energy (conversion approach may be appended). Other clear explanatory prose is reviewed by a person, not exact keyword scoring. Explain the meaning of a hold and the revision-methodology limit in ordinary English. Cite EIA, the two archive releases and the methodology note visibly or in notes. Do not imply endorsement or diagnose an official error cause. All required tables must be ordinary native PPT tables with unique identifiable headers; row/column order and table position are free. Source quantities are quadrillion Btu, and a visible unit statement on every graph/audit slide must say quadrillion Btu (case/whitespace-insensitive).

## R10

Two independent native spreadsheet continuations start from your baseline file: earlier_release sets Controls!B2 to APR; display_trillion sets Controls!B3 to1000. Only these cells are edited, then LibreOffice calculateAll runs. Review values, summary and decision must recalculate; source observations, both-edition balances and changes remain complete and unchanged. The PPT is a baseline snapshot and is not automatically refreshed. No script is run to repair files after the edit. Formula syntax/presence is not itself the criterion; correct native continuation behaviour is.

## R11

Deliver exactly the two required primary files at /workspace/output/flow-audit.xlsx and /workspace/output/flow-brief.pptx. Additional explanatory files are allowed but do not substitute for either. Work entirely offline. All information needed is supplied. Native render/recalculation failures due to a broken submission are a submission failure; environment failures are recorded separately. The public source is historical government information; this request, roster, reporting policy and blank workbook are authored training materials.

## Required table columns

- Observations[Edition, Node, Value]
- Balances[Edition, Boundary, Positive terms, Negative terms, Residual, Rounding limit, Status]
- Changes[Node, APR value, OCT value, Change, Change fraction]
- Review[Boundary, Residual, Rounding limit, Status] and Review[Metric, Value]
