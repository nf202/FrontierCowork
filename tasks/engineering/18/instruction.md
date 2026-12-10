# Rail-crossing safety upgrade

Upgrade crossing safety and revise traffic protection after the speed notice. Done when occupancy, arrivals, masks, roads, and baseline evidence agree.

Start here:
- Read `/public/task.md` first; it is outside `/workspace`, which starts empty. The inputs (`inputs/`, `design.json`, `tools/run.py`, `runtime_plan.md`) are in `/public` (read-only). Copy `design.json` to `/workspace/output/design.json`, repair it, and keep all work under `/workspace/output`.
- The broker operations in task.md are host callbacks run from this container's shell, without arguments. `python3 -I /opt/cowork/operator.py baseline` runs `/public/tools/run.py baseline --design /workspace/output/design.json --out /workspace/output/run` once and commits the checkpoint. `python3 -I /opt/cowork/operator.py issue_event` (once, after the baseline) publishes `/workspace/output/run/event.json` and `event_receipt.json`. The response is printed as `OPERATOR_RESPONSE …` and saved to `/workspace/.cowork-operator/response.json`.
- After the event, update the design and run the suffix yourself: `/usr/bin/python3 /public/tools/run.py replay --design /workspace/output/design.json --out /workspace/output/run`.
