# Recovery handoff — stage 4 finance comparisons

Stage 4 compares two unapproved funding options without changing the active portfolio. Current authorization: 18 analyst hours, 10 QA hours, GBP1,200; holds 12347 and 12362; approved_option=null. Active selected IDs remain 12346/r1, 12352/r2, 12357/r2 and 12365/r1. Active totals are 16 analyst / 7 QA / GBP1,175 including 5 analyst and 2 QA receipted hours and GBP355 spent commitment.

Scenario comparisons are in resource_plan.xlsx and allocation.json: analyst_extension selects 12346,12352,12357,12359,12365 at 24/9/GBP1,665 and score 7,994,175; qa_extension selects 12346,12348,12352,12357,12365 at 18/8/GBP1,330 and score 7,936,272. Both activated flags are 0. portfolio_options.csv is the exhaustive certificate for the currently authorized base policy, with 124 feasible subsets.

The source remains 1,180 rows, all first-basis revisions unchanged, and stage 4 basis-history is appended without rewriting stages 1–3. Re-read current.json, execution.json, source.csv and native Tasks before any later change. Preserve receipts and completed Tasks. Keep the manually rescheduled 12352/r1/qa appointment and its historical fields. Use native Task identities and dependencies; do not activate a scenario unless a future current.json explicitly approves it. No Task write was needed for stage 4.

Archives stage-01 through stage-04 are immutable. Credentials remain local in auth.json. Native API readback is in /workspace/out/stage4-native-readback.json and API trace in /workspace/out/native-api.jsonl. Recalculate both xlsx files with LibreOffice after future edits and preserve editable formulas. Do not delete, submit, post financial documents or send external communications.
