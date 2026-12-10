# Source attribution and reconstruction

Online Retail. Daqing Chen. UCI Machine Learning Repository.
DOI: https://doi.org/10.24432/C5BW33
Publisher: https://archive.ics.uci.edu/dataset/352/online+retail
License: Creative Commons Attribution 4.0 International, https://creativecommons.org/licenses/by/4.0/

Source snapshot retained in the 2026-10-29 source collection; raw and cleaned file hashes are
recorded in source_record.json and each invoice projection. Reconstruction snapshot: 2026-11-01.
Changes: retain the reviewed eight fields, exclude Description, add logical CSV source_row locators,
and group every published line for the selected original InvoiceNo. Exact raw field strings,
unknowns and duplicate-looking rows are preserved. These views are reconstructed transaction
units, not original invoice PDFs. One dataset remains one source family.

Internal commission, initial partial workbook, resource/approval policies, human feedback,
staged delivery and ERPNext sandbox state are constructed. Candidate sale/cancellation links
are analytical hypotheses; no settled refund, payment, inventory or shipment is asserted.
UnitPrice is sterling per publisher schema; dates supply no timezone. The source license does
not confer software or branding rights. Bounded field permission and evidence mapping:
provenance/invoice-source-review/review.json and rights-evidence-map.json.
