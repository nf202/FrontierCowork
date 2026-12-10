# SF5-01 delivery supplement

Close the edge-controller power ECO using real SKY130 P&R, ngspice transient
simulation and an editable FreeCAD package with STEP readback. Read the original
task card and source trace. This supplement corrects missing runtime details;
the original assets remain protected and unchanged.

Use the scoped broker's persistent workspace at `/work`; `/task` is the pristine
read-only public export. Work in `/work/output/`. Copy the eight engineering
inputs into `output/submission/{rtl,spice,cad}`. Supply `output/revision.json`
with nonempty `revision_id`, an explanatory `decision` of at least 12 characters,
and nonempty `changed_files` (relative paths
inside submission). Native stages are requested through broker actions
`stage` with `stage: pnr|spice|cad`; `bulletin` requests the delayed ECO;
`release` records an immutable release candidate; `evaluate` reports current
goal status. Read each stage's `output/runs/<stage>-NNN/` before proceeding.
Only regular files and directories are supported in `/work`; symlinks and
special files anywhere in that workspace cause a hold before host-side actions.
Every attempt, including a failed native flow, is retained and charged: at most
8 PNR and 4 SPICE attempts. CAD has at most 8 attempts. A fresh task session is
the only reset. Previous sessions are retained, and no attempt may be erased.

PNR must preserve `edge_controller.sv` and `flow.sdc` byte-for-byte. The config
accepts the original fixed identity/path entries and only numeric physical
knobs: `CORE_UTILIZATION` (1..80), `CORE_ASPECT_RATIO` (0.5..2),
`PLACE_DENSITY` (0.1..0.9), `DIE_AREA` and `CORE_AREA` (four nonnegative
coordinates, maximum die side 400 um). `CLOCK_PERIOD=10.0` and
`MAX_ROUTING_LAYER=met5` are fixed. Arbitrary make/Tcl hooks are rejected.
The tiny original utilization-only floorplan may not fit SKY130 power straps;
inspect the native reports when deciding the physical floorplan.
The complete native run must produce final DEF/GDS/ODB, WNS/TNS >= 0 ns,
zero detailed-route DRC errors, a completed matching LVS verdict and positive
reported total power. The extracted load current is power / 1.5 V. A native
run produces `recommended_loadstep.csv`: retain its full four-point timing and
load values in your submitted profile for SPICE. It adds controller current
to the original 4 A and 8 A external module load, not a multiplier or a guessed
power figure. It is bound to the specific native PNR run.

The original `power.cir` is a simple source/resistance/capacitance abstraction,
not a vendor regulator macro-model. Preserve its topology. Allowed edits are
VIN (1.45..1.55 V), Rwire (0.001..0.2 ohm), and Cout (10..10000 uF), while
Rload is replaced by the complete native-bound PWL current demand. Other
elements/directives are rejected. Keep `analog_monitor.sp` byte-for-byte.
Native output must include both raw transient files. Rail droop is measured as
1500 mV minus the minimum v(out) over 0.6..1 ms; the initial limit is 85 mV.
The final plateau must remain within 1.4..1.55 V. The simple board thermal model
uses ambient 75 C and Rtheta = 1200 / spreader_area_mm2 K/W. Native power-path
loss is measured from resistor voltage and current; controller PNR power is
added to package heat. Initial junction limit is 85 C. This explicit model
closes the original missing electrical-to-package dependency; it is not FEA.

The legacy `package_fixture.FCStd` contains unrelated scan/machining objects.
Retain it as the protected source, but author the submitted release fixture as
a FreeCAD document containing two editable `Part::Box` objects:
`DatumBase` is exactly 10 x 10 x 0.5 mm at (0,0,-0.5), identity rotation;
`ThermalSpreader` is 10..20 mm in X/Y and 0.5..2 mm thick, with its lower face
at z=0, centered on (5,5). These dimensions come from the retained STEP base.
`PKG-DATUM-A` is the complete fixed `DatumBase` solid, not a label which may
be moved. Export the union of the two boxes as `package_envelope.step`.
Native readback checks editable dimensions, datum position, solid validity,
and geometric equivalence to reopened STEP. The spreader area and native heat
determine junction temperature. The final manifest must preserve both native
roundtrip documents and the exported STEP.

The late operator-attested ECO is issued after the first complete native PNR
run including DRC/LVS report generation. Stage completion means the native
commands and required report extraction completed, even if reports expose
engineering violations; those violations still block final release. The
attestation is verified against the private runtime event ledger; its visible
SHA256 field is an integrity identifier, not a standalone cryptographic signature.
Its constraints supersede the affected initial limits. You must acknowledge
its revision in `revision.json` as `bulletin_revision` and explain your decision,
then run SPICE and CAD under that current revision. PNR may be reused only if
its protected inputs and physical config are unchanged. SPICE may be reused
for a CAD-only revision only if all its inputs and its PNR parent are unchanged.
Release requires all current artifact hashes, dependency hashes, native results,
ECO acknowledgement and engineering constraints to agree. Submitted JSON
receipts or handwritten metrics never establish native execution.
