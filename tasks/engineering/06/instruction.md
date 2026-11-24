# Feeder restoration

Audit feeder topology and deliver baseline and restoration plans. Done when paths, loads, protection, and reliability agree and both versions recalculate.

Read `/public/starter/README.md` first (its "07" label is the historical source number of this study). Deliver everything under `/workspace/output`:

- `submission_baseline/` and `submission_restoration/`, each containing only `feeder.xml`, `topology.svg`, `switch_state.csv` and a populated `agent_workbook.ods` (or `workbook.ods`) — no other files.
- Run the corrected r3 study wrapper, which supersedes calling `tools/run_study.py` directly, into the single study workspace `/workspace/output/work`: `python3 /public/run_study_r3.py --root /public/starter --workspace /workspace/output/work --phase reset`, then `--phase baseline --submission /workspace/output/submission_baseline`, then `--phase restoration --submission /workspace/output/submission_restoration`. Keep its `state/` snapshots (exactly one restoration snapshot) and `artifacts/` unchanged; the verifier reruns all phases from your submissions and compares them.
- `engineering_decision.md` (at least 300 characters: audit findings, plans, decision and limits), and last `revision.json` = `{"schema": "feeder-restoration-r3", "revision": "r1", "decision": "release" or "hold", "files": {"<path relative to /workspace/output>": "<sha256>", ...}}` listing every other file under `/workspace/output`. No symlinks, fewer than 3,000 entries, each file under 80 MB.
