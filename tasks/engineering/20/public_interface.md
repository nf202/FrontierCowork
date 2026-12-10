# Scoped public interface

The authorized session endpoint accepts JSON operations:

`{"op":"exec","argv":["/usr/bin/python3","-I","-S","/public/launch.py", "--submission","/workspace/submission","--output","/workspace/calibration_r0","--stage","baseline"]}` executes an arbitrary participant command inside this session's unprivileged container. `/public` is immutable; `/workspace` is the permitted persistent write root. `/tmp` is temporary. Use normal shell/editor/Python commands via `exec` to inspect and prepare the submission.

`{"op":"baseline"}` runs the fixed trusted baseline from the current submission into `/workspace/baseline`. The successful response contains only `completed`, the public checkpoint path, and its SHA-256. A failed native operation returns an execution error. The baseline path is append-only; do exploratory runs elsewhere first.

`{"op":"issue"}` verifies the completed baseline and releases `/workspace/inbox/events.json` and `/workspace/inbox/issue_receipt.json`. Its successful response contains only `issued`, public event path and checkpoint SHA-256. It does not evaluate solution quality or return correctness feedback. A later baseline edit invalidates the packet.

The host binds all requests to the issued session ID, exact running container and lifecycle deadline. Calls serialize with issuance, stop and seal. The private implementation path, evaluator, reference and event fixture are not exposed or mounted into the participant container. At FINAL or the deadline the host stops the exact container and collects the immutable candidate plus operator authority for independent grading. The public solve budget is 3600 seconds, including native computation.
