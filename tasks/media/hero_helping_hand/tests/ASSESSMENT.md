Independent semantic assessment is required.

A normal automatic rollout collects originals and ends pending; it does not assign
a numeric quality score. Missing or invalid assessment removes any stale reward
and exits 2. Pending/error trials must be excluded from quality averages.

The evaluator exports an isolated packet with assessment.py packet, using pristine
qualified inputs, collected untouched output/, and the actual Harbor trial ID.
Launch a fresh independent GPT-6.1-Sol high context with only that packet. A human
may instead assess, clearly labeled human_manual. Never expose source provenance,
historical scores, other answers, controller objectives or inherited instructions.
Inspect the actual products at intended size and play full films where relevant.
Native edit/save/reopen tests use evidence copies. Preserve viewing limitations.
The frozen five dimensions, their bands and exactly one factual dimension remain
unchanged. Native acceptance is reported separately with no retrospective caps.

The evaluator imports the completed record into a NEW trial-specific trusted tests
directory using assessment.py import-assessment. Both the trusted submission binding
and record belong only in the separate verifier; never collect them from solver
outputs or reuse another trial's tests. Reinvoke the verifier with untouched
/workspace/outputs rehydrated from Harbor artifacts. Only a valid independent
record matching the task, trial, frozen materials and exact output tree writes
reward.txt = sum(original five scores)/15. Attestation is an audit statement by the
trusted evaluator, not cryptographic proof of model identity or independent judgment.

The separate verifier is built from a public pinned Python base with trusted tests
baked in. A bare Python image cannot be declared as a prebuilt verifier: Harbor
expects that image to already contain /tests/test.sh. It has no qualified input
assets, source history or credentials.
Runtime smoke tests and file integrity are technical checks, not semantic scores.
