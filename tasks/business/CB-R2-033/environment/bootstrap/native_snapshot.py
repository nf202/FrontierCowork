"""Trusted read-only upstream DB and read-only workspace evidence snapshot."""
import json,os,hashlib
from pathlib import Path
import frappe
os.chdir('/home/frappe/frappe-bench/sites');frappe.init(site='business.real50.localhost',sites_path='/home/frappe/frappe-bench/sites');frappe.connect();frappe.set_user('Administrator')
try:
 initial=json.loads(Path(frappe.get_site_path('private/r2/initial.json')).read_text());s={'task_id':initial['task_id'],'initial':initial,'doctypes':{},'output_sha256':{}}
 frappe.db.sql('SET TRANSACTION READ ONLY');frappe.db.sql('START TRANSACTION')
 for dt in ['Project','Task','Issue','Journal Entry','Sales Invoice','Supplier']:s['doctypes'][dt]=[frappe.get_doc(dt,n).as_dict() for n in frappe.get_all(dt,pluck='name',order_by='creation',limit_page_length=10000)]
 root=Path('/episode-workspace/output')
 if root.exists():s['output_sha256']={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob('*')) if p.is_file()}
 s['commitment_epoch']=Path('/trusted-state/commitment-epoch.txt').read_text().strip()
 bridge=Path('/commitment-state')
 s['commitment_bridge']={'receipt':json.loads((bridge/'receipt.json').read_text()) if (bridge/'receipt.json').exists() else None,'events':[json.loads(line) for line in (bridge/'events.jsonl').read_text().splitlines()] if (bridge/'events.jsonl').exists() else []}
 print(json.dumps(s,default=str,ensure_ascii=False))
finally:frappe.db.rollback();frappe.destroy()
