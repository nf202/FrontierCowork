# Capital forecast handover

You are preparing a capital monitoring handover for a fictional college. The accounting records and office request are authored; the28-sheet model and its rules are the Department for Education's real CFFR2026 v1.7. This is a scoped capital exercise, not a completed regulatory submission or an actual college forecast.

Complete the supplied native workbook and deliver:
- `/workspace/output/capital-return.xlsx`
- `/workspace/output/board-note.docx`

Keep all28 original worksheets in their original relative order, their original reporting formulas and descriptive labels. Extra helper worksheets/files are allowed. Do not replace the financial statements with a small summary workbook. Use the original input areas for the transactions below. The `User Template` sheet is explicitly available for workings. Source v1.7 adds rows not reflected in every user-guide row number: follow current **sheet section labels**, not an obsolete row offset. In particular, AUC closing balance is Investing Inputs278, investments269, land/buildings229, equipment243, retentions298. Fin Stat56 is surplus including disposal gains;148 is the cash-flow starting surplus before other gains.

## Evidence and the forecast

Read the two CSVs and the official guidance excerpts. Posted August2025–March2026 actuals are closed: retain the workshop additions and retention withholding already in the starter, opening balances and monthly operating inputs. Do not erase or redate them when a forecast changes. For forecast events use approved, nonwithdrawn records. A `Superseded by` link replaces that record; a later withdrawn or draft record does not replace a still-approved record. Review every CSV record in a table on `User Template` with unique headers `Record ID`, `Decision`. Decisions may be `accepted`, `superseded`, `draft`, or `withdrawn` (case/spacing variants and the supported equivalents `included`, `replaced`, `not approved`, `cancelled` are accepted). Record order and table position are free. Preserve the actual IDs; do not omit excluded records.

These are the fictional college's explicit accounting policies for this exercise, not additional DfE rules:

- All CSV money is GBP. The official model and your handover figures are **GBP000**. Keep full calculation precision; readable currency formatting is your choice. All month dates are calendar month ends. Forecast horizon is August2025–July2026.
- Opening unrestricted cash is1000GBP000 and the asset already held for sale is20GBP000; the opening I&E reserve is1020GBP000. The original starter has these inputs. Monthly operating receipts200GBP000 and cash operating costs180GBP000 are already entered; there are no operating debtor/payable movements, loans or leases in this scoped case.
- Workshop invoices are AUC additions. Recognise each approved invoice in its accounting month; pay the amount net of its retention in that month. Transfer the **entire workshop cost accumulated through completion** from AUC to Land & Buildings on the approved completion date. Depreciate it straight line over240months starting the next calendar month. Pay half of the total workshop retention one calendar month after completion; the other half is due outside this horizon. Do not treat retention payments as another asset addition.
- Library invoices are AUC additions and remain AUC throughout the horizon. Their retention is not paid during the horizon. The library grant is received on the CSV date, is noncurrent deferred capital grant liability, and is not amortised before completion. Cash not yet spent on recognised eligible library capital cost is restricted. Each GBP of eligible library capital cost consumes one GBP of the grant until exhausted; restricted cash excludes amounts already classified as a current liability, and this case has no such duplicate current-liability classification. Do not infer a cash grant receipt from the informational `% Grant Funded` input alone.
- IT devices become Equipment in the invoice month. No retention applies. Depreciate over60months starting the next calendar month. A withdrawn alternative must not change the approved amount.
- The old asset is already in Assets Held for Sale at the opening date. Record its disposal on the CSV date, gross consideration as supplied and NBV20GBP000. June cash collection is the editable receipt control below; collect the remainder in July. The outstanding sale debtor is entirely due within one year. Disposal gain is gross consideration less NBV; it is not a cash receipt. Do not count the sale twice.
- All other capital, grant, debt, lease, tax and working-capital events are zero or absent. Do not invent unspecified transactions to balance the forecast.

## Editable forecast controls and continuation

Keep these three existing `User Template` controls at the stated cells. They are the only scenario-driver inputs the evaluator changes; populate E10 and E11 from the selected evidence. E12 is the given collection assumption.

| Cell | Meaning | Baseline | Change used in evaluation |
|---|---|---:|---|
| E10 | Approved April workshop invoice, GBP |derive from the selected approved invoice|105000 in `cost_and_completion`|
| E11 | Approved workshop completion date, Excel date |derive from the selected approved completion evidence|2026-07-31 in `cost_and_completion`|
| E12 | June disposal cash receipt, GBP |15000|20000 in `sale_collection`|

Each scenario starts from your baseline workbook. After native recalculation the forecast asset cost, transfer, depreciation, retention release, debtor and cash reporting must follow the changed inputs. Posted actuals and unrelated events stay fixed. Ordinary formulas and/or native spreadsheet calculations are sufficient; no external script or network is run. The evaluation does not require global optimisation. **The Word note describes baseline only and is not refreshed in continuation scenarios.**

## Handover and checks

On `User Template`, provide a native table with the unique headers `Month`, `AUC`, `Buildings`, `Equipment`, `Retentions`, `Unrestricted cash`; one row for each month2025-08 through2026-07. Values are GBP000. Supported month representations are a native Excel date, YYYY-MM, YYYY-MM-DD, abbreviated month plus four-digit year (Aug 2025), or full month plus four-digit year (August 2025). These results must agree with the original model reports after recalculation. Column order, table position and extra helper columns are unrestricted. Empty rows within a table are ignored. Single-column notes are not data records; a following table begins at its own header row.

The Word note must include a native two-column summary table (`Metric`, `GBP000`): year-end AUC, year-end land and buildings, year-end equipment, year-end retention liability, year-end unrestricted cash, minimum monthly unrestricted cash, year-end deferred capital grant, and total asset sale cash receipts. Use these machine-readable metric labels (case and whitespace do not matter): `Year-end AUC`, `Year-end land and buildings`, `Year-end equipment`, `Year-end retention liability`, `Year-end unrestricted cash`, `Minimum unrestricted cash`, `Year-end deferred capital grant`, `Total asset sale receipts`. Optional GBP000/£000 suffixes are accepted. The supported aliases are: `closing` or `year end` for `year-end`; `land & buildings` for `land and buildings`; `minimum monthly` for `minimum`; `capital grant liability` for `deferred capital grant`; `asset sale cash receipts` for `asset sale receipts`; and `Year-end cash (unrestricted)` for `Year-end unrestricted cash`. Other explanatory wording is free outside this factual table. The amount header may be GBP000, GBP 000 or £000. Use at least three decimal places where needed: the Word value tolerance is0.0005GBP000, matching ordinary rounding to three decimals. Excel underlying values use0.00001GBP000 tolerance. Finite negative values are allowed when correct; a missing value is not zero.

Explain the selected/superseded evidence, completion and retention timing, why disposal gain differs from cash, and the impact of advance grant cash. Narrative quality is reviewed independently and has no hidden word/phrase gate. Clearly label the authored case and cite DfE CFFR2026 guidance. No claim of official approval.

Machine checks compare scoped monthly original model results, the reconciliation table, evidence decisions, closed inputs, original formula preservation, and baseline Word figures. Formula function-name case and harmless leading whitespace after`=` are equivalent; quoted text and reference meaning remain significant. Native source errors outside the published result dependency closure are retained and are not scored. See`source-provenance.md` for the precise engineering limitation. Whole-workbook absence of Excel errors is **not** required. No screenshot, fixed colour, print layout, font or unsupported UI behaviour is used as a hidden requirement.
