# Runtime contract

Pinned local arm64 image sha256:bdd9e1fe46a170173362d262cb2472997781243477e845ce73183c8d57b79088 contains FreeCAD0.20.2, SUMO/netconvert1.15.0 and Python3.11.2. PYTHONPATH=/usr/lib/freecad/lib enables native CAD scripting; no proprietary Civil3D or extra downloads are needed.

The operator launches a fresh authority and worker using launch.py. The worker has /public read-only, /work writable, TASK08_URL=http://authority:8080, oneCPU and1GB RAM. The authority has immutable evaluator/public mounts and a separate private state mount. Native subprocesses run unprivileged in authority-local temporary directories. Only named input files enter those directories. Evaluator outputs are published with worker privileges; authority state is absent from the worker filesystem.

`python3 /public/tools/client.py state` exposes the attempt counters/current live state. baseline and incident commands submit fixed /work/candidate/{branch} paths, consume slots before checking, and record failures. verify triggers full fresh native replay without consuming solver slots. The authority journal/checkpoint/event govern chronology. Restarting the worker does not reset authority budgets; the operator may create a new session for a separate trial. No user-writable reset helper edits authority state.

The geometry command is available before simulations. It submits the three native geometry/profile files from candidate/baseline and consumes one of two design attempts, independently of the four SUMO slots. A successful identical geometry submission is cached by all three file hashes.

The initial native straight alignment and XML namespace mismatches intentionally do not satisfy the goal. The operator's feasibility witness and evaluator code are not mounted into the worker. No model evaluation is included in this delivery.
