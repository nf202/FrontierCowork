# Blind prompt

You are the GN&C engineer preparing the inspection-rendezvous release in the
provided workspace.  Read the mission review, ephemeris, thruster and thermal
files before choosing a transfer strategy.  Produce the requested editable
fixture, numeric trajectory and verification package under the supplied output
directory.  Run the supplied native tools and leave commands/scripts so a
reviewer can rerun the calculations from the starter inputs.

Keep the authored design in one relocatable directory (for example
`candidate/`) containing `control.csv`, `strategy.md`, and an editable
`docking_fixture.FCStd`.  When the bulletin arrives, add a distinct
`control_r01.csv` for the affected suffix.  The supplied runner consumes and
hashes these files; it will not treat the visible `control_seed.csv` as a
submission.

The operations team may deliver a new bulletin while your first trajectory is
being reviewed.  Treat a delivered bulletin as authoritative for the affected
suffix, retain the previous attempt, and recompute every dependent burn,
thermal and clearance result.  Do not claim success from a report or screenshot
alone; inspect the actual state arrays, native CAD file and exported STEP.
