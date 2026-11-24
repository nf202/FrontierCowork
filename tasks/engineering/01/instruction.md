# Edge controller ECO

Complete the power, timing, routing, and cooling ECO. Done when latest limits pass and chip, simulation, package, and release files agree and rerun.

Start here:
- `/workspace` starts as a copy of the public export. Read `/workspace/DELIVERY.md` first, then `task_card.md` and `source_trace.md`; the inputs are in `/workspace/starter`. In those documents, `/work` means `/workspace`, and the read-only `/task` export has the same files as this copy. The "broker actions" are the operator operations below.
- Write work and deliverables under `/workspace/output` (`submission/{rtl,spice,cad}`, `revision.json`, and the stage runs under `runs/`), as DELIVERY.md specifies.
- Official stage operations are host callbacks run from this container's shell: `python3 -I /opt/cowork/operator.py run --arguments '{"stage": "pnr"}'` (or `"spice"` / `"cad"`) runs a native stage on the current submission; `bulletin` issues the delayed ECO; `release` records the immutable release candidate; `evaluate` reports the current goal status; `status` lists attempts. Only `run` takes an argument. The response is printed as `OPERATOR_RESPONSE …` and saved to `/workspace/.cowork-operator/response.json`; read it and `output/runs/<stage>-NNN/` before the next step. Budgets: at most 8 PNR, 4 SPICE and 8 CAD attempts, including failed ones.
