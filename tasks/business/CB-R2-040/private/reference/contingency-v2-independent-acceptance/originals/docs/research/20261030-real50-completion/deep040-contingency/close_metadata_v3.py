"""Correct only two reviewer-facing indexes; preserve all execution bytes."""
from pathlib import Path
import hashlib
import json
import shutil

H = Path(__file__).resolve().parent
R = H.parents[3]
B = R / 'bench/business-real50-v2/construction/candidates'
S = B / 'root040-contingency-ready-v2/CB-R2-040'
T = B / 'root040-contingency-ready-v3/CB-R2-040'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text())
assert not T.exists()
original = read(S / 'release_manifest.json')
for name, digest in original['sha256'].items():
    assert sha(S / name) == digest, name
shutil.copytree(S, T, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
(T / 'SOP-MAPPING.md').write_text('''# SOP checklist and current fourteen-stage task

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
''')
(T / 'private/reference/README.md').write_text('''# Reference evidence index

The fourteen-stage native author and independent clean-reset outputs are preserved in `../validation/contingency-v2/native-v1.tar.gz`. Inside it, `episodes/CB-R2-040-author/jobs/` and `episodes/CB-R2-040-reset/jobs/` contain per-stage output artifacts, verifier results and trusted native state. `../validation/contingency-v2/archive-bindings.json` binds every archived member. The no-op run is a negative control, not a reference answer.

`../validation/contingency-v2/reference.py` supplies an independently implemented finite-domain calculation alongside `optimizer.py`; their cross-check is `reference-propagation-cross-check.json`. These calculations are distinct from the target-model run. Current model/result acceptance, if present, must bind the corresponding version and raw trace.

Prior nine-stage source/native references are retained in `../validation/equivalence-v5/original-task.tar.gz`; `model040-v11/` is historical nine-stage model evidence. Neither substitutes for fourteen-stage validation. Author controls and scorer replays do not establish a target-model score or twenty-minute duration.
''')
files = {str(p.relative_to(T)): sha(p) for p in T.rglob('*')
         if p.is_file() and p.name != 'release_manifest.json' and '__pycache__' not in p.parts}
# Preserve nested historical manifests in the root inventory as well.
for name in original['sha256']:
    if name not in files:
        files[name] = sha(T / name)
changed = {n for n in files if files[n] != original['sha256'].get(n)}
assert changed == {'SOP-MAPPING.md', 'private/reference/README.md'}
execution = read(S / 'EXECUTION-FROZEN.json')['files']
assert all(sha(T / name) == digest for name, digest in execution.items())
manifest = dict(original, version='contingency-ready-v3-metadata', sha256=files)
(T / 'release_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
receipt = {'candidate': str(T.relative_to(R)), 'manifest_sha256': sha(T / 'release_manifest.json'),
           'previous_candidate': str(S.relative_to(R)), 'previous_manifest_sha256': sha(S / 'release_manifest.json'),
           'changed_paths': sorted(changed), 'execution_files_unchanged': len(execution),
           'independent_review': 'required', 'model_calls': 0, 'new_resets': 0}
(H / 'READY-FOR-INDEPENDENT-REVIEW-v3.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt))
