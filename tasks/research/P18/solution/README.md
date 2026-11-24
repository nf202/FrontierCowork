Rebuild baseline and scenario from the frozen inputs:
/usr/bin/python3 /work/out/pipeline.py --input-dir /work/input --output-dir /work/out

After editing Policy!B2 and Policy!B3 in scenario/analysis.ods, save and run:
/usr/bin/python3 /work/out/refresh.py --input-dir /work/input --output-dir /work/out --mode scenario

The scenario refresh leaves all baseline files unchanged. An initial build uses scenario_policy.json; subsequent builds retain the current workbook policy. Native formulas drive eligibility, rank and plotted_mean. The refresh script reads the current policy, rebuilds from frozen observations, opens Calc with macros/external updates disabled, recalculates and saves, then updates the editable Word table and embedded chart and exports PDF through Writer. All sources, scripts and dependencies are within this handoff and the pinned image. analysis.sqlite is an optional audit database, not required of other implementations.
