# Independent reference and evidence replay

The genuine UCI source is bundled as raw-source.csv with its original SHA256. Original-source licensing and field provenance remain in source_record.json, rights.md and provenance/rights.

Extract private/validation/extension-v3/native-v1.tar.gz into a temporary directory. From the task directory run:

    python3 private/reference/independent-extension-v3/verify_source.py --task-dir . --raw-source private/reference/independent-extension-v3/raw-source.csv --evidence /path/to/extracted-native-v1 --report /path/to/source-review.json

Python requires openpyxl. This source/numerical/native reference does not import the author solution or task scorer. The complete reference result was370598 checks with zero failures. Narrative/source/native review and scorer-v3 review have separate authors and scopes; original signed files and exact path mapping are retained under originals/ and original-path-map.json.

native-v1 records30 real stages (10 author,10 no-op,10 fresh-reset). scorer-v2 and scorer-v3 are regrades of frozen inputs, not new resets. The independent scorer archive contains4 additional actual sealed controls. The base-six-stage archive retains the entire preceding accepted task and its exact manifests. No model-duration or full-task model-success claim follows from these reference runs.
