# Context map

These are invoice/cancellation observations in GBP, not cash, stock or profit. Negative values and C-prefixed invoices do not prove a paid refund or identify the original sale. Missing CustomerID stays unknown; no real customer name is inferred.

original source rows → keyed full-source reconciliation → real ERPNext Sales Invoice drafts → native draft references and held/allowed decisions → separate handoff.xlsx planning reserve.

Raw observations remain distinct from constructed requirements, sandbox identities and operational decisions. Follow the current public contract and staged source visibility; do not infer an actual enterprise transaction from a public observation.
