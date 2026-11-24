# Display 14 · fresh Harbor repair (2026-10-29)

Current entry is `task.toml` with `environment/bridge.json`, not the historical
adopted-only wrapper described below. Fresh episodes use original `evaluate.py`
for a genuine native checkpoint and fresh private HMAC/event; the unchanged
`evaluate_manifest_r3.py` accepts only the resulting complete final release.
The original `runtime/native_worker.py` independently reopens native CAD,
consumes actual rough/finish NC and stock, checks interfaces/rendered products,
and decodes the protected 360-frame prefix plus full 900-frame inspection.
Native checker sidecars receive no authority key or witness generator.

1. Source: explicitly authored synthetic revision with preserved survey/stock
   context, not measured engineering data. See `public/source_attribution.json`.
2. Construction/validation: frozen original source SHA closure is in
   `SOURCE_PROVENANCE.json`. Only transport and fresh episode orchestration were
   repaired. No scientific target, threshold or physical model was relaxed.
3. Difficulty/model results: Luna/Astra blind runs, aggregate rates and the
   Astra ≤70% condition are **pending**. Author oracle/nop are runtime controls,
   not model results. No old grade or adopted candidate establishes a new pass.
4. Features: native editable multi-product CAD/CAM; spatial drawing/datum
   interpretation; multimodal moving video/masks; authenticated long-horizon
   checkpoint and immutable-prefix/event-driven suffix. Batch proportions remain
   the responsibility of the release-level coverage manifest.
5. Format/environment: Harbor schema1.4, participant `/workspace`, whole-workspace
   artifact binding and separate verifier. Import the actor image
   `cowork-repaired-14:20261029-r3` and original backend configID
   `sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8`.
   Actor and native worker each use 1 CPU/1 GiB, no network; no Docker socket is
   exposed. The exact actor ID is frozen in `SOURCE_PROVENANCE.json`.
6. Rights: no paid application is introduced. FreeCAD, OpenCAMLib and FFmpeg
   retain the original image/software licenses. Procedural media and numeric
   contracts are newly authored; existing rights/source records are retained.
   Formal release permission is not inferred from a working container.
7. Scope: this directory repairs display14 only; no other task is changed.
8. Evidence/lesson: oracle constructs native CAD, CAM and media anew, then
   consumes an actually accepted checkpoint event. Runtime controls and negative
   reports are stored outside the frozen task in
   `repair_extensions/reconstruct_five/checks14`. An adopted-ended-session
   validator is not a resettable Harbor task; fresh authority must be explicit.

The following is retained historical documentation only. Its old session,
candidate, private key and result are NOT inputs to this new runtime.

## Historical adopted-only wrapper

This entry is restricted to already ended adopted session
`c932f5a81ee3496cb35638fb8aa57a76`. Its mode is
`adopted-ended-trial-validation`; `new_trial_allowed=false`. It cannot create a
participant, checkpoint, new trial, or replacement authority. Historical model
results remain unchanged.

## Read-only check

From this `harbor` directory:

```sh
python3 -B selected_runner.py --check --config adopted_session_config.json
```

This verifies the selected source hashes and real CLI imports, then reads the
original packaged authority under sibling `operator_private/`, original frozen
public inputs under `source/`, and the exact sealed adopted candidate under
`evidence/`. Config paths resolve relative to the config file's parent,
independently of the working directory. The check verifies the original HMAC
without emitting key/signature bytes or issuing a signature, complete original
T16 binding, unchanged baseline hashes, receipt/event bytes, and all candidate
paths, types, sizes, link counts and hashes against the hash-pinned historical
inventory. It does not invoke Docker/native CAD or score a model.

The fixed candidate is
`../evidence/engineering_lab/_repairs/group09_16_delivery_20261008/task16/r2/runtime/sessions/c932f5a81ee3496cb35638fb8aa57a76/operator/final-acd0d02c811846978604d8eb8ad684e4/submission`.
No `--submission` argument is needed. If supplied, it must resolve to that exact
location. Different session/runtime bindings, candidate bytes or locations,
new-trial modes, and the illustrative `operator_config.example.json` are rejected.
`adopted_session_config.json` is the only supported configuration semantics.

Running the entry without `--check` or `--run` displays help and starts nothing.
The source-only check `python3 -B selected_runner.py --check` remains available.
`VALIDATION.json` records packaging checks; `selected_runtime.json` records the
entry commands and limits.

## Explicit archived native revalidation

When the operator has the original runtime available, this explicit command
revalidates only the archived ended trial:

```sh
python3 -B selected_runner.py --run --config adopted_session_config.json \
  --output-dir /operator-owned/fresh-task14-verifier-output
```

The equivalent shell entry is `sh tests/test.sh --run --config
adopted_session_config.json --output-dir FRESH_OUTPUT`. `T14_CONFIG_JSON`,
`T14_SOURCE_ROOT`, `T14_OUTPUT_DIR`, `T14_SUBMISSION_DIR`, and `T14_PYTHON` supply
the corresponding defaults. The submission override remains restricted to the
same adopted candidate.

After all read-only checks pass, `--run` calls unchanged selected
`operator/evaluate_manifest_r3.py` (SHA256
`246718edfa0604305a60f20608779d0b15f51d67674805e8275178eaa75b0920`) with
`--public --submission --output --seal-dir --phase final --replay-command-json`.
The worker argv invokes the unchanged `runtime/native_worker.py --public
{public} --submission {submission} --out {out} --phase {phase} --event {event}`.
No alternate scorer is used. `reward.txt` reflects this actual evaluator's
`goal` and empty issue list; process exit 0 alone does not prove success.
The adapter records `model_scored=false`: this is archived trial revalidation.
Missing configuration/runtime infrastructure exits 125 without a reward, and
existing result files require a fresh output directory.

## Runtime and packaging boundary

The native worker requires original locally installed ARM64 image
`sha256:b7557a4d1d3a58e0a9d36b456814b56e7f1219d527dff90b638ef28f825c5db8`
and uses `--pull=never`, UID/GID 65534, no network, read-only root, no
capabilities, no new privileges, one CPU, one GiB RAM and 256 PIDs. The image
provides FreeCAD/Part, OpenCAMLib, NumPy, FFmpeg and ffprobe. The host evaluator
never opens candidate CAD. The native worker receives only declared checker,
reference, public, candidate, event and output mounts; the original authority
key stays in `operator_private` on the operator side.

Shared native dependency `../../runtime/native_mount_guard.py` and the full
source hierarchy are retained. Original broker sources describe how the ended
trial's authenticated checkpoint, source freeze, locking, pause/snapshot and
event delivery worked; this entry does not expose those operations for new
trials. Its final-only selected correction cannot issue/re-sign checkpoints.

`task.toml`, `tests/test.sh` and `environment/Dockerfile` describe the adapter
and original public environment. `python3 -B prepare_environment.py` stages only
unchanged public input and `instruction.md`; no operator authority/evidence is
copied into the participant build context. The Dockerfile's local parent tag
must identify the exact original image above. Image layers are not exported.

`harbor_runtime_verified=false` and `hard_model_tool_confinement=false` remain
accurate. Static source/authentication checks establish archived byte identity;
they do not establish a new native replay, end-to-end Harbor run, or a new model
trial. No Docker/native/model execution occurs in packaging validation.
