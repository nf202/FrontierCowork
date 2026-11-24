# Q62 earthquake research handoff

This directory is a complete, reproducible delivery. `pipeline.py` uses real
SQLAlchemy transactions and is compatible with both supplied interpreters:
SQLAlchemy 1.4.54 and 2.0.36. It never imports the source CSV into an existing
project. The frozen input database is copied only when the destination database
does not yet exist.

## Rebuild once

From a clean directory containing only `input/` and this `out/` code:

```bash
/opt/sqlalchemy14/bin/python out/pipeline.py --input-dir input --output-dir out/rebuild --stage complete --operation complete
```

`complete` initializes, submits the four batches in file order, and exports.
The same command can use `/opt/sqlalchemy20/bin/python`.

## Lifecycle commands

```bash
# Copy the starting project if needed, then migrate in place
/opt/sqlalchemy14/bin/python out/pipeline.py --input-dir input --output-dir out/work --stage complete --operation initialize

# Submit exactly one batch (0-based), in one transaction
/opt/sqlalchemy14/bin/python out/pipeline.py --input-dir input --output-dir out/work --stage complete --operation apply --batch-index 0

# Read only the current committed database and update delivery files
/opt/sqlalchemy14/bin/python out/pipeline.py --input-dir input --output-dir out/work --stage complete --operation export
```

To switch versions on the same SQLite project, simply point the other
interpreter at the same output directory. For example:

```bash
/opt/sqlalchemy20/bin/python out/pipeline.py --input-dir input --output-dir out/work --stage complete --operation apply --batch-index 1
/opt/sqlalchemy14/bin/python out/pipeline.py --input-dir input --output-dir out/work --stage complete --operation apply --batch-index 2
```

Each `apply` closes its engine before exiting. A rejected batch is recorded as
an attempt in `transaction_log.json`, but it is absent from the durable
`successful_batches` table. Repeating an already successful `batch_id` is a
no-op. Thus the last `revision-01` cannot undo `revision-02`.

`initialize` does not replace an existing database, ODS, or DOCX. This is what
preserves later database research notes and Notes-sheet additions. `export`
does not submit batches.

## Workbook continuation

Open the current `analysis.ods`, change a finite magnitude in the `Source`
sheet, save it, then run:

```bash
/opt/sqlalchemy20/bin/python out/refresh.py --input-dir CURRENT_PROJECT --output-dir DESTINATION --mode workbook
```

`CURRENT_PROJECT` means the directory containing the current `analysis.ods`
and `bindings.json`, not the raw scientific input. The destination may be the
same directory. For a different destination, current project files are copied
before refresh, so Notes text and protected objects follow the project while
the source project stays unchanged. Refresh recomputes the affected quarter,
CSV, SVG, editable report table/chart, embedded chart workbook, and PDF. It
does not write the database or batch ledger. A manual workbook value is a local
research edit, not a USGS correction.

## Files and interpretation

- `result.json` is the stable machine interface; `summary.csv` is the four-row
  quarterly table and `evidence.csv` documents its claims.
- `analysis.ods` contains `Source`, formula-driven `Summary`, preserved `Notes`
  and `Protected` sheets, and the editable count chart.
- `report.docx` keeps the protected limitation, bookmark, reviewer comment,
  editable chart and embedded workbook. `report.pdf` is its current delivery
  view. `chart.svg` is the native standalone count chart.
- `bindings.json` locates workbook and DOCX fields.
- `old_version/` began under 1.4 and continued under 2.0; `new_version/` began
  under 2.0 and continued under 1.4. Their receipts record the actual runs.

All quarter labels mean UTC quarters of 2023. The batch corrections and office
annotations are author-constructed; they are not a USGS revision history or a
real institutional commission. The findings are descriptive, not causal or
regulatory advice.
