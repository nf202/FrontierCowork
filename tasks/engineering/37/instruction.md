# Hospital corridor release

Repair hospital corridor traffic and auxiliary-load operations. Done when evacuation, collision, queue, power, thermal evidence, checkpoints, and final memo agree.

Start here: the read-only public task files are in `/task`. Read `/task/README.md`, `task_card.md`, `DELIVERY_CONTRACT.md` and `BROKER_PROTOCOL.md` first. Initialize your editable project with `python3 /task/runtime/run.py init /workspace/project`, and keep outputs under `/workspace`. Official operations are run as `python3 -I /opt/cowork/operator.py OPERATION [--arguments 'JSON']` exactly as BROKER_PROTOCOL.md specifies (`commit`, `advance`, `finalize`, `status`, `verify`). The response is printed as `OPERATOR_RESPONSE …` and saved to `/workspace/.cowork-operator/response.json`.
