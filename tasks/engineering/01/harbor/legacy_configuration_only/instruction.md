# Blind prompt — SF5-01 delivery repair

Read `DELIVERY.md` first. It is the authoritative delivery implementation of
the engineering objective below and supersedes legacy wrapper and checkpoint
instructions in the historical source card. Use the provided scoped broker
with a persistent workspace: `exec` for work inside the native container,
`stage` with `pnr`, `spice`, or `cad` for authoritative native runs,
`bulletin` after successful PNR, and `release` / `evaluate` for final closure.
No historical `starter/tools` wrapper is an authority in this delivery.
The ECO gate is the first successful complete PNR; the final release requires
all three stages and current cross-artifact dependencies.

You are the release engineer for an edge-controller power ECO. Work in
`/work/output/`; preserve all source inputs, native attempts and release events.
Create the submitted RTL/config, power transient and editable CAD artifacts;
use native feedback to choose retune, rollback, or truthful hold. Read the
delayed ECO and propagate the revision through affected downstream artifacts.
Leave native files, raw traces, logs, and the runtime-generated release
manifest. A report, receipt filename or handwritten metric cannot establish
release success. The original task card and source trace explain the retained
engineering composition; `DELIVERY.md` supplies the complete executable
acceptance contract.

<!-- The original canonical prompt is preserved outside this delivery export. -->
