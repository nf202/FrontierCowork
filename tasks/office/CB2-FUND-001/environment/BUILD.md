# Linux file/API environment

Build the two shared bases before Harbor builds the task image:

```sh
docker build -t coworkbench-v2-office:20261005 -f base-recipes/Dockerfile.office base-recipes
docker build -t coworkbench-v2-office-uno:20261006 -f base-recipes/Dockerfile.office-uno base-recipes
```

Run from this environment directory. This recipe includes LibreOffice, the system Python UNO bridge, pinned Python dependencies and Codex CLI. No Windows/Excel/GUI licence is needed. Verification uses a private local UNO pipe, disables macros and external updates, recalculates and writes a new copy. The solver and verifier run separately; only the solver may reach the configured inference origin. The task itself needs no external service or browser login.

The dated base tags refer to project images, not a public registry release. Record the actual image ID and /opt/office-dpkg.lock and /opt/office-pip.lock in every evaluation. Apt and the parent base are not yet immutable archive references, so rebuilding this recipe later does not guarantee byte-identical binaries. Publish a content-addressed image archive/registry digest and its licences before claiming an immutable public benchmark environment. Do not treat infrastructure/build failures as model failures.
