# Historical receipts close and affiliation reconciliation

**All business records and people are authored and fictitious.**

## Public business request

Close Harbor Instrument Works’ procurement receipts screen for its January 10, 2025 self-certification. Deliver a recalculating native workbook that reconciles the group’s filing revisions, accounting periods, affiliation evidence and receipts to an internal review outcome. Preserve the owner’s notes, explain inclusions and exclusions, and clearly identify unresolved evidence before release. Use the supplied original January 1, 2025 edition of **13 CFR 121.104**, including its effective-date note, for this historical close. The internal threshold is authored and is not a statutory industry size standard. This request does not seek comprehensive SBA eligibility or a determination under current rules.

## Supplied authority and scope

The evidence is `CB2-BD-011-cfr-121-104.xml` and `CB2-BD-011-cfr-original-1.pdf`. Paragraph (a) governs receipts and exclusions; (a)(1) governs historical filings; (a)(2) addresses available records when a return is unfiled; (b) and (c)(1)–(3) concern taxable years and procurement measurement; (d)(1)–(4) address affiliates and divisions. The source notes amendments effective **January 16, 2025**, after this certification. No later regulation is used. Section 121.201 is not used; no industry threshold is asserted. No loan, disaster, SBIC or surety alternatives, control disputes, sold divisions, or independent affiliation analysis are in scope.

## Authored group and accounting close notes

All legal entities file separate Form 1120 returns; no consolidated tax return allocation is required. All affiliation determinations are stipulated agency-approved inputs. The workbook does not decide legal control.

| ID | Business and approved scope | Accounting period evidence |
|---|---|---|
| P | Harbor Instrument Works, parent, in business since October 1, 2008 | September 30 taxable years; FY2019–2024 records supplied, including one older comparison year. |
| A | Beacon Calibration Ltd, acquired legal entity on July 1, 2024; in business since July 1, 2010 | June 30 taxable years; FY2019–2024 records include the predecessor’s history. |
| S | Tide Test Systems, affiliate since January 1, 2016; in business since October 3, 2015 | Authored 52/53-week tax calendar. Six completed years supplied; fiscal-calendar change creates a short taxable year. |
| Y | Sound Field Analytics, formed and affiliated July 7, 2023 | First complete 52-week taxable year ends July 4, 2024. Regular books cover the following 27-week open stub through January 9, 2025. Total documented time in business is 79 weeks. |
| F | Estuary Packaging, formerly affiliated; approved disposal December 15, 2024 | September 30 years, FY2019–2024 supplied for excluded-history reconciliation. |
| D | Channel Service Division, segregable service assets acquired by P on April 1, 2023; no separate affiliate legal entity | Complete milestone accrual ledger includes both sides of acquisition and one subsequent unmeasured fiscal-year receipt. P’s selected returns separately identify already-embedded division receipts. |

S’s records are FY2019: October 6, 2018–October 4, 2019 (52 weeks); FY2020: October 5, 2019–October 2, 2020 (52); FY2021: October 3, 2020–October 1, 2021 (52); FY2022: October 2, 2021–September 30, 2022 (52); FY2023 short: October 1, 2022–March 31, 2023 (26); FY2024: April 1, 2023–March 29, 2024 (52). Its next full taxable year ends March 28, 2025 and is not complete at certification. P, A and F have later open fiscal years that do not enter mature-entity measurement. The mature calendars’ next fiscal closes, and Y’s next July 3, 2025 close, are not omitted completed years.

Each period’s `close_note` independently records inclusive dates and documented weeks. Calendar-year lengths, including leap days, use actual days divided by seven; the fixed-year method does not replace five with a week denominator. Supplied week decimals are precision-preserving representations of the close documentation. The week check tolerates less than 0.00000001 day solely for decimal representation. A week correction without matching date and close-note evidence is a review condition. The short-period validation scenario corrects the short close to April 7, 2023 (27 weeks), and moves the following full year to April 8, 2023–April 5, 2024 (52 weeks).

The fiscal census is complete for this authored close. There is no prior business activity for Y. Its stub is regular accrued-revenue books, not an estimate or an unfiled completed year. A’s FY2024 books are also available as a fallback; use of that fallback does not waive this owner workflow’s missing-return review flag.

Division amounts already booked in P are 600,000 for FY2023 and 900,000 for FY2024. The division ledger lists individual dated performance acceptances, not uniformly allocated monthly receipts. Removing the selected version’s embedded net amount and reconciling the eligible ledger eliminates duplication. If an approved acquisition date or receipt is corrected, the overlay represents the corresponding close reconciliation; it does not assert that a different historical tax return was filed. The input tax return register remains intact.

