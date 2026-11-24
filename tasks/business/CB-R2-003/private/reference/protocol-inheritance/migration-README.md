# CB-R2-003 — 国家销售看板局部修图

This Harbor task uses LibreOffice Calc. Read instruction.md for the standing request and steps/ for the staged delivery configuration.

Source: Online Retail; Daqing Chen; DOI 10.24432/C5BW33; https://archive.ics.uci.edu/dataset/352/online+retail; CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ Genuine observations are retained; internal commissions, policies, inherited work and reviewer messages are explicitly constructed. See source_record.json, context_map.md and rights.md for source scope and attribution.

Run the task through Harbor with this directory as the task path. The oracle control in solution/ checks native solvability; it is not a target-model score. tests/ and per-stage tests use isolated verifier payloads. Environment build and application configuration are under environment/.

Expected artifacts: analysis.xlsx, dashboard.pdf, dashboard.png, handoff.md. Native business state is independently snapshotted where ERPNext applies. reset_report.json and review.md record the exact verified revision and review scope; private/reference/ and private/validation/ retain supporting evidence.

Visual task acceptance uses two gates: Harbor reward is only the mechanical calculation/editability gate. Independently review the actual submitted and freshly rendered chart using private/visual-review-rubric.md, then run private/visual_acceptance.py with an artifact-bound reviewer record. Without independent visual review, overall_reward is null and status pending. Wrong units or category mapping must receive overall_reward0 even when the mechanical reward is1. See private/visual-review-status.json.

Current construction and bounded corrections are independently accepted; see review.md. No current-version model success or duration is inferred from deterministic controls.
