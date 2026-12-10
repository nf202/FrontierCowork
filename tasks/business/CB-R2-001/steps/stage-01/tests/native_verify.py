"""Trusted native business invariants; source rows and expected scope read privately."""
from pathlib import Path
import json,collections,math
from line_identity import line_identity

def verify(w,spec,state,ck):
 scope=spec['native_scope'];rows=spec['native_rows'];initial=state['initial'];db=state['doctypes'];cfg=spec['schema'];pol=spec['policy'];links=list(w['NativeLinks'].iter_rows(min_row=2,values_only=True));lookup={str(x[0]):x for x in links if x[0] is not None}
 def approx(x,y):return math.isclose(float(x),float(y),abs_tol=1e-5,rel_tol=1e-8)
 ck('no_submitted_native_documents',not state.get('unexpected_submitted'))
 if scope['mode']=='invoice_drafts':
  expected=[];held=set(pol.get('invoice_holds',[]));decision_rows=[r for r in w['NativeDecision'].iter_rows(min_row=2,values_only=True) if any(x is not None for x in r)];decision={str(r[0]):r for r in decision_rows if r[0] is not None}
  for entry in scope['records']:
   rr=[r for r in rows if r['InvoiceNo']==entry['InvoiceNo'] and r['CustomerID']==entry['CustomerID'] and r['Country']==entry['Country']]
   if not rr:continue
   key=entry['invoice_key'];expected.append(key);token=cfg['task_id']+' source-invoice '+key;matches=[d for d in db['Sales Invoice'] if (d.get('remarks') or '').split('\n')[0]==token];ck('native_unique_invoice:'+key,len(matches)==1)
   if len(matches)!=1:continue
   doc=matches[0];net=sum(float(r['Quantity'])*float(r['UnitPrice']) for r in rr);ck('native_invoice_draft_customer:'+key,doc['docstatus']==0 and doc['company']==initial['company'] and doc['customer']==initial['records']['customer_'+entry['CustomerID']]['name'] and not doc.get('update_stock'))
   source={str(r['source_row']):r for r in rr};identified=[(line_identity(x.get('description')),x) for x in doc['items']];lines={identity[0]:item for identity,item in identified if identity is not None};ck('native_original_line_keys:'+key,len(doc['items'])==len(lines)==len(source)==len(rr) and set(lines)==set(source))
   ck('native_original_qty_rate:'+key,all(k in lines and approx(lines[k]['qty'],r['Quantity']) and approx(lines[k]['rate'],r['UnitPrice']) and lines[k]['item_code']==initial['records']['source_item']['name'] and line_identity(lines[k]['description'])==(k,str(r['StockCode'])) for k,r in source.items()));ck('native_source_amount:'+key,approx(doc['net_total'],net) and approx(doc['grand_total'],net))
   ck('native_link:'+key,key in lookup and lookup[key][1]==doc['name'] and lookup[key][2]==('hold' if key in held else 'reconciled_draft'))
   d=decision.get(key,());ck('native_downstream_decision:'+key,len(d)>=5 and d[1]==doc['name'] and approx(d[2],net) and d[3]==int(key not in held))
  ck('no_extra_native_invoice',len(db['Sales Invoice'])==len(expected));ck('native_link_coverage',len(links)==len(lookup)==len(expected) and set(lookup)==set(expected));ck('native_decision_coverage',len(decision_rows)==len(decision)==len(expected) and set(decision)==set(expected) and all(len(r)>=5 for r in decision_rows))
 else:
  for key in scope['customer_ids']:
   rr=[r for r in rows if r['CustomerID']==key];net=sum(float(r['Quantity'])*float(r['UnitPrice']) for r in rr);review=any(r['InvoiceNo'].startswith('C') or float(r['Quantity'])<0 for r in rr) or net<=0;group='Review' if review else 'Priority' if net>=pol['threshold'] else 'Standard';name=initial['records']['customer_'+key]['name'];matches=[d for d in db['Customer'] if d['name']==name];ck('native_customer_segment:'+key,len(matches)==1 and matches[0]['customer_group']==group and key in lookup and lookup[key][1]==name and lookup[key][2]==group)
  ck('native_customer_coverage',len(links)==len(lookup)==len(scope['customer_ids']))
 prev=Path('/trusted-state/before.json') if spec['stage']==1 else Path('/trusted-state/stage-'+str(spec['stage']-1)+'.json');ck('prior_native_state_available',prev.exists())
 if prev.exists():
  old=json.loads(prev.read_text())['doctypes']
  for dt,note in [('Sales Invoice','remarks'),('Customer','customer_details')]:
   cur={d['name']:d for d in db[dt]};ck('native_identity_note:'+dt,all(d['name'] in cur and (d.get(note) or '') in (cur[d['name']].get(note) or '') for d in old[dt]))
