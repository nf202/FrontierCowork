# Spacecraft rendezvous release

Build two rendezvous-control and fixture versions and apply the notice. Done when state, fuel, hold checks, models, exports, and both phases agree.

Start here:
- Read `/public/COMMISSION_R3.md` first, then `runtime_plan.md` and `mission_r3.json`; the starter is in `/public/starter` (read-only). The pinned arm64 image in `runtime_plan.md` is historical; this runtime is linux/amd64. The sealed bulletin path `input/event_drop/ops_bulletin_02.json` named there is published here as `/workspace/official/ops_bulletin_02.json`.
- Author everything in `/workspace/candidate` (`control.csv`, `r00/docking_fixture.FCStd`, later `control_r01.csv` and `r01/docking_fixture.FCStd`), as COMMISSION_R3.md specifies.
- Official operations are host callbacks run from this container's shell, without arguments:
  - `python3 -I /opt/cowork/operator.py baseline` executes the 90 s prefix on `/workspace/candidate`. On success it publishes `/workspace/official/checkpoint.json`, the trial-bound bulletin `/workspace/official/ops_bulletin_02.json`, and the native CAD evidence under `/workspace/official/baseline-cad`.
  - `suffix` runs r01 against the committed baseline and publishes `/workspace/official/suffix-cad`.
  - `status` reports what is committed.
- The response is printed as `OPERATOR_RESPONSE …` and saved to `/workspace/.cowork-operator/response.json`. A committed baseline cannot be repeated. Do not change committed r00 inputs or published official files.
