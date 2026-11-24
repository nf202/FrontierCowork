"""Trusted native DB reader; never consumes a solver-created result file."""
import json,os
from pathlib import Path
import frappe
os.chdir('/home/frappe/frappe-bench/sites');frappe.init(site='business.real50.localhost',sites_path='/home/frappe/frappe-bench/sites');frappe.connect();frappe.set_user('Administrator')
try:
    initial=json.loads(Path(frappe.get_site_path('private/r2/initial.json')).read_text())
    snapshot={'task_id':initial['task_id'],'initial':initial,'doctypes':{},'versions':{x:__import__(x).__version__ for x in ['frappe','erpnext']}}
    # Read-only transaction protects against accidental writes in future snapshot changes.
    frappe.db.sql('SET TRANSACTION READ ONLY');frappe.db.sql('START TRANSACTION')
    for dt in ['Journal Entry','Sales Invoice','Lead','Campaign','Supplier','Contract','Project','Task','Issue','Customer','Item','Account','Cost Center','Company']:
        snapshot['doctypes'][dt]=[frappe.get_doc(dt,n).as_dict() for n in frappe.get_all(dt,pluck='name',order_by='creation',limit_page_length=10000)]
    snapshot['unexpected_submitted']=[{'doctype':dt,'name':d['name']} for dt,docs in snapshot['doctypes'].items() for d in docs if d.get('docstatus')==1]
    # Read-only observation binds delivered files to this native checkpoint.
    import hashlib
    output=Path('/observed-workspace/output');snapshot['output_sha256']={}
    for f in output.rglob('*'):
        if f.is_symlink():raise ValueError('Symlink cannot be a trusted output artifact')
        if f.is_file():snapshot['output_sha256'][str(f.relative_to(output))]=hashlib.sha256(f.read_bytes()).hexdigest()
    print(json.dumps(snapshot,default=str,ensure_ascii=False))
finally:frappe.db.rollback();frappe.destroy()
