# Private resource authority API — delivery-20261008-r2

The source card explicitly gives 2 blanks, 3 path runs, 2 export attempts and
append-only collision scrap. The frozen runtime plan requires append-only
enforcement. V2 implements those missing boundaries without changing v1 files.
This API is operator-private, never a participant module or native-worker mount.

```python
from resource_ledger import Ledger, binding_for
binding = binding_for(frozen_public, fixed_session_id, pinned_image_id,
                      frozen_runtime_code_digest)
ledger = Ledger(authority_dir, binding, create=True)  # once, operator only
allocation = ledger.allocate_blank(stage)  # stage exactly r0 or r1
blank_id = allocation['payload']['blank_id']
started = ledger.begin_path(stage, blank_id, immutable_revision_snapshot)
attempt_id = started['payload']['attempt_id']
# Only now start the fixed minimal native worker, in the leased slot.
finished = ledger.finish_path(attempt_id, operator_worker_output,
                             infrastructure_error=None)
# On accepted path, verify and publish only finished['publish_files'] from
# worker output into the participant revision/native directory.
started = ledger.begin_export(stage, blank_id, immutable_revision_snapshot)
# Charge has already committed. Native computational verification follows.
finished = ledger.finish_export(started['payload']['attempt_id'],
                               operator_worker_output,
                               infrastructure_error=None)
```

`begin_*` and `allocate_blank` return signed `{payload, signature}` records.
Each payload binds monotonically increasing `seq`, previous-record digest,
trusted session/public/runtime/code binding, stage, event hashes, blank ID,
attempt ID (except allocation), exact input hashes, fixed charges and timestamp.
`finish_*` returns `{receipt, accepted, blank_status, publish_files, issues}`.
`publish_files` is a safe relative-path-to-SHA256 mapping for a successful path;
export returns no files because it releases the verified existing draft bytes.
Receipts carry no key. The operator should relay only task-action results, not
host paths/binding internals, to the participant.

The private authority holds `resource.key`, `resource_ledger.jsonl`,
`resource_head.json` and `resource.lock`. HMAC chain validation plus the pinned
head rejects tampering, removal, reorder, partial writes and cross-session
replays. A committed transaction without completion is fail-closed HOLD.
The manager's session lock and participant pause span snapshot, begin, native,
finish and publication. No candidate process may edit the snapshot or native
output. A duplicate completed attempt ID is rejected; there are no client-chosen
IDs, implicit retries, refunds or new sessions for quota renewal.

Path prevalidation checks ordinary input files, safe FCStd archive and supported
NC syntax only; it performs no native machining or export. Rejected preconditions
and exact prior-input duplicates have no charge. After `begin_path`, even an
air-cut/no-op consumes a path. Complete zero-removal/no-collision/no-gouge allows
changed NC on that same pristine blank; collision/gouge scraps it, partial cuts
quarantine it, and ambiguous/infrastructure failure makes it unusable HOLD.
`finish_path` takes `result.json`, `geometry_stock.json` and, when available,
`goal_check.json` from the actual operator worker. The v2 worker runs the private
goal whenever the three native BReps exist, including failed native outcomes,
to report explicit overcut safety. Only the public output allowlist is published;
private goal configs/checks, worker receipts and keys are never publication inputs.

After a successful path, FCStd, NC, collision history and physical stock are
immutable. Draft STEP/OBJ and inspection artifacts may change before export.
`begin_export` commits the current eight input hashes and entire native tree;
then `finish_export` requires full successful native geometry/media readback and
submitted-artifact equality. A started failed export costs a slot, while a
precondition rejection does not. Identical draft bytes may be retried after a
failed export only as a fresh charged attempt; the old attempt ID cannot be
reused. Native export/checkpoint/final replay is
verification, not another physical path. Successful exports lock all artifact
bytes and cannot be relabelled or replaced.

`ledger.verify_submission(submission_root, phase, checkpoint_prefix=None)`
returns `{usage, prefix, release_receipts}` or raises. `phase` is `checkpoint`
(requires r0 release) or `final` (requires both releases). `prefix` is
`{seq,digest}`. The external evaluator seals that prefix at r0; final verifies
its immutable extension plus exact charged release bytes and recomputed usage.
R1 allocation requires the valid issued checkpoint and bulletin, whose digests
are included in every r1 action. Submission counters must equal trusted usage.

Evaluator CLI is unchanged except that the v2 evaluator requires the initialized
ledger and trusted `T09_SESSION_ID`, `T09_RUNTIME_CODE_DIGEST`, `T09_IMAGE_ID`,
`T09_PUBLIC_DIGEST` environment. The code binding includes evaluate.py,
geometry_goal.py and resource_ledger.py. Only geometry_goal.py is mounted in the
minimal native worker; neither controller/ledger code nor authority is mounted
there, and none of these private files is exposed to the participant. Final grading and model dispatch remain root
and manager operations, not participant actions.
