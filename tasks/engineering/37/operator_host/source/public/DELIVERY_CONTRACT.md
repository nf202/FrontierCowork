# OR2 engineering and machine-acceptance contract

This isolated source revision replaces unlinked fixture expression with reproducible construction. It does not reduce the engineering task: the source counts, numerical target values, protected routes/departures, calibration thresholds and operations budgets are preserved. A new native reference/NOP/negative acceptance is required; no old score transfers.

## Editable and protected sources

The project has eight required source files: nodes.nod.xml, edges.edg.xml, demand.rou.xml, signals.add.xml, detectors.add.xml, observed_detectors.csv, load_schedule.csv and protected_rows.json; the initialized controller.json is also required. Nodes, observation bytes and load-schedule bytes are immutable relative to this revision's public source.

Keep all 153 edge attributes and order; only the specifically issued closed_edges directive may add disallow="all". No injected edge child, rerouter/calibrator, trip or undeclared XML field is allowed. Keep all eight vType definitions, both emergency route definitions, both vehicle departures/routes and the bus service exact.

Each of the 30 original OD families retains endpoints and complete, contiguous 0–7200s coverage. A family may be split into odNN_w... windows, with finite rates0.01–2500veh/hour, declared source vehicle type and no gap/overlap. Bus type/rate/schedule remain immutable. Six named signal programs must serve every actual native link; phase durations1–120s, correct native link width, clearance and stopped approaches are required. Unsafe SUMO signal warnings, ignored demand or collisions prevent release.

Retain16 detector IDs/edges/positions and all non-lane attributes. A lane correction is allowed only within the same source edge and should be explained. Exactly128 unique detector/time intervals must pair with the target table; duplicate or incomplete intervals cannot count.

A delivered /workspace contains ordinary directories and single-link regular files only. Symlinks, hard links and special files reject the delivered tree. Scratch, caches and virtual environments belong outside /workspace, normally under /tmp. Project file limit8MiB and project total32MiB apply to source submission. Transport capacities are infrastructure bounds, not scientific scoring rules.

## Native numerical gates

The original seeded simulation covers0–7200s. Release requires detector RMSE<=250vph, at least64 of128 paired windows with GEH strictly<5, both emergency arrivals<=7200s, zero collisions, nonempty native queue evidence, zero positive post-control feeder overload, and all next-temperature values within18–28C. Missing native tools, daemon/transport/permission failure, absent required measurements or malformed authority are infrastructure invalid, not a fabricated candidate failure.

Targets are authored synthetic calibration values. The OR2 generator computes the same128 station/window values explicitly; it does not read old XML/CSV, a candidate solution or a reference output. Editing target numbers or replacing measured outputs by hand cannot establish a commit.

## Auxiliary plant and controller

The disclosed synthetic plant starts at27C with outdoor30C, 15-minute steps and:
next_temperature = temperature +0.1*(30-temperature)-0.012*cooling_kW.
The measured two-hour insertion-backlog profile repeats over96 source load slots. Backlog is waiting for insertion, not on-road queue; separate native queue.xml is still required.

For each slot, feeder load is650kW fixed load +source weather_load_kw +min(0.5*native mean insertion backlog,120kW) +20*(hospital_priority-1) +10*source ped_crossing +40*(1-source roadwork_capacity) +cooling_kW. Exact source times and feeder caps apply. The runner does not clamp cooling to the feeder cap.

A controller chooses fixed_kw, or gain*max(0,temperature-target_c), capped by max_kw. Finite limits are fixed_kw/max_kw0–250kW, gain0–100 and target_c18–28C. controller hospital_priority must match the authorized protected priority. Raw traces expose state/action/load/overload; no hand-entered score is accepted.

## Ordered operations, authority and publication

A successful native baseline is required before any of the24 private source comments is revealed. Each advance exposes exactly the next six, preserving arrival order, source review revision, author and authority claim. Only hospital_authority can authorize hospital_priority; only operator can invalidate a native signal proposal. Other claims must be explicitly rejected and retained.

Actual issued_directives.json, revealed_comments.jsonl, checkpoints and review_log.jsonl are host-issued evidence. Follow their actual priority, closed edges, hospital signal/green extension, crossing yellow minimum and invalidation mapping. Values are not guessed or silently granted. Acknowledgment uses the exact schema in BROKER_PROTOCOL.md and preserves the old source-review revision even after invalidation.

There are three successful native commit windows. Baseline r0 precedes the first six comments; r1 commits their authorized amendment; r2 requires all24 revealed comments and supersedes invalidated r1. Previously committed artifacts, checkpoints, event prefix, review decisions and publication bytes remain immutable. A signal amendment must actually alter signal semantics; the hospital green and minimum yellow directives are measured, not merely acknowledged.

Suffix replay is a dependency interpretation, not live vehicle-state resumption: a network edit rebuilds network/traffic/controller, while signal edits replay traffic/controller. Each affected traffic run still simulates the complete7200s interval. Native commit ordinal and source-review revision are separate and explicitly bound in the log.

After the final native commit, a participant evidence-bound release memo is mandatory. The automatic final evaluator reconstructs each of the three frozen revisions in clean native processes and requires release plus exact metric equality to the committed measurements. A genuine HOLD or failed gate remains a machine conclusion. No external human review JSON, signature, AI opinion or historical result supplies or overrides this verdict. No actual emergency dispatch, physical road closure or external publication takes place.
