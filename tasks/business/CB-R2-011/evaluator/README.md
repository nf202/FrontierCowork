# Evaluation entry points

The canonical Harbor entry is `task.toml`. Its ten `steps` use
`steps/stage-01/tests/` through `steps/stage-10/tests/`; this directory maps those
existing evaluators and does not supply a second scoring implementation.

For each stage, Harbor runs the configured backend collection command before
verification. ERPNext's `/runtime/native_snapshot.py` writes
`/trusted-state/after.json` and the stage-specific `/trusted-state/stage-N.json`.
These backend snapshots and the collected `/workspace/output` artifacts are
evaluated in the separate verifier environment declared in `task.toml` and
the stage's `tests/docker-compose.yaml`.

The stage's `tests/test.sh` checks `context.sha256`, then runs `evaluate.py`.
The evaluator checks native ERPNext objects, the editable workbooks and their
recalculation, stage history, human notes, approval conditions, archive
consistency, and absence of unintended financial submissions. Results are
written to `/logs/verifier/evaluation.json` and `/logs/verifier/reward.txt`.
Each stage reward is binary; Harbor aggregates with the declared `mean`
strategy. Detailed failed checks remain in `evaluation.json`.

Author implementations are in `steps/stage-XX/solution/`. Independent reference
and review evidence are mapped by `SOP-MAPPING.md` and `review.md`; historical
runs remain bound to their original versions. This entry-point documentation
does not constitute a new native run, model result, or final feature acceptance.
