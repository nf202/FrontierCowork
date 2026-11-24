# Historical change-control training deliverables

## R1

This is an authored historical training exercise using a real NIST diagram, not a current security-compliance determination or authority to deploy. Reconstruct only the lower detailed graph on PDF page90/G-4. Preserve every node occurrence, directed edge and Yes/No meaning. The two bridge crossings are not junctions. N01 No is a real self-loop.

## R2

Create process.pptx with the whole graph on one slide as editable native text-bearing nodes and attached native connectors, plus a native editable Readiness results table. A screenshot, rasterized map, text-only edge list or decorative unattached lines do not satisfy the map. Each node shape name is its public NodeID. Connector order/shape names are free. Direction follows the visible arrowhead, not XML start/end order. Each semantic directed edge has exactly one arrowhead at its destination. It may consist of a chain of native attached connectors through transparent, text-free routing anchors named ROUTE:<edge name>:<index>. Name its first segment <edge name> and further segments SEG:<edge name>:<index>. Routing anchors are geometry aids, not extra source nodes. Every chain has no branch, consumes all its segments, and connects two required source nodes (possibly the same node for the self-loop). This avoids engine-specific same-node auto-routing defects; direct native self-loops are also valid. Use visible native Yes/No labels near their corresponding connectors. Name each such label shape LABEL:<connector name> so its association remains editable and unambiguous. Store that same Yes/No in connector name (e.g. Yes or edge-07-Yes). Unlabelled source edges use name NEXT or ending -NEXT. Label whitespace and case are free. No source edge list is supplied.

## R3

Layouts, colours and line routing may differ. Nodes may use rectangles, rounded rectangles or diamonds. Node text must preserve the provided source wording, allowing case, whitespace, line breaks, run splitting and ordinary punctuation differences. All required nodes and text must be visible, axis-aligned and within the slide. Native grouping is permitted if absolute geometry remains equivalent. Nodes must not overlap each other. Do not overlay opaque objects over required text. Source citation and historical-exercise disclosure must be visible somewhere in the deck. Readiness table headers are machine field names with whitespace/case variations allowed, and rows can be reordered by ChangeID.

## R4

Normalize every record from change-register.xlsx and review-evidence.xlsx, and every revision notice EML, into readiness.xlsx. Preserve all original records, including draft, superseded and late evidence. Use the sheet/field schema below with headers in row1 and consecutive records from row2; row order is free. Additional helper columns may be interleaved; required headers uniquely identify fields. Extra sheets/files are allowed. Use native Excel date/time numeric values or dates for RecordedAt and the cutoff, with minute precision, interpreting source ISO timestamps as UTC. Evidence Result uses YES/NO for decision nodes and DONE for actions. No evidence is required for terminal N17.

## R5

Cutoff is 2026-05-20T17:00Z. The adopted revision is the latest APPROVED notice for that change at/before cutoff; otherwise use the register revision. Ignore DRAFT notices and post-cutoff notices without deleting them. Revision labels are exact R1/R2/R3 codes, not a numeric max. Notices have distinct timestamps. For a change at a node/attempt, only APPROVED evidence for its adopted revision at/before cutoff is eligible; latest RecordedAt wins, and ties choose lexically greatest EventID. Draft and late records never supersede eligible approved records.

## R6

Start each change at N01, attempt0. At a decision, eligible YES/NO chooses that branch in the source graph. At an action, eligible DONE follows its unlabelled edge. Missing eligible evidence stops at that node with PENDING_EVIDENCE. Consuming N09 DONE increments attempt before the next node; no other transition increments it. Evidence is revision/attempt specific. N01 NO stops with WAITING_CHANGE instead of repeatedly executing the self-loop. Entering N17 ends immediately with ABANDONED if N12 occurred, otherwise COMPLETE. Do not infer completion from implementation alone.

## R7

For an N02 YES shortcut only, before processing N13 require eligible APPROVED current-revision attempt0 N03 DONE and N05 DONE evidence. If either is absent or latest eligible result is not DONE, stop at N13 with PREAPPROVAL_HOLD. This preserves the contextual testing/documentation obligation. These two checks do not add or redraw edges. Other routes follow the declared graph exercise and do not claim real-world sufficiency.

## R8

Maintain a formula-driven trace of up to24 evaluated nodes per change. Stop rows after the first terminal/hold state. If step24 would otherwise ADVANCE, use LIMIT_REACHED, with blank NextNode and current NextAttempt; retain the evidence/result at that step. Do not loop forever. Readiness CurrentNode/Attempt/Outcome/EventID describes the stopping row. Ready=1 only when stopped at N13 with PENDING_EVIDENCE (the exercise is ready for an implementation receipt); otherwise0. For N17 or a preapproval hold, EventID is blank; for missing evidence it is blank. Formula outputs must update after both published native edits without running scripts. IDs, attempts, counts and graph relations are exact; there are no money/rounding calculations.

## R9

The PPT table mirrors baseline Readiness ChangeID,Revision,CurrentNode,Attempt,Outcome,Ready for all12 changes. PPT is a baseline brief; only the XLSX recalculates during continuation. Do not imply automatic cross-file refresh. Visible citation includes NIST SP800-128 and 2011 or 2019, and disclosure includes historical and exercise.

## R10

Native continuation A changes the designated evidence record EV_C02_APPROVAL1 Status from DRAFT to APPROVED. Continuation B changes notice RV_C04 Status from APPROVED to DRAFT. All other given data stay fixed. Preserve live spreadsheet formulas for adopted revision, selected evidence, trace and Readiness, not static cached outcomes. Extra files are ignored. Do not use macros/external data connections or remote links required for calculation.

## Tables and machine fields

- Register: ChangeID, Description, RegisterRevision
- Notices: NoticeID, ChangeID, Revision, Status, RecordedAt
- Evidence: EventID, ChangeID, Revision, Attempt, NodeID, Result, Status, RecordedAt
- Graph: FromNode, Branch, ToNode
- Trace: ChangeID, Step, NodeID, Attempt, EventID, Result, NextNode, NextAttempt, State
- Readiness: ChangeID, Revision, CurrentNode, Attempt, Outcome, Ready, EventID
- Summary: Metric, Value

Controls has Parameter, Value in row1; B2 is the numeric Excel date/time cutoff and B3=24. Summary rows use exactly these machine keys: CHANGE_COUNT, READY_COUNT, COMPLETE_COUNT, ABANDONED_COUNT, PENDING_COUNT, PREAPPROVAL_HOLD_COUNT, WAITING_COUNT, LIMIT_COUNT.

Trace has one row per visited/evaluated node, keyed by ChangeID and Step. Empty padding rows are allowed. NextNode is blank at a stop; NextAttempt is current attempt except an N09 DONE advance. For COMPLETE, ABANDONED, PREAPPROVAL_HOLD and PENDING_EVIDENCE, EventID and Result are blank. WAITING_CHANGE retains the N01 NO evidence and Result. LIMIT_REACHED retains the last evidence/result but has blank NextNode and current NextAttempt. Native shape IDs and source wording are listed in public-contract.json. The JSON lists schema and rules, not the graph edges or case answers.

Visibility check: required node words must actually render with centres inside their node region, allowing a2pt rendering tolerance. This detects substantial missing/overflow text, not subtle glyph cropping or colour/occlusion. Those remain visual QA; do not hide content.
