# Export service migration notes

The prior export API 1 delivered flat CSV containing interval-ending ISO timestamps and average thermal watts. API 2 exposes the native EnergyPlus 22.1 database. Refer to CONTRACT for both interfaces. Both export modes must remain supported; the native engine version is fixed.

The supplied Python service is the maintained migration branch. The model API moved from zone-owned lists to an asset registry with space and zone references. Both independently authored commissioning files describe the same physical installed system. The incident is that a valid migrated native run no longer supports the same engineering conclusion, and the report does not distinguish unconstrained demand from installed performance. Diagnose the cause using both commissioned representations, the actual native artifacts and the operating contract. Geometry and physical parameters are commissioned facts, not tunable calibration targets.

Primary format references (documentation, not imported benchmark material):

- EnergyPlus 22.1 SQLite output: https://bigladdersoftware.com/epx/docs/22-1/output-details-and-examples/eplusout-sql.html
- EnergyPlus 22.1 zone/geometry objects: https://bigladdersoftware.com/epx/docs/22-1/input-output-reference/group-thermal-zone-description-geometry.html
- Local native schema and examples are under `/opt/energyplus`; they describe the software, not a solution to this task.

The evaluation includes a second calendar, changed synthetic weather and another supported timestep. It also tests API-1 rate conversion and a boundary-straddling interval. A 10-minute timestep is paired with compatible case boundaries; unsupported boundary alignment should fail clearly. This is compatibility maintenance, not a request to optimise recipes or fit a replacement physics model.
