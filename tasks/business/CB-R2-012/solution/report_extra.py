"""Fresh report additions. Reference construction; no old workbook or API writes."""
def add(w,cfg,rows,initial=None,source_rows=(),scope=None):
 mode=cfg['mode'];e=w['Evidence']
 if mode=='tiers':
  q=w.create_sheet('ThresholdComparison');q.append(['invoice_key','tier_500','eligible_500_gbp','tier_1000','eligible_1000_gbp'])
  for i,x in enumerate(rows,2):
   q.append([x[0]])
   for col,amount,threshold in [('B','C',500),('D','E',1000)]:
    q[f'{col}{i}']=f'=IF(Evidence!D{i}="unknown","unknown_customer",IF(LEFT(Evidence!C{i},1)="C","cancellation",IF(Evidence!G{i}<=0,"nonpositive",IF(Evidence!G{i}>={threshold},"priority","standard"))))'
    q[f'{amount}{i}']=f'=IF(OR({col}{i}="priority",{col}{i}="standard"),Evidence!G{i},0)'
  q=w.create_sheet('CustomerReport');q.append(['customer_id','native_customer','source_net_gbp','review_evidence','suggested_segment'])
  for i,key in enumerate(scope['customer_ids'],2):
   rr=[r for r in source_rows if r['CustomerID']==key]
   net=sum(float(r['Quantity'])*float(r['UnitPrice']) for r in rr)
   flag=int(any(r['InvoiceNo'].startswith('C') or float(r['Quantity'])<0 for r in rr))
   q.append([key,initial['records']['customer_'+key]['name'],net,flag,f'=IF(OR(D{i}=1,C{i}<=0),"Review",IF(C{i}>=Policy!$B$2,"Priority","Standard"))'])
 elif mode=='capacity':
  q=w.create_sheet('CapacityComparison');q.append(['group_key','scenario_40h_observations','scenario_24h_observations'])
  for i,x in enumerate(rows,2):
   q.append([x[0],f'=IF(OR(Evidence!D{i}=0,Evidence!G{i}=0),"",INT(40*3600/Evidence!G{i}))',f'=IF(OR(Evidence!D{i}=0,Evidence!G{i}=0),"",INT(24*3600/Evidence!G{i}))'])
  a=w.create_sheet('ScenarioBoundary');a.append(['scope','independent_full_capacity_scenarios']);a.append(['execution_authorized',False]);a.append(['simultaneous_capacity_total',None])
