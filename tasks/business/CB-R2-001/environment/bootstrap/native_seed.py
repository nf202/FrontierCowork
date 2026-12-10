"""Trusted ERP seed extension: disclosed sandbox aliases and native existing draft.
Run after standard seed.py, before public identity copies and initial snapshot.
"""
from pathlib import Path
import os,json,csv,datetime
import frappe
os.chdir('/home/frappe/frappe-bench/sites');frappe.init(site='business.real50.localhost',sites_path='/home/frappe/frappe-bench/sites');frappe.connect();frappe.set_user('Administrator')
try:
 P=Path(frappe.get_site_path('private/r2'));state=json.loads((P/'initial.json').read_text());scope=json.loads(Path('/task/native_scope.json').read_text());company=state['company']
 if not frappe.db.exists('Price List','Standard Selling'):frappe.get_doc({'doctype':'Price List','price_list_name':'Standard Selling','currency':'GBP','selling':1,'enabled':1}).insert()
 for year in ['2010','2011']:
  if not frappe.db.exists('Fiscal Year',year):frappe.get_doc({'doctype':'Fiscal Year','year':year,'year_start_date':year+'-01-01','year_end_date':year+'-12-31'}).insert()
 for name in ['Priority','Standard','Review']:
  if not frappe.db.exists('Customer Group',name):frappe.get_doc({'doctype':'Customer Group','customer_group_name':name,'parent_customer_group':'All Customer Groups','is_group':0}).insert()
 state['native_sales']={'income':frappe.get_all('Account',filters={'company':company,'root_type':'Income','is_group':0},pluck='name')[0],'receivable':frappe.get_all('Account',filters={'company':company,'account_type':'Receivable','is_group':0},pluck='name')[0],'cost_center':frappe.get_all('Cost Center',filters={'company':company,'is_group':0},pluck='name')[0]}
 for key in scope['customer_ids']:
  d=frappe.get_doc({'doctype':'Customer','customer_name':'Constructed source alias '+key,'customer_type':'Company','customer_group':'Standard','territory':'All Territories','customer_details':'Constructed sandbox alias for published CustomerID '+key+'; not a verified legal identity. Preserve human audit note.'}).insert();state['records']['customer_'+key]={'doctype':'Customer','name':d.name}
 item=frappe.get_doc({'doctype':'Item','item_code':'SOURCE-LINE','item_name':'Published observation line (non-stock sandbox)','item_group':'All Item Groups','stock_uom':'Nos','is_stock_item':0,'is_sales_item':1}).insert();state['records']['source_item']={'doctype':'Item','name':item.name}
 if scope['mode']=='invoice_drafts':
  entry=scope['records'][0];rr=list(csv.DictReader(open('/public/input/source.csv')));r=next(r for r in rr if r['InvoiceNo']==entry['InvoiceNo'] and r['CustomerID']==entry['CustomerID'] and r['Country']==entry['Country']);date=datetime.datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M').date().isoformat();sales=state['native_sales'];d=frappe.get_doc({'doctype':'Sales Invoice','customer':state['records']['customer_'+entry['CustomerID']]['name'],'company':company,'posting_date':date,'set_posting_time':1,'due_date':date,'currency':'GBP','conversion_rate':1,'selling_price_list':'Standard Selling','price_list_currency':'GBP','plc_conversion_rate':1,'debit_to':sales['receivable'],'is_pos':0,'update_stock':0,'remarks':state['task_id']+' source-invoice '+entry['invoice_key']+'\nMaintained employee draft: source is observational; no delivery or payment authorized.','items':[{'item_code':item.name,'description':'Constructed incomplete line from source_row='+r['source_row'],'qty':1,'rate':float(r['UnitPrice']),'income_account':sales['income'],'cost_center':sales['cost_center']}]}).insert();state['records']['initial_invoice']={'doctype':'Sales Invoice','name':d.name}
 frappe.db.commit();(P/'initial.json').write_text(json.dumps(state,indent=2));print(json.dumps({'native_scope_mode':scope['mode'],'customers':len(scope['customer_ids']),'initial_invoice':state['records'].get('initial_invoice')}))
except BaseException:frappe.db.rollback();raise
finally:frappe.destroy()
