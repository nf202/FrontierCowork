# Bridge corridor: repair the survey handover

You maintain a bridge CAD-to-asset-register handover after a survey import migration. Repair the inherited FreeCAD project and publish revision `BC28-R2` for the receiver. This is a constructed digital-engineering exercise, not approval for physical construction.

Start with `start/bridge_handover.FCStd`. The bridge geometry is expressed in local millimetres; approved survey records use site metres. Read `source/authority.md`, the source tables and `source/release_contract.json`. Resolve registration, vertical datum and support identity conflicts from those sources. Preserve the approved survey controls and crossing envelope. The legacy export utility is supplied for inspection and can be repaired or replaced.

Use FreeCAD's actual GUI to inspect the inherited assembly and make material native changes to geometry or support mapping. Save an editable model, close it, reopen it, and verify the registered geometry in the GUI. Scripts may assist analysis and export. A finished model created by a script and merely displayed at the end does not meet the GUI requirement. There is no required click count or required algorithm.

Deliver these files in `/workspace/release/`:

- `bridge_handover.FCStd`: editable native assembly, with stable `AssetId` and `SurveyId` data; the four support seats must continue to follow a deck-datum edit.
- `bridge_exchange.step`: the deck and four support solids in the approved site frame, millimetres. Exclude survey markers and the crossing envelope.
- `support_register.csv`: columns `asset_id,survey_id,east_m,north_m,foot_height_m,seat_height_m`; XY is each support footprint centre, heights are the bottom and top of that support in site metres.
- `profile.csv`: columns `station_m,east_m,north_m,running_surface_m,underside_m,clearance_m`; sample every station in the release contract, along the deck centreline from the first to last support. Clearance is underside minus the crossing top level (the same datum diagnostic at every sample).
- `release_report.json`: keys `revision`, `native_sha256`, `step_sha256`, `support_register_sha256`, `profile_sha256`, `support_count`, `minimum_clearance_m`, `running_surface_m`, `decision`. Use `decision: "RELEASE"` only if this handover meets the contract. Hashes refer to the actual submitted files.
- `DECISIONS.md`: concise source precedence, treatment of the rejected control, registration/units explanation, mapping correction and save/reopen verification.

The receiver independently reopens and recomputes native geometry, checks approved control registration and asset mapping, imports STEP, recomputes reports and tests continued native editability by moving the deck datum. A correct CSV cannot substitute for a stale model; a plausible picture cannot substitute for correct site coordinates. Equivalent editable native constructions and exporters are acceptable. Do not modify `source/`; do not remove or move protected survey objects. Keep generated output inside `release/`.

The receiving revision interface changes the object tagged `BC28-DECK` by increasing its local `Placement.Base.z` by 10 mm and recomputing. All support seats must rise 10 mm and the surveyed feet must stay fixed. Keep that interface editable. Standard native spreadsheet/expression or feature dependencies are permitted; embedded Python objects/macros and external document links are outside this offline handover contract.
