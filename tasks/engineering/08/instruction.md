# Precision housing recovery

Repair the editable housing and machining plan. Done when protected geometry, toolpaths, stock, inspection, and both revisions agree and reopen.

Start here:
- Read `/workspace/public/task.md` first; the starter is in `/workspace/public/starter`, including `resource_contract.json`. Its "09" heading is the historical source number of this task. Work from `/workspace`: create revisions in `/workspace/output/r0` and `/workspace/output/r1`, and write `/workspace/output/revision_manifest.json`.
- The task's runtime actions are host callbacks run from this container's shell, using `python3 -I /opt/cowork/operator.py OPERATION [--arguments 'JSON']`:
  - `allocate_blank --arguments '{"stage": "r0"}'` (or `"r1"`) returns a `blank_id`;
  - `run_path --arguments '{"stage": "r0", "blank_id": ...}'` generates physical stock and publishes `output/<stage>/native`;
  - `export_revision` (same two fields) releases the revision;
  - `checkpoint` (no arguments) is the task's `checkpoint_r0`; it publishes `output/bulletin.json` and `output/bulletin_receipt.json`;
  - `status` (no arguments).
- The response is printed as `OPERATOR_RESPONSE …` and saved to `/workspace/.cowork-operator/response.json` (for example, `result.payload.blank_id`). Read it before the next step. Budgets: two stock blanks and three paired path runs; charged failures count.
