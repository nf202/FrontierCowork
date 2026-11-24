# Source authority and receiver convention

All records and native geometry in this exercise are independently constructed. They describe a 48 m support-axis bridge with three spans and a 6 m wide, 0.8 m thick level deck. Native CAD values are millimetres, while all source-table coordinates are metres.

Retain the plan geometry: the deck extends 0.7 m beyond each end support axis (49.4 m total); each support footprint is 1.4 m along the bridge by 2.4 m across it, centred on its station. The protected crossing prism spans local stations 20–28 m and offsets -10 to +10 m, with 2 m vertical height. Its plan orientation follows the accepted bridge frame.

`approved_controls.csv` is the signed survey adjustment accepted 2026-10-08. Its ACCEPTED rows govern the rigid transform between the local bridge frame and the site frame. No scale change is permitted. CP-D moved after the survey and is rejected; averaging it into a fit is not an approved adjustment. Local/site Z axes remain parallel and positive upward.

`accepted_support_observations.csv` is the accepted support identity schedule. Asset identity follows physical station and its observed footprint centre, not an imported row number or display label. The foot levels are the accepted survey heights. Keep these foot levels fixed when correcting the deck datum.

`release_contract.json` is the approved handover contract. The running surface must be within its stated uncertainty range, and the bridge underside must meet the specified clearance. The rectangular crossing envelope's top is the clearance datum. The protected geometry and accepted observations agree. The receiver requires flat, level support seats touching the deck underside. All four supports must remain live native dependents of the deck's vertical position, so a later deck datum change updates the seats without moving the surveyed feet.

`provisional_import.csv` was generated later by the migration tool but is UNAPPROVED/SUPERSEDED. A later timestamp does not override signed status. Its frame and deck level must not be treated as survey evidence.

The receiver consumes site/world coordinates. Applying a local object's Placement without its parent assembly placement is an export defect. STEP and CSV must describe the same geometry as the saved native project. Preserve stable `AssetId` properties; display labels may vary. Support `SurveyId` values must refer to the accepted observation at that physical station.

For reproducible acceptance, positional agreement with accepted observations is ±5 mm horizontally and ±2 mm vertically. Receiver output rounding must reproduce the saved geometry to 0.01 mm (1e-5 m); at least six decimal places in metres is convenient. Engineering uncertainty is handled in the source contract, not by weakening export consistency.
