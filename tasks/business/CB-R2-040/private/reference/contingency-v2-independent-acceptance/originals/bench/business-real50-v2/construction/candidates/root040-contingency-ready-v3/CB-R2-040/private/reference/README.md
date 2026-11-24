# Reference evidence index

The fourteen-stage native author and independent clean-reset outputs are preserved in `../validation/contingency-v2/native-v1.tar.gz`. Inside it, `episodes/CB-R2-040-author/jobs/` and `episodes/CB-R2-040-reset/jobs/` contain per-stage output artifacts, verifier results and trusted native state. `../validation/contingency-v2/archive-bindings.json` binds every archived member. The no-op run is a negative control, not a reference answer.

`../validation/contingency-v2/reference.py` supplies an independently implemented finite-domain calculation alongside `optimizer.py`; their cross-check is `reference-propagation-cross-check.json`. These calculations are distinct from the target-model run. Current model/result acceptance, if present, must bind the corresponding version and raw trace.

Prior nine-stage source/native references are retained in `../validation/equivalence-v5/original-task.tar.gz`; `model040-v11/` is historical nine-stage model evidence. Neither substitutes for fourteen-stage validation. Author controls and scorer replays do not establish a target-model score or twenty-minute duration.
