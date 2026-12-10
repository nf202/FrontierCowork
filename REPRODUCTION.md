# Reproducing FrontierCowork

This repository ships the 120 task packages, the evaluation protocol, the standalone media review tooling, and the registry helper scripts for the prebuilt runtime images.

## 1. What a task package contains

```
tasks/<domain>/<task_id>/
  task.toml            task configuration: agent budget, network policy, images, verifier, artifacts
  instruction.md       the task card handed to the agent
  environment/         workspace build inputs, model relay configuration, compose files
  tests/               verifier, rubric and contracts (hidden from the agent)
  solution/            reference solution where one is shipped
  steps/<stage>/       per-stage configuration for multi-stage tasks
```

`tasks.csv` lists every task with its domain, task form, number of stages or rounds, and the six challenge annotations.

## 2. Running the tasks

Any Harbor-compatible runner can execute a package. Two configuration values must be replaced before a run, because internal addresses were replaced by placeholders in this release.

- **Images.** `registry.example.com/frontiercowork/...` stands in for the prebuilt runtime images used in the evaluation. Replace the registry prefix with your local or internal registry address (see section 3); the `@sha256:` digests stay unchanged and identify the exact images used in our evaluation.
- **Model relay.** Tasks without internet access reach the model through `environment/model-relay/`, whose `allowed-hosts.json` lists placeholder addresses (`192.0.2.x`) and whose configuration points at `llm-gateway.example.com`. Point both at your own model gateway so each task container can reach only the model service.

Multi-stage tasks declare `[[steps]]`; a verifier that runs in a separate environment must be able to start its own container, and tasks that collect artifacts from a service expect that service to be declared in the task's compose file.

## 3. Prebuilt runtime images (ModelScope release)

| Domain | Tasks | Runtime image | Prebuilt image source |
|---|---:|---|---|
| Office | 22 | Built from `environment/Dockerfile` on a public base | None needed |
| Communication | 26 | Built from `environment/Dockerfile` | None needed (uses the email workbench service declared in the package) |
| Research | 16 | Built from `environment/Dockerfile` | None needed |
| Business | 20 | 170 unique digests (`cowork-bench-business46/runtime`: 20 agent, 143 per-stage verifier, 7 compose services) | [ModelScope: nf2026/FrontierCowork](https://www.modelscope.cn/datasets/nf2026/FrontierCowork) |
| Engineering | 16 | 55 unique digests (`cowork-bench-engineering/runtime`: agent, verifier, and 24 compose services) | [ModelScope: nf2026/FrontierCowork](https://www.modelscope.cn/datasets/nf2026/FrontierCowork) |
| Media | 20 | 20 unique digests (`cowork-bench-media/runtime`, including the qualified input assets) | [ModelScope: nf2026/FrontierCowork](https://www.modelscope.cn/datasets/nf2026/FrontierCowork) |

All **245 / 245 prebuilt images** (1,190 unique SHA-256 verified blobs, **20.94 GiB** deduplicated compressed size, maximum single file 1.9 GiB) are hosted publicly at:

> **https://www.modelscope.cn/datasets/nf2026/FrontierCowork**

The dataset uses a **lossless Docker Registry V2 layout** (`manifests/<repo>/sha256/<digest>.json` + `blobs/sha256/<blob>`) rather than `docker save` archives. `docker save` re-encodes manifests into OCI format and changes manifest digests, breaking `@sha256:` references; this lossless layout preserves the exact original Docker V2 Schema 2 manifest bytes so every `@sha256:` digest remains byte-for-byte identical.

### Step 3.1 — Download and verify

```bash
pip install -U modelscope
modelscope download --dataset nf2026/FrontierCowork --local_dir ./frontier-images-complete
cd frontier-images-complete
python3 verify_local.py
```

### Step 3.2 — Option A: serve directly on localhost (zero upload, exact digests)

The dataset (and `reproduction/images/` in this repository) includes a zero-dependency read-only Registry V2 server:

```bash
python3 serve_registry.py --dir ./frontier-images-complete --port 5000
```

Replace `registry.example.com/frontiercowork` with `127.0.0.1:5000/frontiercowork` (or `<host-ip>:5000/frontiercowork` if running across nodes) in `task.toml`, `docker-compose.yaml`, and `Dockerfile` files. Docker pulls every image directly by its original `@sha256:` digest without `docker load`.

### Step 3.3 — Option B: mirror into your own container registry (ACR / Harbor / GHCR)

To host the 245 images inside an existing container registry while preserving all original `@sha256:` digests:

```bash
export REGISTRY_PASSWORD="<your-registry-token>"
python3 push_to_registry.py \
  --dir ./frontier-images-complete \
  --registry <your-registry-host> \
  --namespace <your-namespace>/frontiercowork \
  --username <your-username>
```

Then replace `registry.example.com/frontiercowork` with `<your-registry-host>/<your-namespace>/frontiercowork` in the task packages. Every manifest is uploaded verbatim and verified against `Docker-Content-Digest`.

### Licensing and provenance

- All 245 images were audited clean of credentials, API keys, private keys, and PII.
- Media input assets are openly licensed (Blender Studio *Wing It!* and *Phil* under CC-BY 4.0, CC-BY-SA 4.0, Free Art License, NASA public-domain standards, and OFL fonts), with license notices included inside the images. Redistribution must retain attribution, and adaptations of CC-BY-SA assets follow the same license.
- Business services use ERPNext (GPL) and MariaDB (GPL); engineering images use open-source simulation and optimization toolchains (EnergyPlus, SUMO, OR-Tools, etc.).

## 4. Runner notes (Harbor v0.24)

When running all 120 tasks on stock Harbor v0.24, keep four practical points in mind:

- **Docker network pool size:** Multi-service compose tasks (business and engineering) allocate isolated Docker bridge networks per trial. At high concurrency, configure larger `default-address-pools` in `/etc/docker/daemon.json` to avoid subnet exhaustion.
- **Business container log permissions:** Business containers run non-root services alongside host-mounted log directories; ensure the trial log directory is writable by the container UID if your runner runs `chown` as a non-root user.
- **Streaming / SSE timeouts:** Long reasoning turns (especially on media and multi-stage tasks) can stay quiet over HTTP streams for more than 120 seconds; configure your model gateway/proxy idle timeout and SSE keepalive accordingly.
- **Agent CLI version:** Our Codex-based runs used Codex CLI `0.164.0` inside the task environments; business packages record the exact toolkit hashes in `RUNNER_PATCH.json`.

## 5. Scoring

- **Office, research, and engineering:** a programmatic verifier reads the delivered artifacts and returns a reward in `[0, 1]`. The verifier runs in a separate container and is never visible to the agent.
- **Communication:** row-level matching of the structured records the agent maintains across rounds.
- **Business:** stage by stage, with the task score equal to the mean of the stage scores.
- **Media:** independent rubric review, as described in `reproduction/media_review/README.md`.

A run that exceeds its budget without a deliverable, or whose output the verifier cannot process, receives zero. Runs that fail because of infrastructure faults are rerun so that only agent failures enter the score.

## 6. Reference numbers

`tasks.csv` carries the challenge annotations used in the paper. The per-system scores reported in the paper were produced with the 245 images described in section 3 and with GPT-6.1 Sol as the media reviewer at high reasoning effort; comparisons against the paper table require the same images, reviewer protocol, and scoring rules (and identical model versions, harnesses, and reasoning effort).
