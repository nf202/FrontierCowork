# Native ERPNext transport

Use client.NativeClient('/workspace/auth.json','/workspace/output/native-api.jsonl'). GET/POST/PUT /api/resource/<DocType>/<URL-encoded name>. GET list accepts fields and limit_page_length. Actual field schemas and initial names are in schema.json/initial.json. Role has only task-specific create/read/write; no submit/cancel/delete. Workflow uses POST /api/method/frappe.model.workflow.apply_workflow, payload doc (JSON serialized fetched Supplier) and action. Native read-only authorization cannot be edited by this role.
