# Service and data contract

## Inputs and supported changes

`inputs/july.json` is schema 2. This release supports 2025-07-01 through 2025-07-14 inclusive; the EnergyPlus RunPeriod uses that same window. A local-standard clock is used everywhere, no daylight savings and no UTC conversion. `weekdays` uses Python Monday=0. Date overrides replace the specified zone's usual open/close rule; `null` closes that zone. Nonempty periods are half-open `[open, close)` within one day. At least one minute is open. Supported native timesteps are 10, 15 and 30 minutes, and opening/closing or pre-cooling boundaries must be divisible by that timestep. The commissioned service accepts within-day pre-cooling (`open >= precool_minutes`); reject a cross-midnight pre-cooling case clearly rather than silently shortening its lead time. Feedback may modify the calendar without modifying geometry, design loads, weather or the numerical engine.

The renderer must produce occupancy schedules matching the case and the following fixed recipes. `continuous` uses its 24 C setpoint all day. `scheduled` starts the occupied setpoint exactly `precool_minutes` before opening and keeps it until closing; otherwise it uses the setback setpoint. The process gains use occupancy, not the cooling schedule. Both rooms exchange heat through the paired partition. Heating stays at 15 C. Changes outside commissioned records, injected actuators or bypassed native simulation are outside this release.

## Commissioned model records and two native modes

`case.model` selects a commissioning JSON. Schema 1 and schema 2 express the same initial building. Schema 1 has zone equipment lists, watt capacities and adjacent surface pairs. Schema 2 has stable equipment assets, space equipment references, zone inventory references, typed interzone links and unit-bearing terminal capacities. Zone inventory references are audit membership for the same physical assets; they do not create extra equipment. An equipment asset may appear in several records of the same zone, but contributes its physical gain exactly once. Its location must resolve to one zone; conflicting zone ownership is an error. A referenced missing asset or unknown unit is an error. All assigned assets use their owning zone's occupied schedule. The paired partition link is reciprocal: both named surfaces exchange heat with one another, with their existing material construction and geometry.

Power and capacities accept W, kW and Btu/h; use 1 Btu/h = 0.2930710701722222 W. Fractions and stable IDs are consequential. Schema 2 `spaces` and `boundary_links` are arrays; IDs and array ordering may differ. Equivalent renamed IDs, reordered arrays or reordered inventory maps must compile the same physical ownership. The native template keeps the envelope/infiltration structure while the compiler fills commissioned equipment, adjacency, cooling limits and schedules. Preserve native editable IDF outputs, not only equivalent report numbers.

For each recipe run `demand` mode with unlimited ideal cooling capacity, then `installed` mode with each zone's specified total cooling capacity and no cooling flow-rate limit. These are independent terminal limits, not a shared central capacity. Demand describes the equipment sizing request; installed mode reveals occupied temperature under the commissioned terminal capacity. The facility planning limit is a separate limit on coincident demand. Heating remains unlimited and humidity controls remain None. `build_model(case, recipe, root, mode='demand')` must remain callable. Both model schemas must be usable through the same command by selecting `case.model`.

## Normalized intervals and adapters

`read_sql(path, case)` and `read_legacy(path)` return a list of dictionaries with these keys:

| Key | Meaning |
|---|---|
| `start` | ISO local-standard interval start, without timezone |
| `zone` | `Archive` or `Preparation` |
| `minutes` | actual positive interval duration |
| `cooling_j` | positive thermal cooling energy delivered to that zone during the interval |
| `temperature_c` | zone mean air temperature for that interval |

The normalized rows must be finite, unique by `(start,zone)`, sorted by `(start,zone)`, nonoverlapping and cover the commissioned window for both zones with its requested timestep. SQL import selects the weather run, excluding warmup and unrelated environments, and the native zone-timestep frequency only. Hourly reports deliberately coexist in the same SQLite database. Do not use dictionary numeric IDs as stable identities or combine native average-rate and summed-energy variables as if they were interchangeable.

API 1 is a versioned flat CSV contract with columns `ending_local,zone,interval_minutes,cooling_w,temperature_c`. Its ISO timestamp is the interval END; subtract `interval_minutes`. Convert W to interval joules with `W * minutes * 60`. Input row order is unspecified. Exact duplicate interval keys, overlapping intervals, invalid durations, unknown zones and nonfinite numbers are errors. A legacy file may contain a shorter diagnostic window; validate complete aligned room pairs across that window. The fixture under `compat/` is independently constructed for adapter regression and is not native building truth.

