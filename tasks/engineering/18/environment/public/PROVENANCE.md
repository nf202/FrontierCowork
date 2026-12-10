# Origin and retained engineering scope

Identity: SF5-20, canonical `20_rail_crossing` from Sourcefirst v5 2026-10-07.
Canonical prompt SHA-256:
`bb116ab9e51ad4decccccfc7a04187a20633ec8306ff97e6f04dc850f45d40b1`.
Delivery version: `sf5-20-native-delivery-20261008-r1`.

The survey OBJ (30,000 vertices), site model, 120 datum references, 40 dimension
rows, 40-train timetable, late-event template, still reference frame and full
1,800-row inspection timeline are exact copies of canonical generated public
inputs. They are not real-world author measurements. The original generated
network was a topology sketch with invalid SUMO trip endpoints. This version
supplies a newly authored, explicitly synthetic native representation: eight
road/rail crossing junctions on two rail corridors, 70 directed edges (20 rail,
50 road), 1,500 road vehicles and 40 trains with the original train IDs and
departure times. The road demand uses the original 20-second spacing. Thirty
vehicles use a separate protected road as a non-target preservation control.

SUMO netconvert compiles the editable topology and controls the crossing gates.
The submission specifies guard margins around native train occupancy, real
parametric refuge geometry, and frame masks. The old scripted route-delay
formula is removed. The late restriction preserves its canonical train022,
X4, 19,800-second and slow-approach semantics; 8 m/s, the frame-1350 boundary and
the native-delay projection scale are explicit completion assumptions.
The 30-second timeline is explicitly a time-lapse view with operational clock
`17100 + 120 * time_s`; therefore the 19,800-second event maps to frame 1350.
This time mapping is an authored completion assumption, not camera metadata.
The native video is an authored lossless mask plane tied to the source timeline,
not a claim that 1,800 source camera frames were supplied. This preserves the
moving-mask and non-target tests while honestly naming the missing raw video.

Source anchors are ALE `sumo_urban_am_peak_calibration`,
`2d_drawings_to_3d_bridge_model`, `aerospace_low_thrust_trajectory`, and OSWorld2
T103/T053. Their task code informs the engineering failure modes; no hidden ALE
fixtures, gold model or prior contestant output is included. All newly authored
fixture and runtime files in this delivery are original synthetic benchmark
material. Source references do not imply permission to redistribute third-party
software; the runtime relies on separately installed open-source applications.

Runtime adaptation: the canonical runtime plan names SUMO 1.20+ as its reference
environment, rather than a numerical acceptance condition. This delivery pins
the already installed SUMO 1.15.0 with FreeCAD 0.20.2 and FFmpeg. It uses TraCI
and saved-state interfaces validated by the full native workflow. The older
SUMO requires `--xml-validation never` when reading its own saved snapshot;
the operator independently parses and checks that snapshot before issuance.
This is an explicit compatibility adaptation, not a claim to run SUMO 1.20+.

Crossing guard controls use native `time-gap` and `opening-delay` parameters;
the two-second allowance accounts for the one-second sampling boundary. Native
phase changes are recorded with `SaveTLSSwitchStates`. These interfaces are
documented by [SUMO rail crossings](https://sumo.dlr.de/docs/Simulation/Railways.html)
and [traffic-light output](https://sumo.dlr.de/docs/Simulation/Output/Traffic_Lights.html).
