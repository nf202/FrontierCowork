# Native ERPNext + LibreOffice

The native ERPNext service is `http://backend:8000`. `/workspace/auth.json` contains a task-restricted API key. Administrator/database credentials, evaluator code, snapshots and reference solutions are not mounted into this container. `/workspace/initial.json` lists native company, account, cost-centre and seeded record names. `/workspace/schema.json` is the actual installed DocType field schema.

```python
from client import NativeClient
c = NativeClient('/workspace/auth.json', '/workspace/out/native-api.jsonl')
c.request('GET', '/api/resource/Journal%20Entry?fields=["name","docstatus"]')
c.request('POST', '/api/resource/Journal%20Entry', {...})
c.request('PUT', '/api/resource/Journal%20Entry/NAME', {...})
```

`client.py` is a generic HTTP transport to the real product; it contains no task transitions or business answers. Standard Frappe REST applies. Document fields/mandatory links are validated by ERPNext. Use URL encoding for spaces. Lists of permitted native document types and edit rights are in `initial.json`. This role can create/edit drafts only, with no submit/cancel/delete or setup-manager permission. `schema.json` includes Journal Entry and child accounts, Sales Invoice and its items, Lead, Campaign, Supplier, Contract, Project and Issue.

LibreOffice is installed in the same solver image. Use `/workspace` for editable native workbooks, `libreoffice --headless` for conversion, and the Python `native_calc` module where appropriate. Do not export a CSV and call it a preserved editable workbook. All input source files retain their published amount, date and identifier strings; supplemental policies are labeled constructed.

For the Rushmoor commission, each `(source_id, transaction_no_as_published)` is a reconciliation group. Do not deduplicate transactions with several published cost centres. Preserve every source row as an expense-side Journal Entry Account row, with `user_remark` set to `source_id:source_record` for stable lineage. Use the mapped cost centre and expense account; a positive amount is a debit and a negative amount is a credit. One clearing row balances the group. Put source ID and transaction ID anywhere in the Journal Entry `user_remark`; prose may vary. Amounts include irrecoverable VAT and must not be reverse-calculated into VAT-exclusive numbers. A negative publication is not evidence of a refund. All results remain draft: this is a sandbox reconciliation, not authorization of real payment.
