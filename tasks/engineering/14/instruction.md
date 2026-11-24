# Bridge component release

Model and machine bridge reinforcement parts and mask specified welds. Done when dimensions, interfaces, machining, inspection, and video agree.

Start here:
- Read `/workspace/public/task.md` first; inputs, contracts and tools are in `/workspace/public`. Relative `output/...` paths in task.md mean `/workspace/output/...`. For the render helper, `/public` means `/workspace/public` and `/submission/output` means `/workspace/output`, for example `python3 /workspace/public/tools/render_submission.py --public /workspace/public --submission /workspace/output --out /workspace/output`.
- Official operations are host callbacks run from this container's shell, all without arguments: `python3 -I /opt/cowork/operator.py checkpoint` runs once after P1 and the first 360 inspection frames. It independently verifies r0 and, if accepted, publishes `/workspace/output/checkpoint_receipt.json` and `supplier_event.json`, after which r0 is frozen. `verify` runs the final independent check after the accepted checkpoint, and `status` lists the operations. The response is printed as `OPERATOR_RESPONSE …` and saved to `/workspace/.cowork-operator/response.json`; read it before continuing.
