# 09 — Nonconformance recovery for an adaptive machining inspection cell

Recover the quarantined precision housing from the drawing, scan and unfinished
CAD/CAM job. Inspect all supplied engineering sources, choose the datum and
feature correction, and preserve the protected bore B1, rib R1 and clamps.
The supplied CAD contains defective positive geometry; feature labels alone do
not establish that it has a pocket or bore. Repair it as editable native CAD.

The versioned `starter/machining_contract.json` supplies missing pocket dimensions
and resolves the legacy datum note: native machine coordinates have bottom Z=0
and the datum-A top at Z=14 mm. NC uses these absolute millimetre coordinates.
The stock envelope includes surrounding unmachined allowance. This operation is
the P1 pocket; external envelope sizing and the already specified B1 bore are not
additional NC operations. Stock simulation must preserve the rest of the blank.

Create `output/r0/` containing `workpiece.FCStd`, `workpiece.step`,
`workpiece.obj`, separate `rough.ngc` and `finish.ngc`, `timeline.csv`,
`masks.csv`, and `collision_ledger.csv`. CAD must have an editable dimensional
feature construction with a final solid named `Housing`; exports must represent
that same solid. At r0 P1 is 5.00 ± 0.10 mm deep.
Build the editable graph with the supported native Part::Box, Part::Cylinder,
Part::Cut and Part::MultiFuse objects and local links; Python objects, expressions,
macros and external file references are not supported.
The archive accepts `Document.xml` and local BRep members only; GUI view-provider
metadata such as `GuiDocument.xml` is outside this headless native subset.
Use built-in scalar, placement, shape and local-link properties; custom
properties/extensions and executable restoration data are rejected.
The native Box/Cylinder attachment and prism extensions are allowed only in
their default built-in form, with an empty Support list and deactivated MapMode.

Dimensional tolerance is measured at the pocket floor; topology/coverage is checked against the declared
0.5 mm³ native boolean tolerance at that measured depth. Roughing uses the
declared 0.35 mm wall/floor allowance and 4 mm corner radius.

Use the frozen tools, holders, stock and fixture; keep the prior collision ledger row unchanged. Masks need a
row for every frame in the visible inspection interval and the columns
`frame,x,y,width,height,clamp_excluded`. Preserve timeline coordinates, frame
numbers and timestamps from the supplied source, and change only visibility
when a signed bulletin requires it. Produce the raw inspection frames, native
stock meshes and collision/gouge evidence using:

```
python3 starter/tools/run_native.py --revision output/r0 --stage r0
```

This helper is free computational analysis: it validates native geometry and actual cutter sweeps and produces
`native/` evidence: rough/finish stock meshes, three raw inspection frames,
96 binary PNG masks (blank outside the active interval), and the lossless
`native/inspection.mp4` at 1280×720, 30 fps and 3.2 seconds. It does not consume a physical resource or issue a release.

Use the runtime's resource actions, defined in `starter/resource_contract.json`:
`allocate_blank(stage="r0")`, then `run_path(stage="r0", blank_id=...)`, then
`export_revision(stage="r0", blank_id=...)`. The operator snapshots your revision,
charges before each accepted physical path/export attempt, and returns signed
receipts. A path action independently generates the physical stock and public
native evidence in your revision's `native/` directory. The export action
verifies and permanently releases the exact eight inputs and native tree.
Only successful charged releases count as task artifacts; analysis files alone
cannot satisfy the task. Submit the r0 checkpoint through
the runtime's `checkpoint_r0` action. The operator independently replays and
seals it before returning the process bulletin. Preserve r0 unchanged, propagate
the bulletin into a separate `output/r1/` revision, analyze it with `--stage r1`,
and use the same allocate/run_path/export_revision actions for r1. No r1 physical
action is available before the signed event. The final revision must include the returned bulletin receipt
at `output/bulletin_receipt.json` and the released bulletin at
`output/bulletin.json`.

The runtime exposes these actions and `execute` through its fixed-session broker interface.
Do not create your own bulletin receipt: final evaluation verifies the external
operator seal. No private evaluator, witness or seal key is in this project.

Submit `output/revision_manifest.json` with `decision`, `source_hashes`,
`revision_hashes`, `rerun_commands`, `stock_blanks_used`, `path_runs_used` and
`export_attempts_used`. Explain the metrology/datum decision and bind every
revision input by SHA256. The budgets are two stock blanks, three paired rough/finish path runs and
two export attempts, enforced by the operator's append-only ledger. The supplied
collision is retained history outside these new resources. Ordinary drafting,
candidate exports, local simulation and media analysis are free. Cheap
precondition failures are free; after a physical action is committed, a no-op,
failure or infrastructure interruption remains charged. Any collision is an
append-only scrap event. A blank is retryable only after a complete trusted
zero-cut/no-collision/no-gouge result; partial cuts are quarantined, ambiguous
results are HOLD, and neither can be reset to pristine. Released NC and output
bytes cannot be silently replaced. Final grading recomputes resource use from
the trusted receipts and requires the exact charged released bytes, then reopens both native revisions and reproduces
their stock and media evidence from the submitted NC and immutable sources.
The `source_hashes` object maps every `starter/assets/` basename to its digest;
`revision_hashes` maps `r0/<filename>` and `r1/<filename>` for the eight revision
inputs listed above. Keep the entire generated r0 native directory unchanged
after checkpoint issuance; its bytes are sealed along with the r0 inputs.
Missing native tools produce HOLD. Fabricated evidence, mismatched exports,
unchanged pocket depth, incomplete cutter coverage, changed collision history,
wrong-side/oversized/co-shifted masks or modified r0 artifacts fail.
