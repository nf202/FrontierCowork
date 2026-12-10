# 01 source trace — power ECO release

This is source evidence for design, not a claim about Astra.  Public trajectory
steps are other-agent records; source-contract rows come from the checked-out
implementation when no public run exists.

## First-pass source coverage anchors

- `engineering_lab/_sources/ale/tasks/engineering/openroad_sky130_ibex_pnr_signoff/task_card.json`/`main.py`/`scripts/verify_submission.py` — steps 16, 75, 122; failure: route violations and negative timing/power after knob changes.
- `engineering_lab/_sources/ale/tasks/engineering/Analog_Active/task_card.json`/`main.py`/`eval.py` — steps 1–8; failure: wrong variant values or absent raw transient.
- `engineering_lab/_sources/osworld_v2_public/trajectory_audit/T103_gpt-5-5_step_digest.md` — steps 1–66; failure: cylinder/U-slot remains wrong after STEP reopen.
- `engineering_lab/_sources/osworld_v2_public/trajectory_audit/T035_gpt-5-5_step_digest.md` — steps 15–19, 62–65; failure: stale protected-row edits after cap/vendor update.

## Source A — ALE OpenROAD SKY130 Ibex signoff

- Files: `engineering_lab/_sources/ale/tasks/engineering/openroad_sky130_ibex_pnr_signoff/task_card.json`,
  `main.py`, and `scripts/verify_submission.py`.
- Operation anchors: prepare a writable workspace; edit only the allowed
  `flow/designs/sky130hd/ibex/config.mk` and `JOURNAL.md`; run the pinned flow;
  inspect synthesis/floorplan/placement/CTS/route plus WNS/TNS/power/area/DRC/LVS;
  copy a completed pass and rerun from pristine inputs.  The card's hard gates
  require real rebuilds and a finite pass budget.
- Public failure anchors: the local audit in
  `engineering_lab/reviews/PUBLIC_TRAJECTORY_AUDIT_211/audit.json` records a
  35B run changing `CORE_UTILIZATION`/`CORE_ASPECT_RATIO` at steps 16 and 122;
  step 75 still reports 3,838 global-route violations.  Another trace reads a
  signoff with WNS -0.51 ns, TNS -1.44 ns, six setup violations and 31.4 mW
  after adding 2,337 repair buffers.  A config guess cannot predict the next
  coupled report.

## Source B — ALE Analog Active / LTM4648

- Files: `engineering_lab/_sources/ale/tasks/engineering/Analog_Active/task_card.json`,
  `main.py`, and `eval.py`.
- Operation anchors: copy the starter `circuit.asc`; read the design spec and
  datasheet; place/wire source, feedback resistors, load and capacitors; add a
  1 ms startup transient; save; run LTspice; inspect ripple, settling and load
  current; save raw waveform and screenshot.  `main.py` defines five variants
  (VIN/VOUT/load/feedback values differ), so blindly copying one variant is not
  valid.
- Source failure boundary: `eval.py` reads the ASC and raw simulation, checks
  voltage-source and resistor values, `.tran`, capacitor placement, then
  analyzes the measured output window.  A syntactically complete schematic with
  no transient result is insufficient.  This source has no downloaded Astra
  trajectory; it is labelled source-contract evidence.

## Source C — OSWorld-2 T103 FreeCAD bracket

- Source description is frozen in
  `engineering_lab/ale_engineering_sourcefirst_2026-10-07/reviews/osworld_source_tasks.json`
  (`OSW2-T103`); public runs are linked there.  The operation chain is open/
  zoom drawing and reference, infer projections, build base/holes/curved walls/
  bore/ribs, export STEP, inspect, rewrite and export again.
- Failure anchors: official paper reports a 202-step plausible trajectory with
  wrong main-cylinder diameter and U-slot, partial score 0.35.  Local source
  audit records a boolean failure (`float - Part.Solid`) around step 20 and a
  `BRep_API command not done` fillet around step 23; a later step still claimed
  an apparently valid STEP.  The new package keeps the need to reopen and
  validate the actual solid.

## Source D — OSWorld-2 T035 late authority

- The same `osworld_source_tasks.json` entry `OSW2-T035` and public run metadata
  define the chain: read channel policy/workbook, inspect DMs while working,
  apply only approved rows, preserve a protected baseline, save and recheck.
- Failure anchors: the paper records a retracted camera decision followed by a
  hardware cap change from $1,000 to $2,000 and a vendor switch to CenTech;
  public GPT-5.5 scored 0.0 after editing stale rows.  This is not an Astra
  result.  We reuse only the late-authority mechanism as an engineering ECO.

## New composition and preserved mechanisms

The candidate composes P&R multi-objective feedback, transient waveform/variant
selection, CAD solid validation, and late authority/revision conflicts.  The
starter uses new open/synthetic RTL, circuit, drawing, and bulletin data.  A
blind observer must see actual flow/SPICE/CAD reruns and an append-only revision
chain; report-only or fixed-path solutions are rejected.

## Explicit source rows

- `engineering_lab/_sources/ale/tasks/engineering/openroad_sky130_ibex_pnr_signoff/task_card.json` + `main.py` + `scripts/verify_submission.py` — steps 16, 75, 122: utilization/aspect-ratio edits still leave 3,838 global-route violations; later signoff shows negative WNS/TNS and excess power.
- `engineering_lab/_sources/ale/tasks/engineering/Analog_Active/main.py` + `eval.py` — steps 1–8: variant copy/wire/transient/simulate; wrong source/feedback/load values or absent raw waveform fail measured checks.
- `engineering_lab/_sources/osworld_v2_public/trajectory_audit/T103_gpt-5-5_step_digest.md` — steps 1–66 (public GPT-5.5): drawing/feature inference, STEP export and reopen; cylinder/U-slot geometry remains wrong (paper score 0.35).
- `engineering_lab/_sources/osworld_v2_public/trajectory_audit/T035_gpt-5-5_step_digest.md` — steps 15–19 and 62–65: policy/DM read then stale workbook edits after cap/vendor update; public score 0.0 (not Astra evidence).