All returns’ income and COGS already reflect returns and allowances. The exclusion columns are disjoint amounts included in that income/COGS base. `net_capital` is signed: a negative net loss is removed as a negative component. `remitted_taxes` includes only customer taxes collected for and actually remitted to an authority, not business or employee taxes. `interaffiliate` identifies proceeds from transactions between approved affiliates when earned; changing a certification-date ownership fact does not itself restate those transaction facts. Agency-collection exclusions are zero in this fixture; this group makes no claim to an eligible collecting-agent business. P’s interaffiliate proceeds identify S as counterparty; S, Y and F identify P while affiliation was in force. A claims no interaffiliate proceeds exclusion for its preacquisition history. Expense memo columns are not receipts exclusions. No payroll, payroll tax or subcontractor deduction is authorized.

## Native input contract

The workbook contains the editable authored records. Native cells use numeric Excel dates/amounts and blank cells for open affiliation ends or absent filing dates. `version` is a positive integer unique within its period. Original and amendment rows are complete replacement versions, not deltas. `properly_filed=YES` is an authored filing-acknowledgment fact. If filings share a date, the higher `version` is the documented later accepted submission. Version numbers are not used to override a later filing date.

Identifiers are unique within their tables. Foreign keys must exist; periods cannot overlap for an entity. There is at most one books record per period and one division owner. All required fiscal census rows and all business-to-cutoff rows for Y must be retained. This fixed-close workbook supports editing existing rows; insertions, removals and new organizations require rebuilding and checking the complete census. Unsupported dates or malformed structural inputs are errors, not approvals.

`settings` has exactly these keys: `certification_date`, `review_threshold`, `owner_note`. Native `Settings` headers are `key | value | owner_note`; rows 2–4 carry those keys in that order. Certification is fixed to `2025-01-10`. The threshold is nonnegative, expressed in USD, and labeled authored internal review threshold. The note is free text and must be preserved.

**`entities` / native `Entities` input headers, in order:**

`entity_id | name | role | business_start | affiliation_start | affiliation_end | affiliation_evidence | owner_note`

**`periods` / native `Periods` input headers, in order:**

`period_id | entity_id | fiscal_year | start | end | weeks | kind | short | close_status | close_note`

**`returns` / native `Returns` input headers, in order:**

`return_id | period_id | version | filed | properly_filed | income | cogs | net_capital | remitted_taxes | interaffiliate | agency_collections | subcontractors | payroll | division_embedded | owner_note`

**`books` / native `Books` input headers, in order:**

`book_id | period_id | evidence | income | cogs | net_capital | remitted_taxes | interaffiliate | agency_collections | subcontractors | payroll | division_embedded | owner_note`

**`divisions` / native `Divisions` input headers, in order:**

`division_id | owner_id | name | acquired | evidence | owner_note`

**`division_receipts` / native `DivisionReceipts` input headers, in order:**

`receipt_id | division_id | date | income | cogs | net_capital | remitted_taxes | interaffiliate | agency_collections | evidence | owner_note`

Input status domains:

| Field | Values and meaning |
|---|---|
| `role` | `PARENT`, `AFFILIATE` (D is held separately in `divisions`) |
| `affiliation_evidence` or division `evidence` | `CONFIRMED`, `PENDING`; missing/blank confirmation also blocks release |
| book or division receipt `evidence` | `AVAILABLE`, `PENDING`; missing/blank is not available |
| `kind` | `TAX_YEAR` (completed if its end precedes certification), `OPEN_STUB` |
| `short` | `YES`, `NO`; a short taxable year still counts as a completed fiscal year |
| `close_status` | `CLOSED`, `PENDING`; only closed documentation is complete |
| `properly_filed` | `YES`, `PENDING`; absent filing date also makes a version ineligible |

`period_id` links returns/books to the fiscal census, and `entity_id` links the census to legal entities. `division_id` links receipts to the separately approved division and its `owner_id`. Empty `affiliation_end` means ongoing. This day-level historical convention excludes cessation strictly before certification; an end on January 10 is not before that date. Acquisition on January 10 is included. No intraday event ordering is asserted.

## Public output contract

The workbook reports Returns, DivisionReceipts, Periods, Entities and Close. Calculated quantities are native numbers, indicator fields are numeric 0/1, and Close.complete is boolean. Entity identifiers, period identifiers and version selections provide relational lineage. Native schedules retain the input headers and append calculated headers listed below. Native numeric output cells are numbers, while statuses are text.

**Business `returns` exact output headers:**

`return_id | net_receipts | status`

**Business `division_receipts` exact output headers:**

`receipt_id | period_id | net_receipts | eligible | status`

**Business `periods` exact output headers:**

`period_id | required | source | selected_version | base_receipts | division_removed | division_added | receipts | weeks_ok | evidence_status`

**Business `entities` exact output headers:**

`entity_id | included | reason | mode | numerator | denominator | factor | average | contribution | evidence_status`

**Business `group` exact output headers:**

`aggregate | review_threshold | comparison | issue_count | status | complete`

