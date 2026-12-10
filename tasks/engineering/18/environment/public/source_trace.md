# Source trace ledger

This ledger records the public ALE and OSWorld anchors used to design the task;
it contains no evaluator, gold artifact, or expected answer.

S20-A ALE sumo_urban_am_peak_calibration; S20-B ALE 2d_drawings_to_3d_bridge_model; S20-C OSWorld2-T103; S20-D ALE aerospace_low_thrust_trajectory/OSWorld2-T053.

## Observable operations

Parse mixed network/routes, calculate train-road conflict windows, audit site datum/vertices, reconcile the full frame timeline, checkpoint, and replay the late timetable suffix.

## Independent failure mechanisms retained

Malformed traffic wiring or duplicate IDs, moved/incorrect geometry, discontinuous state history, and static mask/timetable after a late restriction.


### Resolved source records

* **S20-A / ALE `sumo_urban_am_peak_calibration`**: `_sources/ale/tasks/engineering/sumo_urban_am_peak_calibration/task_card.json:1-30`, `_sources/ale/tasks/engineering/sumo_urban_am_peak_calibration/main.py:1-260`, and `_sources/ale/tasks/engineering/sumo_urban_am_peak_calibration/scripts/verify_submission.py:1-220`. Steps 1-4 repair mixed route/TLS/vType wiring, run traffic, reconcile detector/trip outputs, and replay timetable. Failure: malformed network, duplicate IDs, empty output, or mismatch.
* **S20-B / ALE `2d_drawings_to_3d_bridge_model`**: `_sources/ale/tasks/engineering/2d_drawings_to_3d_bridge_model/task_card.json:1-30`, `_sources/ale/tasks/engineering/2d_drawings_to_3d_bridge_model/main.py:1-300`, and `_sources/ale/tasks/engineering/2d_drawings_to_3d_bridge_model/scripts/score_outputs.py:1-250`. Steps 5-8 preserve survey datum, build refuge geometry, export native/interoperable model, and render fixed views. Failure: moved site or wrong feature dimension.
* **S20-C / ALE `aerospace_low_thrust_trajectory`**: `_sources/ale/tasks/engineering/aerospace_low_thrust_trajectory/task_card.json:1-35`, `_sources/ale/tasks/engineering/aerospace_low_thrust_trajectory/main.py:1-300`, and `_sources/ale/tasks/engineering/aerospace_low_thrust_trajectory/scripts/score_outputs.py:1-260`. Steps 9-12 preserve continuous state/control history, checkpoint restart, and time-indexed inspection evidence. Failure: discontinuous state or terminal-only array.
* **S20-D / OSWorld2-T103/T053** is recorded in `reviews/osworld_source_tasks.json` (202-step CAD and 1,158-frame moving-mask trajectories). Failure: static route/mask misses a moving train or defect.

