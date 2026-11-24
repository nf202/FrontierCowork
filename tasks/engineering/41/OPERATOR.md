# Operator-only execution

Use the fixed ID in IMAGE_LOCK.json. Do not mount this task root into a solver. The image has the complete public contract and generated inputs, a UID 1000 workspace with empty output, and only a root-protected fixed bulletin authority. It contains no solution, verifier, prior artifacts, prior ALE inputs or task-specific image ancestry.

Host lifecycle (replace SESSION and OWNER with the dispatcher-owned unique identifiers; use absolute paths):

```
python3 /ABS/tasks/41/lifecycle.py create --session SESSION --owner OWNER
python3 /ABS/tasks/41/lifecycle.py exec --state /ABS/tasks/41/runs/SESSION/state.json --owner OWNER --command 'ACTOR_SHELL_COMMAND'
python3 /ABS/tasks/41/lifecycle.py seal --state /ABS/tasks/41/runs/SESSION/state.json --owner OWNER
python3 /ABS/tasks/41/lifecycle.py cleanup --state /ABS/tasks/41/runs/SESSION/state.json --owner OWNER
python3 /ABS/tasks/41/lifecycle.py grade --state /ABS/tasks/41/runs/SESSION/state.json --owner OWNER
```

create performs a true fresh reset by creating a new empty container and refusing an existing session directory. It records the full CID, owner labels, immutable image and complete mount-free inspection; a smoke only establishes initial health and never supplies a score. The dispatcher starts the 3,600-second active solve clock only at healthy public-task exposure, not here. Its existing signed monitor governs terminal close. There is no local model invocation or competing watchdog in this package.

exec binds the recorded full CID and owner/session labels, always uses UID 1000 and `/workspace`, and rejects a terminal state. The fixed public baseline checkpoint is `commit-baseline`, invoked through exec by the actor; it reveals only the authored bulletin. At FINAL/deadline, seal first marks QUIESCING, stops the same container with SIGKILL, exports its exact candidate plus root seal, and hashes every file before marking SEALED. No post-FINAL commands or candidate repairs occur. cleanup verifies the exact owned stopped CID before removing it; exported artifacts remain recoverable. grade verifies the export manifest and uses a separate fixed-image root verifier with only read-only tests, seed, sealed candidate and baseline-seal mounts plus its dedicated writable log directory. All grading computations are independent; candidate scripts are never executed by the grader. Missing native infrastructure produces exit 125 without reward; valid rejection yields reward 0; acceptance yields reward 1.

Harbor 0.24.0 / schema 1.4 uses task.toml and tests/test.sh. On this Docker Desktop host, stock Harbor's dynamic egress policy requires unavailable eBPF support. `harbor_networkless:NetworklessDocker` is a task-local fixed-policy adapter; it enforces `network_mode:none` in Compose and checks the actual container. It accepts no public network or allowlist fallback. With this task directory on PYTHONPATH, run the complete Harbor oracle qualification using `harbor run -p /ABS/tasks/41 -a oracle -e harbor_networkless:NetworklessDocker --jobs-dir /ABS/reviews/41/harbor_jobs --job-name UNIQUE --n-concurrent 1 --max-retries 0 --yes`. Oracle is qualification-only, not a blind model result. The dispatcher uses the isolated lifecycle hooks for the fresh Astra actor and never supplies `/solution` or `/tests`.

Budget allowances: setup/build 600 seconds, dormant READY allocation 900 seconds, active solve 3600 seconds, settlement/seal 120 seconds, cleanup 60 seconds, independent grade 900 seconds. A real infrastructure failure is recorded separately from a scientific failure and any authorized rerun gets a new session identity; preserve its prior evidence.