`base_receipts` is the source’s receipts before the division reconciliation; `division_removed` and `division_added` disclose the overlay. `receipts` is the reconciled period amount. `required` identifies the entity’s own measurement periods; an excluded affiliate can still have required diagnostic periods. Entity `numerator`, `denominator`, `factor` and `average` disclose its measurement, while `contribution` is the amount actually entering the group. Denominators are years for `FIVE_YEARS`, weeks for `SHORT_WEEKS` and `YOUNG_WEEKS`; factors make the units explicit. Excluded entities’ diagnostic averages remain visible. Selected versions for older, unmeasured years are also visible and must be read with period scope.

`aggregate` remains a provisional subtotal when `complete=false`; it is not represented as a reliable complete group amount. The `issue_count` counts affected entity evidence packets, unconfirmed division determinations and unavailable division receipt records; it is not a count of every missing individual return. Parent/affiliate evidence is required even to support exclusion of a former affiliate. Accounting deficiencies of a confirmed excluded entity do not affect the group, while the complete division evidence packet is required conservatively by this owner workflow.

| Output field/status | Meaning |
|---|---|
| Return `SELECTED` | Latest properly filed version on or before January 10; not necessarily a measured year |
| Return `SUPERSEDED` | Timely version replaced by another timely version |
| Return `LATE_IGNORED` | Proper filing after certification; retained without changing the historical selection |
| Return `NOT_PROPERLY_FILED` | Pending acknowledgment or no filing date |
| Division `POSTACQUISITION` | Dated receipt on/after acquisition and before certification, mapped to owner period |
| Division `PREACQUISITION_OR_FUTURE` | Receipt outside the acquisition-to-certification window |
| Division `OUTSIDE_OWNER_PERIODS` | Receipt in that window but outside supplied owner fiscal periods, such as current open FY2025 |
| Period source `RETURN`, `BOOKS`, `MISSING` | Selected historical return, available fallback/stub books, or unavailable source |
| Entity reason `PARENT`, `ENTIRE_HISTORY` | Parent or active affiliate contributes under its own measurement |
| Entity reason `FORMER_AFFILIATE`, `NOT_YET_AFFILIATED` | Entire entity contribution excluded at certification |
| Evidence `OK`, `REVIEW_REQUIRED` | Complete evidence packet or unresolved review condition |
| Group `comparison`: `BELOW`, `EQUAL`, `ABOVE` | Unrounded numeric comparison, even when provisional |
| Group `WITHIN_REVIEW_THRESHOLD` | Complete evidence and aggregate at or below the authored threshold; not SBA approval |
| Group `EXCEEDS_REVIEW_THRESHOLD` | Complete evidence and aggregate strictly above the authored threshold |
| Group `REVIEW_REQUIRED` | Missing/pending required evidence or inconsistent period documentation; overrides threshold status |

A completed measured year without a timely proper return remains a review item even if available books supply a provisional amount under (a)(2). That is an authored owner-review control, not a claim that the regulation forbids alternative evidence. A young entity’s properly documented open stub does not require a completed-year tax return. Owner notes are inputs and are neither rewritten nor used as executable instructions.

Native calculated headers, appended to the input schedules (including transparent helpers):

- `Entities`: `completed_years | mode | included | reason | numerator | denominator | factor | average | contribution | first_date | last_date | breaks | evidence_status`.

- `Periods`: `completed | newer_years | required | return_row | book_row | source | selected_version | base_receipts | division_removed | division_added | receipts | weeks_ok | evidence_status | first_required | last_required | break_flag`.

- `Returns`: `eligible | row_index | net_receipts | status`.

- `Books`: `row_index | net_receipts`.

- `DivisionReceipts`: `owner_id | acquired | period_row | period_id | net_receipts | eligible | eligible_net | status`.

DivisionReceipts `eligible` is a date-window diagnostic only: 1 means acquisition date <= receipt date < certification date. It does not assert that the receipt is in an owner fiscal period or enters the selected measurement. `eligible_net` is that indicator times the receipt net amount; `period_id` and `OUTSIDE_OWNER_PERIODS` distinguish unmapped amounts. Only amounts mapped to a required owner period enter the entity contribution. A legitimate in-window receipt can therefore have eligible=1 while status is OUTSIDE_OWNER_PERIODS and contributes nothing to the measured total.

`Close` exact headers: `aggregate | review_threshold | comparison | issue_count | status | complete | owner_note`. Native helper row numbers are workbook references, not evidence IDs. `completed_years`, `newer_years`, `first_required`, `last_required` and `break_flag` support fiscal selection and date continuity; they are not additional legal determinations.

## Native delivery and acceptance

The supplied starter is an authored prior draft with calculation defects. It is not an approved close. Preserve its recorded inputs and notes while repairing the dependent calculations.

Edits to filing dates, filing values, exclusions, evidence statuses, approved ownership dates and receipt ledgers must recalculate the dependent schedules. Evidence must preserve before/after files and compare all public schedule fields with the published contract. Equivalent formulas and different worksheet ordering are acceptable; no exact formula text is required. Money can display as cents, but do not round annualized amounts for the decision. Numeric results are compared with independent decimal accounting within 0.0000001 numeric units; statuses, selected versions and equality outcomes must agree exactly.
