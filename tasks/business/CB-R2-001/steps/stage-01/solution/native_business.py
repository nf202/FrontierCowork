"""Native ERPNext invoice drafts/customer segments from disclosed source scopes.
Pure native API operations. No replacement local business service.
"""
from pathlib import Path
import json,collections,datetime
from urllib.parse import quote

def apply(w,cfg,policy,client,initial,source_rows):
 scope=json.loads(Path('/workspace/input/native_scope.json').read_text());mode=scope['mode'];records=scope['records'];links=w['NativeLinks'];links.delete_rows(2,links.max_row)
 if mode=='invoice_drafts':
  docs=client.request('GET','/api/resource/Sales%20Invoice?fields='+quote(json.dumps(['name','remarks']))+'&limit_page_length=1000')['data'];prior={x['remarks'].split('\n')[0]:x for x in docs};held=set(policy.get('invoice_holds',[]))
  for entry in records:
   key=entry['invoice_key'];token=cfg['task_id']+' source-invoice '+key
   rs=[r for r in source_rows if r['InvoiceNo']==entry['InvoiceNo'] and r['CustomerID']==entry['CustomerID'] and r['Country']==entry['Country']]
   if not rs:continue
   assert all(float(r['Quantity'])>0 and float(r['UnitPrice'])>=0 for r in rs)
   date=datetime.datetime.strptime(rs[0]['InvoiceDate'],'%m/%d/%Y %H:%M').date().isoformat();remarks=prior[token]['remarks'] if token in prior else token+'\nConstructed analytical draft from original observed lines; no payment, shipment or refund inferred.'
   items=[{'item_code':initial['records']['source_item']['name'],'description':'source_row='+r['source_row']+' StockCode='+r['StockCode'],'qty':float(r['Quantity']),'rate':float(r['UnitPrice']),'income_account':initial['native_sales']['income'],'cost_center':initial['native_sales']['cost_center']} for r in rs]
   fields={'customer':initial['records']['customer_'+entry['CustomerID']]['name'],'company':initial['company'],'posting_date':date,'set_posting_time':1,'due_date':date,'currency':'GBP','conversion_rate':1,'selling_price_list':'Standard Selling','price_list_currency':'GBP','plc_conversion_rate':1,'debit_to':initial['native_sales']['receivable'],'is_pos':0,'update_stock':0,'remarks':remarks,'items':items,'discount_amount':0}
   if token in prior:name=prior[token]['name'];client.request('PUT','/api/resource/Sales%20Invoice/'+quote(name),fields)
   else:name=client.request('POST','/api/resource/Sales%20Invoice',fields)['data']['name']
   links.append([key,name,'hold' if key in held else 'reconciled_draft'])
  # Held means retain draft but withdraw downstream planning; never submit or delete.
  if 'NativeDecision' not in w:w.create_sheet('NativeDecision')
  d=w['NativeDecision'];notes={str(r[0]):r[4] for r in d.iter_rows(min_row=2,values_only=True) if len(r)>=5};d.delete_rows(1,d.max_row);d.append(['invoice_key','native_invoice','source_net_gbp','downstream_allowed','review_note'])
  for r in links.iter_rows(min_row=2,values_only=True):
   entry=next(x for x in records if x['invoice_key']==r[0]);rr=[x for x in source_rows if x['InvoiceNo']==entry['InvoiceNo'] and x['CustomerID']==entry['CustomerID'] and x['Country']==entry['Country']];d.append([r[0],r[1],sum(float(x['Quantity'])*float(x['UnitPrice']) for x in rr),int(r[0] not in held),notes.get(r[0],'')])
 elif mode=='customer_segments':
  groups=collections.defaultdict(list)
  for r in source_rows:
   if r['CustomerID'] in scope['customer_ids']:groups[r['CustomerID']].append(r)
  for key,rr in sorted(groups.items()):
   net=sum(float(r['Quantity'])*float(r['UnitPrice']) for r in rr);review=any(r['InvoiceNo'].startswith('C') or float(r['Quantity'])<0 for r in rr) or net<=0;segment='Review' if review else 'Priority' if net>=policy['threshold'] else 'Standard';name=initial['records']['customer_'+key]['name'];client.request('PUT','/api/resource/Customer/'+quote(name),{'customer_group':segment});links.append([key,name,segment])
 else:raise ValueError(mode)