Operator revision r5 (source-only; original r4 image/scientific qualification unchanged): both lifecycle launches explicitly set `--memory 2g --memory-swap 2g` (2 GiB total, no additional swap). The grader now creates a uniquely named container first and records the full CID plus exact image/owner/session/role/invocation labels. Its existing 900-second total allowance includes a 60-second cleanup reserve and a final exit inspection. Every normal, rejection, exception, or timeout path attempts `docker rm --force FULL_CID` after inspecting that identity, then verifies absence. The combined cleanup subprocess timeouts are bounded to 55 seconds. A daemon error or identity mismatch leaves cleanup pending and returns infrastructure exit 125; it never deletes an unverified container. If settlement fails after a reward was written, the reward is preserved as `reward.unsettled.txt`, not accepted as a score. `operator_invocation.json` records the cleanup state and remains authoritative for infrastructure settlement; the underlying verifier detail is retained unchanged.

After an outer interruption or pending cleanup, the dispatcher must run the bounded exact-identity recovery hook before considering the grade settled:

```
python3 /ABS/tasks/41/lifecycle.py grade-cleanup --state /ABS/tasks/41/runs/SESSION/state.json --owner OWNER --grade-dir /ABS/tasks/41/runs/SESSION/GRADE_DIR
```

The recovery hook accepts only a direct grade directory from that exact session and verifies all recorded identity labels and the fixed image. It can resolve the recorded unique creation name to a full CID if the create client was interrupted before recording the CID, but removal is always by a verified full CID. If create completion is unknown and no full CID has ever been observed, one absent-name inspection is not a daemon-completion barrier: cleanup remains pending for later recovery or explicit infrastructure intervention. Pending cleanup is infrastructure-unsettled, never a candidate scientific failure. Recovery-hook exit 0 means cleanup succeeded, not that scientific grading succeeded; an interrupted/unsettled invocation retains return code 125 and quarantines any partial reward.

The existing outer settlement/seal allowance of 120 seconds is appropriate for the tested reference export (approximately 16 MiB candidate, 24 MiB including seals); it is not a guarantee for arbitrary actor-created volumes. The native checkpoint already requires each r0 file to be smaller than 100,000,000 bytes. The public contract has no aggregate export-size or file-count limit. An explicitly recorded dispatcher safety fence (proposed 20,000 files, 2 GiB aggregate, 512 MiB per file) may stop an unsafe export only as an infrastructure-unsettled event with candidate/container retention and no scientific score; it must not silently truncate, delete evidence, or change the scientific acceptance rule.

The fixed checkpoint ABI requires setuid transitions: do not add `no-new-privileges` or drop the default SETUID/SETGID capabilities from this already qualified create command. It does not use `--privileged`, extra capabilities, devices, host networking, Docker socket or host mounts. The actor starts as UID 1000 with no effective capabilities. The task-specific elevated entry is the root-owned mode-4755 `commit-baseline` binary, which clears environment, accepts no arguments, invokes isolated Python at a fixed root-only path, and can only snapshot r0 and publish the fixed bulletin. Standard system utilities and their upstream permissions remain those of the official Python base; see the runtime audit for the actual setuid inventory rather than assuming only one setuid file exists in the OS.

Task-local I/O boundary revision: both `tests/test.sh` and lifecycle grading enter
`tests/infra_envelope.py`. The scientific `verify.py`, public contract, native
model and thresholds retain their original bytes. The envelope promotes actual
OS exceptions from trusted staging, tools, authored inputs and verifier logs,
and actual resource errno/SQLite error codes, to infrastructure exit 125 with
no published reward. Candidate parse/contract failures and candidate EACCES
remain rejections. It does not classify stderr text or blanket RuntimeError /
ValueError as infrastructure. Each invocation retains the original grader's
detail, reward, stdout and stderr under `original-grader/`; the top-level result
binds their hashes and the exact scientific/envelope source bytes. When the log
filesystem itself is unavailable, stdout and exit 125 carry the failure, since
that filesystem may be unable to store a receipt. Real Linux fault experiments
and fresh author/NOP qualification belong to
`repair_extensions/repair41_infra_boundary/`, outside the actor image.
