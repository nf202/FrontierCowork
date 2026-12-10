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

For this task, group identity, source allocation and journal requirements are defined in /workspace/input/task_contract.md. Preserve every published allocation; negative amounts are not proof of refunds.
For this task, group identity, source allocation and journal requirements are defined in /workspace/input/task_contract.md. Preserve every published allocation; negative amounts are not proof of refunds.
For this task, group identity, source allocation and journal requirements are defined in /workspace/input/task_contract.md. Preserve every published allocation; negative amounts are not proof of refunds.
