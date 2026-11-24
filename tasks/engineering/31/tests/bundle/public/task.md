# SF5-38 v2: Pedestrian bridge strengthening and late load clarification

This is a synthetic, fully specified continuation of SF5-38, not the similarly
numbered API or CalculiX task. Act as the engineer updating the supplied bridge.
Read all three drawing views, survey, assumptions, native model and workbook.
Deliver editable FreeCAD and ODS files, STEP, calculations, station/elevation
table, and a source-linked review memo. The supplied starter fails release.

## Work and handoff

1. Reconcile the drawing coordinates and units. Adjust the three interior
   support elevations within the specified survey constraints. Compare at least
   two support alternatives, explaining the selected adjustment.
2. Choose central strengthening plates for the four spans. Run initial analysis
   with the provisional load workbook. Retain this entire `r00` directory.
3. After the first solve, the owner provides an authoritative load clarification.
   Revise the workbook and engineering design, retain r00, and run `r01` with
   `--parent` pointing to r00. Rerun load, geometry when needed, beam calculation,
   CAD/STEP readback, and the station table. Record the affected dependencies.
4. Deliver `submission/r00`, `submission/r01`, `submission/review_memo.md`,
   and `submission/decision_audit.json`.
   Each revision contains `bridge.FCStd`, `bridge.step`, `load_sheet.ods`,
   `beam_results.csv`, `station_table.csv`, and `receipt.json`.

The memo must cite drawing IDs P01/E01/S01, survey_elevations.csv, assumptions,
the workbook, and the eventual clarification. Explain load interpretation,
support alternatives, plate choice/mass, governing span and case, the dependency
invalidation, residual model limitations, and actual tool versions/hashes.
These are concept-design beam checks, not a construction approval.

## Runtime

`python3 runtime/driver.py build --design design.json --out WORK/bridge.FCStd`

`python3 runtime/driver.py solve --model WORK/bridge.FCStd --loads WORK/load_sheet.ods --out submission/r00`

For the second solve add `--event /path/to/issued/clarification.json --parent submission/r00`.
Use an absolute path or a path relative to your current directory. The driver
uses the pinned local Docker image, capped at one CPU and 1 GiB, without network.
Inside an already isolated container running that image, set
`SF538_NATIVE_LOCAL=1` to execute the same native commands directly. No Docker
socket is required inside the participant container. Use its writable
`/submission` directory for work; the supplied `/public` inputs are read-only.
The input model and workbook may be edited using native tools or scripts. The
driver does not select elevations, size plates, or revise load cells for you.
Public source is inspectable. The independent release evaluator is not supplied.

The workbook `Loads` sheet has rows 2/3 = service/strength and columns:
A case; B dead; C crowd; D wind (all kN/m across both girders); E crowd_span
(0=all, otherwise 1..4); F wind_enabled (0/1); G combined load formula
`=B2+C2+D2*F2` (likewise row3). Preserve formulas and native editability.

`design.json` schema: `support_elevations_m`: five numbers;
`plate_thickness_mm`: four numbers. Other dimensions are fixed by the drawings.
All dimensions, limits, load rules, and tolerances are public in assumptions.md.

Preserve the supplied native object contract. Solids are editable `Part::Box`
features: `ProtectedSite`, `Support0` through `Support4`, `Deck1` through
`Deck4`, and `S{span}G{girder}Bottom`, `S{span}G{girder}Web`,
`S{span}G{girder}Top`, with span1..4 and girder1..2. Add or omit
`S{span}G{girder}Plate` according to the selected nonzero/zero thickness.
Retain `BridgeDatum` and its East_m, North_m, Elevation_m properties. Update
member placements/chord lengths when supports move. This amendment workflow
accepts this feature structure only; replacing it with renamed, fused, generic
or PartDesign solids is outside the native artifact contract. Do not add extra
solid objects. The public build helper creates this structure from your choices.

The independent decision audit is JSON with `support_alternatives`: at least
two distinct objects, each with five `elevations_m`, boolean `feasible`, numeric
`total_movement_m`, numeric `max_grade`, and explanatory `rationale`. Include
`selected_elevations_m`, `governing_service_span`, `max_service_deflection_mm`,
`max_stress_MPa`, and `plate_mass_kg` (both girders, all spans). Document
`invalidated`: a list including load_sheet, beam_results, native_readback, step;
`preserved`: a list including survey, source_drawings, material, r00. These data
must agree with the native artifact and engineering calculation. Prose explains
the decisions; JSON makes their numerical claims independently checkable.
Keep the exact stated G2/G3 formula structure (B+C+D*F); ODS namespace syntax,
cell-reference dots/brackets and absolute-reference markers are accepted.
