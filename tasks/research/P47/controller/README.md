P47 v1 integration contract

Formal scheduling belongs to the lead. Do not run Harbor from author calibration.
Use scripts/harbor_job.py and scripts/harbor_entry.py with BudgetCodex and the
current reviewed runtime. Root instruction and configs/execution.json public
rules must appear in actual phase prompts. Both phase instructions also include
the root rules, preventing a bare step path from silently dropping the contract.
Timeout is 5400 Agent seconds, 600 distinct tool execution items across both
phases. The 600th may finish; observed 601 is valid budget failure. Missing raw
telemetry is infrastructure-invalid. Outer 7200 watchdog adds no Agent budget.

The image copies environment/public only. Future payload, solution and tests are
absent from the clean image. Harbor uploads steps/revision/workdir only after the
readable initial business draft is collected. Trusted root executes setup.sh and
then restores research UID 1000. Setup archives the actual out directory, hashes
all bytes, protects it with root ownership, and delivers the exact payload.
Repeated setup verifies identical hashes; it does not recollect the revised out.
Readability is the event trigger: draft_ready, not technical_diagnostic. The
independent verifier still diagnoses initial scientific data errors for review.

Artifacts explicitly collect /work/out, /work/input, /work/inbox and
/work/collected. Separate verifier uses COPY transfer into a fresh no-network
container, not a writable live mount. Official integration must retain original
container IDs, copy manifest, network policy and raw logs. The author no-model
COPY calibration is not that formal evidence.

Run verify_handoff.py on controller-owned draft out and final work copies. It
checks actual host draft bytes against the setup receipt and archived copies,
and delivery against frozen payload bytes. It intentionally leaves strict_pass
null: a matching hash/producer string cannot prove root ownership, chronology,
model budget or independent business approval. No agent-generated receipt is
sufficient. Exact source/task/runtime hashes and reviewed isolation contract
must be registered by the lead before formal sampling; this author cannot edit
configs/execution.json or the shared runner.

Business rubric v1 is public, frozen before model observation, and requires every
applicable 0–3 dimension >=2 with no substantive veto. Review the actual initial
brief (even if wrong), the final brief, atlas and native render, plus controlled
input replay outputs and uncertainty statements. Technical diagnostics are not
full business success. Equivalent formats or column aliases requiring semantic
mapping must be reviewed, not silently scored as scientific failures.
