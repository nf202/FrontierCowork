# SF5-38 v2 engineering assumptions

Synthetic benchmark completion, 2026-10-08. Drawing revision 2 supersedes the
incomplete section/support descriptions in the earlier candidate. This is not
an actual bridge project. Original task mechanisms and 80 m bridge are retained.

- Four simply supported horizontal analysis spans, each 20 m. Three interior
  piers at stations 20,40,60 m and abutments at 0,80 m. No continuity credit.
- Survey elevations describe support girder-bottom elevations. Endpoints fixed.
  Interior supports may change at most 0.030 m each. Adjacent longitudinal
  grade magnitude <=0.006. Sum of absolute survey adjustments <=0.025 m.
  Compare at least two feasible or explicitly rejected alternatives in the memo.
- CAD uses mm, local X=east/station, local Y=north/transverse, local Z=elevation
  above datum 100.000 m. Survey origin easting 500.000 m,northing 1000.000 m.
  The native document carries this datum. No false easting is added to solids.
- P01 deck width 3200 mm. Girder centerlines Y=400 and 2800 mm. Each of the two
  identical steel girders has overall depth900, flange width300, flange
  thickness20, web thickness10 mm. Web clear depth860 mm. Deck thickness100 mm.
  Support and deck blocks are visualization features; their stiffness is not
  credited. Both girder profiles and all plate solids must be present.
  Native member chord length is hypot(20000 mm, support elevation difference).
  Plate length is physical8000 mm, centered on that chord. For this small-grade
  horizontal beam idealization its projection is taken as8000 mm (maximum
  projection error0.0018%, far below the engineering comparison tolerance).
  Preserve ProtectedSite: box80000x8000x100 mm at (0,-2400,-500), unchanged.
- One bottom cover plate per girder per selected span. Width300 mm, centered
  in the span, length8000 mm, continuous composite action with the girder.
  Select one thickness per span: even integer mm from0 through40; zero omits
  both plates. Plates on both girders in a span must match. Budget total added
  plate mass <=1600 kg after clarification. No credit for top/partial-width
  plates or undocumented section changes. Steel density7850 kg/m3.
- E=200 GPa; elastic stress limit160 MPa in every load case; service vertical
  midspan deflection <=25.0 mm. Strength-case deflection is reported only.
  All finite numeric results required. Two girders share vertical line loads
  equally. Plate self-weight contributes in service with factor1.0, strength
  with factor1.35, applied only over its physical 8 m extent.
- Workbook loads already include all other self-weight and factors: service
  dead12,crowd4,wind1.2; strength dead15.5,crowd6,wind2.0 kN/m. Initial provisional
  interpretation applies crowd and wind on all spans in both cases. The owner
  may supersede only load applicability after initial solve; magnitudes stay.
  Wind is a prescribed equivalent vertical line-load component for this toy
  design model, not an implicit lateral stability check.
- Euler-Bernoulli linear elasticity; variable section I and neutral axis are
  derived from the actual girder and plate solid dimensions. Midspan deflection
  is computed by unit-load virtual work with integration split at plate ends.
  Include plate eccentricity in stress and stiffness. Ignore shear deformation,
  connection slip, local buckling, fatigue, dynamics and lateral stability and
  state these omissions. Maximum elastic normal stress checks both extreme
  fibers over each constant-section interval, including both sides of an end.
- CAD dimensional/placement tolerance0.02 mm; engineering results relative
  tolerance0.2%; station/elevation tolerance0.001 m; report stations every10 m,
  interpolate support elevations linearly and retain source station references.

Drawings P01/E01/S01 define orientation and physical cross section. This file
defines analysis idealizations and acceptance limits. The issued clarification
has precedence for load applicability only. A JSON property or screenshot alone
cannot establish geometry; native solids and STEP must be reopened and checked.