API 2 is the native EnergyPlus 22.1 SQLite output. Check the dictionary's `KeyValue`, `Name`, `Units`, `Type` and `ReportingFrequency`. Native `Time` keys are not timestamps. In this pinned SQLite export, first-day rows include `(Hour=0,Minute=15)` for 00:15 and `(Hour=1,Minute=0)` for 01:00. Form the interval end from the calendar date plus these hour/minute fields, then subtract its native interval duration. Midnight can use Hour=24 on the previous simulation day. Respect native environment and warmup fields. Native zone-timestep dictionaries can reference Time rows whose IntervalType is -1; use dictionary frequency and check duration/coverage rather than assuming that field alone selects zone output. The cooling energy and average rate must obey `energy_J = rate_W * interval_seconds` within native precision.

## Report and aggregation

`report.json` has schema 2, `case_id`, `revision`, `source_digest`, `recipes` with metrics below under each recipe's `demand` and `installed` keys, and `recommendation`. Native artifacts live under `continuous__demand`, `continuous__installed`, `scheduled__demand` and `scheduled__installed`. Each `intervals.csv` contains the normalized columns above, while `hourly.csv` has `start,cooling_kwh` for each of the 336 consecutive facility hours (both zones combined).

| Metric | Exact meaning |
|---|---|
| `cooling_kwh` | sum of interval thermal joules divided by 3,600,000 |
| `electricity_estimate_kwh` | thermal kWh divided by the case's constant COP estimate |
| `cost_estimate_usd` | sum of estimated electrical energy times the local tariff applying during each interval |
| `coincident_peak_kw` | maximum simultaneous sum of both rooms' average interval cooling rates in kW |
| `occupied_discomfort_dh` | sum over both rooms and occupied interval duration of distance outside the case comfort band, in Celsius degree-hours |

Hourly cooling energy must conserve interval energy. Tariff and occupancy conditions apply to the interval's actual local time, not a shifted export label. An interval crossing an hour, opening, closing or tariff boundary must be allocated by duration overlap; temperature and cooling rate are treated as constant within that exported interval. The native commissioned steps align with calendar boundaries, but legacy data may cross a boundary.

Choose the lowest installed-mode estimated-cost recipe whose demand-mode `coincident_peak_kw` satisfies `capacity_limit_kw` and whose installed-mode `occupied_discomfort_dh` satisfies `comfort_limit_dh`; ties use lexical recipe name. If neither qualifies, use `review_capacity` and still deliver all four runs. The planning capacity limit concerns delivered thermal demand, not simulated compressor electric power. A compliant facility peak alone cannot establish that each zone terminal can hold temperature. Constant-COP electricity/cost values are planning estimates, not metered electricity.

Metrics must match a fresh native replay within 0.2% relative or 1e-4 absolute (larger bound); temperatures within 0.01 C; timestamps, calendars, identities, units, coverage and recommendation exactly. These tolerances permit native floating-point variation, not hourly rebinning or stale results.

## Release integrity

`source_digest` is SHA256 of canonical case JSON (`json.dumps(case, sort_keys=True, separators=(',',':'))` UTF-8), a NUL byte, exact template bytes, a NUL, exact weather bytes, a NUL, exact selected commissioning-model bytes, a NUL, exact `thermal_release.py` bytes. Preserve the exact release-time main source as `source/thermal_release.py` inside each release, so a draft remains auditable if code changes before the final release. `manifest.json` contains `source_digest` and a `files` map from every shipped report/native/CSV/source relative path to its SHA256 (exclude the manifest itself). All paths must remain inside the release. A manifest must not advertise partial outputs. Source or input changes require a rebuild; a missing/truncated artifact invalidates cached completeness. Same-input clean reruns must reproduce numerical content; native logs may contain wall-clock dates.

Editable: `thermal_release.py` and helper/test source you add, plus delivery outputs. Keep provided input assets immutable. All source needed for `python3 thermal_release.py --case ... --output ...` must remain in the workspace. If you add runtime helper modules, preserve their exact source files under each release's `source/` directory at the same relative paths and include them in its manifest; final snapshots must match the maintained runtime code. Test files can remain outside release snapshots. Evaluation imports adapters, exercises malformed/duplicate and differently ordered records, and starts native runs from maintained source in a clean location. Merely changing local tests, report numbers, SQLite or logs cannot establish correctness.

Declare your regression command in `delivery/regressions.json` as an object with an `argv` array beginning with `python3`, for example `{"argv":["python3","-m","unittest","-v","test_regressions.py"]}`. It runs from the workspace root with a 60-second limit under the same unprivileged identity. Document what it tests in `delivery/RELEASE.md`. Runtime reruns then use only the exact Python source set preserved in the final release; test-only files are not runtime dependencies.
