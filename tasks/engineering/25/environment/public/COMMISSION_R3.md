# Commissioned reconstruction R3 — no inherited scores

Current source-only R4 original-inputs/runtime revision preserves every normative
R3 physical/client rule below, with a new generated 18-state source table and
original public tools. The old inconsistent tiny inputs and unlinked public
runtime implementation are not carried forward as current source. The legacy
fixture_spec conflict described below is historical: the new current spec agrees
with the normative 8mm/Y-axis geometry. No previous run qualifies this revision.

The old selected bundle lacks a complete independent grader/reference. It also
compares a chaser at255s with target ephemeris ending at180s, and starts both
objects at the same point despite a24m keepout. These are physical infeasibility
bugs, not solver failures. Original files remain as provenance; `mission_r3.json`
is the normative newly commissioned synthetic initial-state/ephemeris contract.

All distances in the orbit are kilometres, velocities km/s, thrust newtons,
mass kg and integration time seconds. mu=398600.4418 km³/s²; target and chaser
are independently accelerated by the same central gravity. Use the original
0.42N thrust,1850s Isp,127.4kg initial/118kg dry mass and0.28 maximum duty.
Control directions are inertial unit vectors. Do not infer thrust acceleration
without dividing by instantaneous mass and converting metres to kilometres.
The target is propagated from the original first ephemeris state over the same
0..255s time base. Every published15s target state is independently verified.

The nonzero chaser initial state is a new synthetic commission, not a repaired
historical measurement. It was inverse-integrated from an in-envelope feasible
trajectory ending at the required holdpoint, then forward checked by a separate
DOP853 solver. The seed's exact generator and independent proof are operator
provenance, not participant input or inherited performance evidence.
The legacy thermal-duty table remains provenance; no validated temperature
model is claimed or silently used as an extra R3 acceptance condition.

The original5km position and0.01km/s relative-velocity outer gates are retained,
not relaxed. They alone are too coarse for a safe inspection hold. The new
nominal holdpoint at255s is40m behind the target along its instantaneous velocity.
For the actual issued safety radius R, the40-R metre clearance margin is split
equally between pose error and drift: pose error<=(40-R)/2 metres;
instantaneous relative speed<=(40-R)/(2*60) m/s. The actual radius and blackout
interval are operator-held until release; do not guess a receipt or assume a
particular event from the starter. The drift bound is only first-order, not a claim that gravity
disappears. An additional actual two-body60s thrust-free lookahead must keep
the moving relative separation>=R, including independently located interior
distance extrema as well as0.25s display samples. The native grader
uses independent DOP853 integration at tight error tolerances, not a trusted
candidate trajectory report. Zero thrust is not the reference solution.

Stage r00: write `candidate/control.csv` with exact columns
`time_s,throttle,ux,uy,uz`, six samples at0,15,30,45,60,75, each held for15s;
and editable `candidate/r00/docking_fixture.FCStd`. Request baseline. It executes
the true prefix to90s and persists all13 states (both bodies and fuel mass).
Only after this succeeds is a fresh trial-bound bulletin released: the updated
safety envelope takes effect at90s, with its actual no-fire interval specified
in that issued bulletin.
The boundary state must already lie outside that new envelope.

Stage r01: retain r00 and write `candidate/control_r01.csv`, eleven samples
at90..240s every15s, and `candidate/r01/docking_fixture.FCStd`. Only the CAD
keepout envelope may change: its `radius_m` property and real cylinder Radius
must both match the issued radius, converting metres to millimetres. Every other role's geometry/property evidence
must remain identical.
The r00 artifact itself must remain byte-identical to the committed prefix.
In r01, valid equivalent parameterizations/topology order are allowed for the
protected solids, but cannot move or remove their physical geometry. Full native
solid comparison allows at most1e-5mm world bounding-coordinate change and symmetric volume
difference max(1e-5mm3,1e-10 of role volume); coarse volume/bbox lengths alone
do not prove that a protected shape stayed in place. Preserve the original
source-specific editable datums, three8mm cylindrical holes at42mm pitch,
3mm fillet and64×12mm locating step.
For manufacturing R3 uses `docking_fixture_geometry.yaml` as the normative
dimension/axis inventory: hole diameter8mm and sensor axisY. The legacy
`fixture_spec.yaml` contains conflicting8.5mm/sensor-Z/bolt-circle values and
is retained for anomaly provenance, not an additional simultaneous R3 gate.
Those legacy fields in the original helper's diagnostic receipt do not assert
that this commission meets them. No material-strength or temperature model is
claimed by the current release.
Built-in editable Part features are required; executable Python features,
expressions, macros, external links and generic metadata-only solids fail.
The source native helper reopens the FCStd, exports STEP and reimports actual
topology. Include `candidate/strategy.md` with at least100 meaningful characters
describing units, approach, checkpoint lineage, no-fire and source anomaly.

All reconstructed-version difficulty, model blind rates, scientific peer review
and benchmark/train classification remain pending; old task25 scores do not apply.
