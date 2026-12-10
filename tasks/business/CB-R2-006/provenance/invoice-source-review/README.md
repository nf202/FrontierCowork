# Retail006 source projection independent review

Status: **accepted_with_conditions for sources only**. 14492 checks scan the full541909-row original table and verify54 complete InvoiceNo groups/1225 lines against both raw and cleaned originals and every existing stage snapshot. There are44 ordinary identifiers and10 C-prefix cancellation identifiers. Three duplicate-looking extra lines are preserved.

The publisher defines InvoiceNo as a transaction identifier. These are reconstructed complete published transaction units, not original invoice/credit-note documents. One dataset and one source family remain; original invoice documents and accepted effective resources remain0. No cancellation-to-original relation, settled refund, tax, shipment or inventory fact is invented. UnitPrice is sterling according to publisher metadata; dates carry no timezone.

Exact existing eight-field CC BY4.0 permission scope carries conditionally; a future package must retain the antecedent rights evidence/mapping, creator/DOI/CC BY link, snapshot date and modification notice. Product Description remains excluded.

Actual stage rows are704 for stages1–2,1180 for3–7 and1225 for8–10. Existing broad source_record union summaries must not be used as actual early delivery counts. No task/runtime/model/feature acceptance is granted.
