# Task 01 identity and implementation defects

This repair retains `SF5-01`, **Edge-controller power ECO and package release**,
from `sourcefirst_v5_20261007/groups/01-10/01`. Its selected prompt SHA-256 is
`7c1d340728278e59b35e116b4c4681a2adffe3e63de8b3698b8a2e17a0292862`.
The current50 summary says runtime hold, but the linked task-specific closeout
records a later native `MODEL_FAILURE` at the OpenROAD PDN stage. Both historical
records are preserved. Neither is a result for this delivery version.

Read-only source review and independent diagnostic probes established these
defects before implementation changes:

1. The blind prompt requires P&R, SPICE and CAD before bulletin release; the
   runtime plan and code allow a P&R-only baseline.
2. The P&R wrapper collects `6_finish.rpt` from results instead of the ORFS
   reports directory, and does not extract the promised native power/load
   evidence for the next stage.
3. The power-deck preparation discards the submitted time history and retains
   only its last scalar load.
4. CAD readback establishes solids exist but not the protected datum, thermal
   envelope, or equivalence of the editable model and STEP. The original FCStd
   also contains legacy inspection/machining objects and no named package datum.
5. Stages overwrite their evidence; the declared finite run budgets and
   append-only event/revision chain are not enforced.
6. Publicly writable tokens and receipt generators cannot attest execution.
   Independent probes caused the canonical gate to accept fabricated native
   files with WNS -99/TNS -999 and a protected-RTL replacement, without any native
   process. These are defect demonstrations, not admission evidence.
7. The canonical FreeCAD launcher passes script flags that the pinned
   FreeCADCmd consumes itself; the older isolated trial worked around this with
   environment variables.

The repair fills the existing intended workflow: preserved RTL and source
assets, genuine pinned OpenROAD/ngspice/FreeCAD execution, native cross-stage
binding, delayed authority, and a supported release/hold decision. It does not
change the task family or reuse previous solutions as model output. Builder,
independent validator, operator broker and historical records remain separate.

Native execution initially paused below the 5 GB floor. Root subsequently
authorized the task01-specific resource exception in `RESOURCE_EXCEPTION.md`.
No image pull, bulk copy or historical cleanup is authorized by this repair.
