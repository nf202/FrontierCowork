# SQLAlchemy migration and transaction design

The broken `legacy.py` depends on `Engine.execute`, raw positional SQL strings,
and implicit autocommit. Those patterns were deprecated in SQLAlchemy 1.4 and
removed or rejected in 2.0. It also rebuilds data from CSV and has no durable
batch identity, rollback policy, retraction model, or preservation behavior.

The replacement uses `create_engine(..., future=True)`, `text()` with named
parameters, explicit `engine.begin()` transaction scopes, result mappings, and
explicit engine disposal. These are common to 1.4.54 and 2.0.36.

Initialization copies `input/project/catalog.sqlite` only if the destination
database is absent. Idempotent DDL then adds:

- `schema_migrations`, the schema version record;
- `successful_batches`, the durable exactly-once business ledger;
- `event_retractions`, which excludes withdrawn events without deleting rows
  that might be targets of retained or future research notes.

The original `events`, `research_notes`, and `project_metadata` tables are not
recreated. In particular, migrations never replace protected rows or later
researcher annotations.

Within `apply`, a duplicate successful `batch_id` returns without business
changes. Otherwise all operations and the success-ledger insert share one
transaction. IDs conflicting within one batch are rejected. Magnitude and
depth must be numeric and finite; depth must also be non-negative. Validation
as operations are reached means the invalid second operation in `invalid-02`
causes SQLAlchemy to roll back the earlier legal upsert as well. Rejected
attempts stay outside the success ledger. `transaction_log.json` deliberately
records attempts separately and states this distinction.

Exports query committed active events only and derive quarter from the stored
UTC source time. They do not consult the CSV or `batches.json`. All four 2023
quarters are emitted, with zero count and null statistics for an empty quarter.
Mean magnitude is arithmetic mean; median depth uses the ordinary midpoint for
an even-sized group.

The office updater replaces only the Source/Summary analysis regions and live
chart data. It preserves the Notes and Protected sheets, named range,
`RetainedStamp`, Word limitation/bookmark/comment, and unrelated package parts.
Workbook count and mean cells contain live Calc formulas; median is refreshed
from Source by the script. The Word chart remains one editable count series and
its cache and embedded workbook are updated with the same four quarters.
