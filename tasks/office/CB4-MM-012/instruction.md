# Natural-gas gross-net restatement and source-scope audit

An independent publishing team is preparing an evidence appendix using the historical U.S. natural-gas flow for 2024. The source is real; this commission, management policies, draft claims and correction tickets are authored benchmark material. None of the national amounts is a company forecast or a procurement recommendation.

Prepare `/workspace/output/review.xlsx` and `/workspace/output/decision-note.docx`. Read the real source PDF/PNG and its retained text; use the authored records in case.json and starter.xlsx. No internet or communication is needed.

## Rules

1. Original source observations: enter the printed numerical values and requested direction/scope codes in Source. Numbers use the unit printed in the source. Separate nested nodes, complementary classifications and distinct storage directions. The preserved original text is available; no particular perception tool is mandated.

2. Select the greatest numeric revision that is APPROVED and effective on or before Settings cutoff. Every record is a full replacement. Retain proposed, superseded and future rows. No implicit approval is inferred from a later timestamp.

3. All derived calculations must remain live when an existing approved record amount changes or the cutoff is moved from day 20 to day 25. These independent continuation changes do not alter published historical source values.

4. Published values are independently rounded preliminary observations. Preserve them; do not force zero residuals or relabel balancing/unaccounted terms as measured physical losses. Different scopes may be simultaneously valid. This task reviews an internal publication, not investment, legal or tax advice.

5. TURNOVER is additions plus withdrawals; NET_STORAGE is signed contribution, not absolute turnover. Storage-share denominator is published consumption. Production stages are nested. Supply bridge includes dry production, imports, supplemental fuels, withdrawals, exports, additions and balancing item with source directions.

6. Only qualifier ALL is in scope. NET on TURNOVER, GROSS on NET_STORAGE and PHYSICAL_LEAK on residual are unsupported interpretations: status QUALIFIER HOLD even if the number happens to match. Do not infer physical loss from balancing item. Amount metrics allow multiplier 1 only; fraction metrics STORAGE_SHARE/DRY_YIELD/MARKET_YIELD allow 1 or 100. Apply QUALIFIER HOLD before UNIT HOLD.

7. For valid scope/unit calculate expected value to four decimals, signed delta from issued value and REVIEW when absolute delta exceeds 0.00005, otherwise RETAIN. Rows under QUALIFIER HOLD or UNIT HOLD are not calculated: their Expected value and Signed correction are 0 placeholders and add nothing to the summary corrections. EDIT HOLD rows keep their calculated expected value and signed correction, and the summary correction sums are the absolute Signed corrections of all rows in the appendix. A REVIEW may be published only if its approved editorial ticket is accepted; otherwise EDIT HOLD. Keep gross and net figures side by side; never add them into one storage KPI. The summary reports ready rows, held rows and sum of absolute numeric corrections by appendix, with amounts and fractions in separate columns.

## Structured native deliverables

Retain starter sheet names, IDs, row order and all input fields in Records, Items, Tickets (if present), Budgets (if present) and Settings. Source answers and Metrics values are blank for you to fill. Source facts are the printed quantities/codes requested, not editable business assumptions. Resolve current records by the declared rule; do not overwrite the archive. You may add helper sheets/columns. Record helper columns are optional, but all Decisions and Summary columns must be correct. Populate Metrics from source observations and the declared metric definitions. All derived output values must be live native spreadsheet formulas, including after the two published continuation classes. No macros/external links or hidden network dependencies.

Source amounts/ratios are unrounded internally unless a rule says otherwise. Decisions may display six decimals while retaining full numeric precision. Money is USD. A zero numeric placeholder under a HOLD means no approved publishable value, not a claim that the physical quantity is zero. All explicit public status codes are case-sensitive ingestion values. For source facts, categorical codes are exactly those named in the source question.

The editable Word handover must contain two native tables, one using the Decisions headers and one the Summary headers from case.json. Data must match the baseline workbook; row order may differ by unique item/section ID. Decimal formatting is flexible but retain at least six significant digits for unrounded fractions/deltas. Include at least 70 words of clear prose explaining held items, measurement boundaries, source vintage and the difference between real source material and authored review records. Free prose is presence-checked, not exact-text scored. Headings and citation prose need not match a reference string.

The verifier checks original input preservation, source facts, every metric and decision, the Word numeric/structured agreement, and independent LibreOffice recalculations after changing an existing approved amount or cutoff. It does not certify which perception tool was used. This is a file/API task, not a GUI-operation task. SOURCE_ATTRIBUTION.md documents the publication, reuse scope and logo-only derivative. Do not publish this as a real customer's request.
