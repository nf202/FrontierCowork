# Reproducing FrontierCowork

This repository ships the 120 task packages, the evaluation protocol and the media review tooling.
This file states what runs out of the box and what needs material that is not in the repository.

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

`tasks.csv` lists every task with its domain, task form, number of stages or rounds and the six
challenge annotations.

## 2. Running the tasks

Any Harbor-compatible runner can execute a package. Two configuration values must be replaced
before a run, because internal addresses were replaced by placeholders in this release.

- **Images.** `registry.example.com/frontiercowork/...` stands in for the runtime images used in
  the evaluation. Replace the registry prefix with the location where you host the images
  described in section 3; the `@sha256:` digests identify the exact images.
- **Model relay.** Tasks that have no internet access reach the model through
  `environment/model-relay/`, whose `allowed-hosts.json` lists placeholder addresses and whose
  configuration points at `llm-gateway.example.com`. Point both at your own model gateway. A task
  container can then reach only the model service.

Multi-stage tasks declare `[[steps]]`; a verifier that runs in a separate environment must be able
to start its own container, and tasks that collect artifacts from a service expect that service to
be declared in the task's compose file.

## 3. Why part of the benchmark runs out of the box and part does not

| Domain | Tasks | Runtime image | Runs from this repository |
|---|---|---|---|
| Office | 22 | built from `environment/Dockerfile` on a public base | yes |
| Communication | 26 | built from `environment/Dockerfile` | yes (needs the email workbench service the package declares) |
| Research | 16 | built from `environment/Dockerfile` | yes |
| Business | 20 | prebuilt `cowork-bench-business46/runtime` digests, plus a public base for the Dockerfiles | no, until the images are hosted |
| Engineering | 16 | prebuilt `cowork-bench-engineering/runtime` digests (a few tasks build on public bases) | no, until the images are hosted |
| Media | 20 | prebuilt `cowork-bench-media/runtime` digests, which also carry the qualified input material | no, until the images are hosted |

The prebuilt images are content-addressed and total about 21 GiB compressed (business 3.1,
engineering 8.3, media 10.5). They are being published as container images rather than as files in
this repository, because a container registry is the only distribution channel that preserves the
digests the packages reference. When they are published, the only change needed is the registry
prefix; the digests stay as they are. If a mirror outside GitHub becomes necessary, the prefix is
the only thing that changes again.

Three caveats apply to the images.

- The engineering images may contain vendor toolchains whose licences restrict redistribution.
  Where that is the case the build recipe is published instead of the image.
- The media images embed source material whose licences differ per task. Material that cannot be
  redistributed is supplied separately with its provenance and licence, and the corresponding
  image is rebuilt from it.
- The business and engineering compose files reference several per-stage verifier images. They are
  published together with the runtime images and are interchangeable with them for reproduction.

## 4. Scoring

- Office, research and engineering: a programmatic verifier reads the delivered artifacts and
  returns a reward in [0, 1]. The verifier runs in a separate container and is never visible to
  the agent.
- Communication: row-level matching of the structured records the agent maintains across rounds.
- Business: stage by stage, with the task score equal to the mean of the stage scores.
- Media: independent rubric review, as described in `reproduction/media_review/README.md`.

A run that exceeds its budget without a deliverable, or whose output the verifier cannot process,
receives zero. Runs that fail because of the infrastructure are rerun, so that only failures
attributable to the agent enter the score.

## 5. Reference numbers

`tasks.csv` carries the challenge annotations used in the paper. The per-system scores reported in
the paper were produced with the images described in section 3 and with GPT-6.1 Sol as the media
reviewer at high reasoning effort; a comparison against them is only meaningful with the same
images, the same reviewer and the same scoring rules.
