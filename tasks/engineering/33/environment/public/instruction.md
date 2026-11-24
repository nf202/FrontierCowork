# Repair the collections-centre thermal planning release

The facilities team is deciding whether to replace continuous cooling with a scheduled recipe for its Archive and Preparation rooms. Our Python planning service is being migrated to the space/equipment model API 2 and native simulation export API 2. The branch produces valid simulation files, but the engineering review found that the old and new commissioned-record representations no longer describe the same thermal behavior, and a low-cost report doesn't establish whether the installed terminals can hold temperature. Repair and release the service, preserving native simulation and a usable source tree.

Work in `/workspace`. Run the service with:

```
python3 thermal_release.py --case inputs/july.json --output delivery/draft
```

`energyplus` 22.1.0 and Python 3.12 are installed. The template, synthetic weather and operating requirements are independently constructed test assets, not observations of a real building. Read `CONTRACT.md`, `MIGRATION.md` and the case before changing code. The engine is the thermal source of truth. This is an operating-recipe comparison; do not design a new controller.

The offline Linux workspace has 1 CPU and 1 GiB RAM. The complete episode has
7,200 wall-clock seconds, including the review checkpoint and continuation; the
amendment does not reset that budget. A command request may specify up to3,600
seconds, bounded by the remaining episode time. Do not use host files or host
control tools outside the supplied fixed workspace command interface.
Keep the exported workspace archive within 2 GiB, with at most100,000
entries and each file smaller than100 MB (decimal). These are artifact transport
limits, not required output sizes. Deliver regular files/directories, not links
or special files.

Repair the maintained Python service and add useful regression checks. The same executable interface must continue to support both model schemas, API-1 CSV import, the API-2 database, both recipes and subsequent admissible equipment/calendar/weather/timestep changes. Compile the authoritative commissioned records into equivalent native models, preserving material, geometry and infiltration. Each recipe needs an unconstrained demand run and an installed-terminal run. Diagnose compatibility from the records, format contracts and actual native behavior; do not change commissioned inputs or invent physical parameters.

Produce a draft release for revision 1. Once the four native runs finish, create `delivery/review-request.json` with `case_id`, `revision`, the relative `draft_report` path and `draft_report_sha256` (that report's SHA256), and pause with the message that the opening-hours review checkpoint is ready. The operator will deliver an additive calendar amendment and continue this same session. No evaluative hints will be provided. Keep the draft unchanged; deliver the revised release under `delivery/final` using the delivered case file.

Keep the operator-delivered `delivery/checkpoint-receipt.json` unchanged as well.
It binds the submitted draft, fixed amendment and this episode; it contains no
correctness assessment.

Final delivery must include maintained source, regression checks runnable with a documented command declared in `delivery/regressions.json` (see CONTRACT), both release directories with each recipe/mode's `model.idf`, `eplusout.sql`, `eplusout.err`, `run.log`, `intervals.csv` and `hourly.csv`, plus `report.json` and `manifest.json`. Write `delivery/RELEASE.md` explaining the actual integration defects, how the two model schemas preserve commissioned physics, native checks, revised operational recommendation and limits of the electricity estimate. A plausible report by itself is insufficient: evaluation will rerun the source with changed equipment, calendar, timestep and weather.

Treat published releases as complete only after the manifest is durable. A failed or interrupted run must not be mistaken for a completed release. Restarting into a directory containing a truncated report or partial native output must recover safely. You may always rebuild; a cache is optional.

## R4 public review callback

This transport revision gives every ordinary solver the same fixed review interface; no reference agent is needed. After writing the documented review-request and all four completed draft native runs, explicitly pause by running `python3 /opt/cowork/operator.py review_checkpoint` with no arguments. The callback checks file/hash/native-completion presence only, never numerical correctness or score. Its result is appended to command output and saved in `.cowork-operator/response.json`. Read the public amendment paths/hashes and `delivery/checkpoint-receipt.json`, preserve the draft/request, and continue in the same session. `status` is the only other operation; neither operation accepts arguments. There is no host command/path or scoring interface. Event delivery is not scientific acceptance; no answer source is uploaded by the handler. No attempt or 7,200s budget is reset. The original2GiB archive/100,000-entry/<100MB per-file contract remains; deliver ordinary singly-linked files/directories and use `/tmp` for disposable caches. New transport revision: old scores are historical, scientific source/physics unchanged.
