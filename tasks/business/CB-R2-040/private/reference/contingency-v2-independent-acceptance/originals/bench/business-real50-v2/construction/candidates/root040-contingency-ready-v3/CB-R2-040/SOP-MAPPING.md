# SOP checklist and current fourteen-stage task

Paths are relative to this task directory. `task.toml` declares all fourteen ordered stages; its stage instructions and verifier paths are authoritative.

| SOP material | Delivered location |
|---|---|
| Request and staged feedback | `instruction.md`, `steps/stage-01/instruction.md` through `steps/stage-14/instruction.md` |
| Real source and context | `source_record.json`, `context_map.md`, `public/`, `provenance/` |
| Software and initial state | `environment/`, each stage's `workdir/setup.sh` |
| Evaluation | each stage's `tests/`; root `tests/` aliases stage 14 |
| Reference execution | each stage's `solution/`; root `solution/` aliases stage 14; `private/reference/README.md` indexes archived native reference outputs |
| Rights | `rights.md`, `provenance/rights/` |
| Reset evidence | `reset_report.json`, `private/validation/contingency-v2/witness-summary.json` |
| Review and byte binding | `review.md`, `private/construction-review.json`, `release_manifest.json`, `EXECUTION-FROZEN.json` |

The current fourteen-stage native author/no-op/clean-reset evidence is in `private/validation/contingency-v2/native-v1.tar.gz`; archive member hashes and locations are recorded in `private/validation/contingency-v2/archive-bindings.json`. Current scorer replays are in the same directory's `controls-ready-evidence.tar.gz` and `controls-final-evidence.tar.gz`. Replays add no fresh resets or model runs. Historical nine-stage validation remains under `private/validation/equivalence-v5/` and `private/validation/before-contingency/`; it does not certify the added five stages.

Private reference and validation files are reviewer/author materials, not solver inputs. Actual access is determined by the environment and independently checked isolation. This mapping records paths only; it does not confer independent acceptance or measured duration.
