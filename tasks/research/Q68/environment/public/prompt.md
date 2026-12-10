# Q68 Spatial Research Index Migration: Candidate Screening and Boundary Relationships Across Two Shapely Versions

You are a research assistant. Fix a research script that joins USGS earthquake points with Natural Earth country polygons, producing consistent spatial candidate audits and country/sea labels under Shapely 1.8.5.post1 and 2.0.6.

## Materials and Analysis Scope

Use the 50m Admin-0 map and real 2023 earthquake points for coarse-scale geometric attribution research only, not sovereignty/earthquake damage conclusions. Longitude/latitude are EPSG:4326; normalize lon to [-180,180) and keep lat; STRtree returns only bounding-box candidates, and boundary points must ultimately be judged with covers. When multiple countries cover a point, return the full set sorted by ADM0_A3 and mark it ambiguous, rather than arbitrarily choosing the first; with no coverage mark it unassigned, and do not call it "no earthquakes". Do not compute areas on the longitude/latitude plane.

Use only the frozen materials in input. Keep the agencies' real data separate from this task's constructed commission; do not describe simulated review messages as opinions of the source agencies.

## Workflow

1. Reproduce the old script's differences in STRtree return types across the two versions, recording the versions and candidate behavior.
2. Complete dual-version execution of the same pipeline.py, fixing the index/geometry object mapping and preserving the event ID→polygon code relationship.
3. Run the same interface tests on interior, boundary, sea, and multiple-coverage control points, and deliver a map and a limitations note.

## Deliverables

All deliverables go in out/: pipeline.py, old_version/assignments.csv, new_version/assignments.csv, candidate_audit.csv, map.svg, report.docx, evidence.csv, migration.md.
Keep recomputable scripts and README run commands; evidence.csv contains at least claim_id,claim,source_ref,locator,extracted_value,unit,time,fact_or_inference. Separate facts, calculations, inferences, and limitations.

## Acceptance Boundaries

- Both STRtree versions are actually invoked, guaranteed by the runner's version probe and isolated environments; do not completely bypass the target library while claiming compatibility.
- Candidate bbox intersection does not equal actual coverage; the assignment sets agree with an independent geometry.covers recomputation.
- Associate by polygon ID rather than hard-coding geometry object memory addresses; labels remain correct after the inputs are reordered.
- Boundary control points follow the public covers rule, ambiguous sets do not arbitrarily drop items; coarse map and earthquake location errors are disclosed.

Reasonable alternatives: multi-row expansion or a sorted multi-valued JSON column are allowed; map style is unrestricted; boundary control points are explicitly synthetic rather than natural observations.
Second-input test scope: shuffle the order of the polygon and earthquake inputs; add boundary control points derived from polygon vertices and far-sea control points (constructed); the result sets of the two versions must be equivalent.

The report is not judged by text similarity, and undeclared colors, coordinate order, or score notation are not restricted; precision follows the business tolerances above. Budget 2400 seconds/300 tool actions, closed data network; research conclusions are reviewed by experts against an independent rubric.


## Rerunnable Interface (Q68 r1)

Fixed interpreters: Shapely 1.8.5.post1=/opt/shapely18/bin/python; Shapely 2.0.6=/opt/shapely20/bin/python, both including pyshp. The actual map uses input/F18/naturalearth_50m.zip (do not mix in the small-scale version naturalearth.zip), and earthquakes use input/F24/catalog.csv. Research only within this fixed snapshot; the agency materials are real, while the commission and control inputs are constructed.

Deliver pipeline.py and all dependencies, supporting execution of the same file by both interpreters: `PYTHON out/pipeline.py --input-dir DIR --output-dir DIR --stage migrate --prior-dir DIR`. A single invocation generates assignments.csv, candidate_audit.csv, result.json, report.docx, map.svg, and evidence.csv in the specified empty directory; it must not depend on the author's directories, the original session's working directory, or cached numeric answers. Original inputs are read-only.

The assignments table in assignments.csv and result.json contains at least id, longitude, latitude, candidate_count, codes, label_status. result.json takes the form {"tables":{"assignments":[...]}}; longitude is normalized to [-180,180), latitude unchanged. candidate_count is the actual number of STRtree bounding-box candidate polygons, not the number of coverings. codes are all ADM0_A3 codes hit by covers; a JSON array, a |-separated string, or multi-row expansion per event are all allowed; extra columns and row order are not scored. With no coverage, keep the event with an empty set; label_status is assigned/unassigned/ambiguous. Explicitly constructed events keep their source_kind or an equally traceable evidence marker.

candidate_audit.csv has one row per event, fields event_id, candidate_count, final_count, codes, where final_count is the number of distinct covering codes. The DOCX uses a native table summarizing label_status,count; zero counts may be omitted; code sets are compared unordered, coordinate tolerance 1e-8 degrees, counts exactly equal. Chart style is unrestricted; keep an editable SVG vector map; do not treat a longitude/latitude plane map as area/precision evidence. Human scientific and graphic quality are reviewed separately.

The second state reorders the Shapefile geometries and corresponding attributes, reorders earthquake rows, and may also add 360 to longitudes to test normalization. Constructed controls include source polygon vertices, interior points, far-sea points, and mutually overlapping fictitious regions; if input/constructed_polygons.geojson is provided, add it to the same index using its geometry and properties.ADM0_A3, with its nature explicitly constructed; fictitious codes must not be treated as countries. Control points are placed in a catalog.csv of the same format, with source_kind=constructed. Keep all covering codes; do not arbitrarily choose the first.

Finally, also deliver root result.json, README.md, run_receipts.json, and legacy_diagnostics.json, and keep old_version/assignments.csv and new_version/assignments.csv. The diagnostics record, per old_version/new_version, the exit_code, stdout, stderr, and shapely_version of actually executing the unmodified input/legacy.py. Receipts record versions/commands; the grader independently reruns both versions; self-filled version strings do not substitute for running. You may choose compatible algorithms according to the actual environment, but must actually invoke STRtree queries and the covers relationship.
