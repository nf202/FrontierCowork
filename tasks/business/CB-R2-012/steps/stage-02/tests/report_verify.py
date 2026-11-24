"""Independent expected comparisons and read-only customer references."""
import math

def equal(a,b):
 if b is None:return a in (None,'')
 if type(b) in (int,float):return type(a) in (int,float) and math.isfinite(a) and math.isclose(a,b,abs_tol=1e-7,rel_tol=1e-10)
 return type(a)==type(b) and a==b

def indexed(sheet,headers,expected,ck,prefix):
 raw=list(sheet.iter_rows(min_row=2,values_only=True));got={r[0]:r for r in raw}
 ck(prefix+':headers',list(next(sheet.iter_rows(max_row=1,values_only=True)))[:len(headers)]==headers)
 ck(prefix+':population',len(raw)==len(got)==len(expected) and set(got)==set(expected))
 return got

def verify_comparison(w,cfg,rows,policy,ck,prefix):
 mode=cfg['mode'];expected={}
 if mode=='tiers':
  for x in rows:
   values=[];net=x[4]+x[5]
   for threshold in (500,1000):
    tier=('unknown_customer' if x[3]=='unknown' else 'cancellation' if x[2].startswith('C') else 'nonpositive' if net<=0 else 'priority' if net>=threshold else 'standard')
    values += [tier,net if tier in ('priority','standard') else 0]
   expected[x[0]]=values
  got=indexed(w['ThresholdComparison'],['invoice_key','tier_500','eligible_500_gbp','tier_1000','eligible_1000_gbp'],expected,ck,prefix+':threshold')
 elif mode=='capacity':
  for x in rows:expected[x[0]]=[math.floor(h*3600/(x[4]/x[3])) if x[3] and x[4] else None for h in (40,24)]
  got=indexed(w['CapacityComparison'],['group_key','scenario_40h_observations','scenario_24h_observations'],expected,ck,prefix+':capacity')
  a=w['ScenarioBoundary'];ck(prefix+':independent_scenarios',a['B1'].value=='independent_full_capacity_scenarios' and a['B2'].value is False and a['B3'].value is None)
 else:return
 for key,values in expected.items():ck(prefix+':comparison:'+key,key in got and len(got[key])>=len(values)+1 and all(equal(a,b) for a,b in zip(got[key][1:],values)))

def verify_customer(w,spec,initial,policy,ck,prefix='customer_report'):
 expected={}
 for key in spec['native_scope']['customer_ids']:
  rows=[r for r in spec['native_rows'] if r['CustomerID']==key]
  net=sum(float(r['Quantity'])*float(r['UnitPrice']) for r in rows)
  flag=int(any(r['InvoiceNo'].startswith('C') or float(r['Quantity'])<0 for r in rows))
  group='Review' if flag or net<=0 else 'Priority' if net>=policy['threshold'] else 'Standard'
  expected[key]=[initial['records']['customer_'+key]['name'],net,flag,group]
 got=indexed(w['CustomerReport'],['customer_id','native_customer','source_net_gbp','review_evidence','suggested_segment'],expected,ck,prefix)
 for key,values in expected.items():ck(prefix+':'+key,key in got and len(got[key])>=5 and all(equal(a,b) for a,b in zip(got[key][1:],values)))
