# Empty sequencer scoring correction

This private grading-only revision corrects one overbroad predicate. The public
contract forbids compositor/sequencer render replacement; an allocated editor
with zero strips cannot replace the scene render. Independent read-only Blender
inspection found exactly that state in both original sealed scenes: use_nodes
false, no compositor graph, editor present, strips empty.

The correction permits no editor or an empty editor. A nonempty sequencer is
still rejected. The original compositor, external-image/cache/library/script,
driver, geometry, material, animation, visibility and render requirements remain
unchanged. The complete original evaluator is byte-identical. This is not a
broader compositor-graph equivalence revision.

Historical root sources, public files, READY, verifier image, original raw result
and candidate are not modified. `REVISION.json` freezes original bindings and
the additive revision files. The old raw 9/11 rejection remains historical.
The same-seal mode reuses only those nine original checks after verifying the
sealed inventory, and actually runs both complete original scene components,
including native rendering and OBJ/pixel freshness comparisons. No model is
started and no candidate byte is repaired.

## Effective future standard entry

Keep the original task and image. In the assembled execution view replace only
`tests/test.sh` with this revision's `tests/test.sh` and copy the manifest's
additional test files at their declared paths. The default Harbor `/tests`
upload then invokes `revision_entry.py`, which runs all original components
through the corrected private checker. Original `tests/entry.py` and embedded
`/private` files remain historical, not the effective entry.

The versioned host `operator/grade_candidate.py` uses the same pinned verifier
image with only its hash-bound `tests` tree mounted readonly at `/tests`.
Its default mode is `full`; `--mode same-seal-scenes` is restricted to the
original receipt and is for this one historical reassessment. The supervisor
retains 2 CPUs, memory=swap=3 GiB, no network, exact ownership labels, bounded
600-second grading and stop-before-removal cleanup. The original root runtime
hooks are not rewritten.
