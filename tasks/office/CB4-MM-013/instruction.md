# Archival proof production release with approved correction tickets

A fictional archival reprint team is working from the United States Government Printing Office Style Manual of 1928, printed pages 2–3. The historical marked proof/legend is genuine. The commission, normalized excerpt transcriptions, production schedule, invoices and approvals are authored. This is not a recovered historical customer job or a claim about present typography practice.

Prepare `/workspace/output/review.xlsx` and `/workspace/output/decision-note.docx` plus `/workspace/output/proof.docx`. The real marked proof PDF/PNG, legend, extracted original text, author-created native excerpt file, case.json and starter.xlsx are under `/workspace/input`. No network or actual payment is required.

## Rules

1. Resolve each item to the highest APPROVED numeric revision effective on or before Settings cutoff. Each record fully replaces the earlier record. Proposed and future-effective records remain visible and do not apply. The source is a dated snapshot, not a live directory.

2. Process items in the listed priority order. Source answers must reflect the original visible chart; retain original accessible text/alternate descriptions and distinguish unsupported relations. Public codes in the source questions are ingestion values.

3. Derived workbook outputs must remain live when an approved numeric operational value changes or the cutoff advances to day 25. Each change is tested independently against the submitted baseline. These changes do not modify the historical publication.

4. Use the genuine 1928 proof and legend to classify each selected mark using FORMAT, SMALLCAPS, DELETE, INSERT, CASE, REPLACE, TRANSPOSE, SPELL, ROMAN, STET or QUERY. Classify by the mark actually drawn, read against the legend: a caret with marginal letter(s) or word(s) is INSERT even when the inserted letter repairs a misspelling; SPELL is reserved for a figure or abbreviation marked to be spelled out in words (for example a circled numeral). FORMAT here is the heading instruction; its actual native treatment comes from the mark. The author-created starter-proof.docx contains isolated transcription excerpts keyed by correction ID, not a facsimile or a complete corrected original. Only selected marked changes are in scope; all unrelated source typography is excluded.

5. For STET use CANCELLED with no work/cost and preserve the original words. For QUERY use QUERY HOLD with no work/cost; a question mark supplies no corrected amount. For other source codes, Apply authorized<>1 means AUTH HOLD; otherwise implement the real mark in output/proof.docx. Acceptance received controls release, not permission to perform the authorized work.

6. One compositor processes authorized edits in Items order. Start=max(Ready hour, prior performed end), duration and fee come from Rates by true mark code; end=start+duration. No work is scheduled for CANCELLED/QUERY HOLD/AUTH HOLD. Performed work is RELEASED if Acceptance received=1 else ACCEPTANCE HOLD, with the fee incurred in either case. A held acceptance still occupies compositor time.

7. The worksheet records mark code, revision, start/end, status and cost. Summary by edition shows released edits, unresolved holds (excluding CANCELLED), incurred cost and READY only when no unresolved hold remains. Do not delete the phrase protected by stet or invent a replacement for the queried fine.

8. The output proof must retain all fourteen correction IDs and their excerpt text. Implement only authorized scoped marks, preserving unapplied excerpts and their baseline formatting. For P01 apply the printed heading type size/style; for P02 apply native small-caps only to It does; for P12 remove italic from superiority. Do not flatten the proof to images. Continuation tests recalculate the workbook only; the Word note/proof are checked against baseline records.

## Structured native delivery

Retain Source/Records/Items/Settings/Rates/Decisions/Summary names and IDs and the input row order. Preserve input records and contracted rates; optional Resolved/helpers may be changed or extended. Populate Source correction codes from the genuine marks. For the invoice task, populate ArtifactChecks using the supplied native artifact, not invoice assertions. Use native formulas for version selection, scheduling/payment decisions and totals so the operational amount/cutoff continuations recompute. Source interpretation may be entered as constants. No macros, external workbook links, image-only tables or hidden network dependencies.

Word handover needs a title, at least 70 words explaining exceptions, original-source versus authored-evidence boundaries and production/payment conclusions, plus native tables whose headers match Decisions and Summary. Match workbook baseline data by unique IDs; order/decimal formatting can differ. Exact prose/citation wording is not graded. Money may use decimal or thousands formatting. For native proof, selected characters and run formatting are assessed; equivalent run splitting and ordinary whitespace/apostrophe variations are allowed. Do not apply unspecified marks elsewhere in these scoped transcriptions.

Automatic verification checks source interpretation, all structured results, original inputs, the native proof or artifact assessment, editable Word numeric agreement and independent LibreOffice workbook continuations. Free prose receives a presence check, not a meaning score. These are file/API tasks; no specific GUI or perception method is asserted. The genuine 1928 publication is public-domain historical government material, while job records and native excerpts are authored. See SOURCE_ATTRIBUTION.md.
