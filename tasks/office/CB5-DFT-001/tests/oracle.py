"""Independent procurement/funding oracle, NOT a rewrite of the public DfT model."""
from decimal import Decimal as D
from copy import deepcopy

def evaluate(case,probe=None):
 selected={}
 for r in case['records']:
  rid,field,revision,status,effective,amount=r
  if status=='APPROVED'and effective<=case['cutoff']and(field not in selected or revision>selected[field][2]):selected[field]=r
 audit={r[0]:r[3].lower()if r[3]in['DRAFT','WITHDRAWN']else'future'if r[4]>case['cutoff']else'accepted'if selected[r[1]][0]==r[0]else'superseded'for r in case['records']}
 prices={k:D(str(selected[k][5]))for k in ['Diesel single','Diesel double','Electric single','Electric double']}
 if probe and probe['id']=='manufacturer-price':prices['Electric single']=D(str(probe['value']))
 inputs={'I- Bus Costs':dict(zip(['H15','H16','H17','H18'],prices.values())),'I- User Proforma':{'H16':2026,'H17':2,'H70':2026,'H71':1,'H56':17,'H61':42000,'E36':'Private','E37':'Public','E85':'Private','E86':'Public','H50':'Private','H99':'Private','H118':'Private'}}
 inputs['I- Bus Costs']['H30']=2026;bridge=[]
 for year,col in [(2026,'AD'),(2027,'AE')]:
  delivery=case['deliveries'][str(year)];single=delivery['single'];double=delivery['double'];cost=single*prices['Electric single']+double*prices['Electric double'];grant=D(str(selected['Bus grant '+str(year)][5]))
  if probe and probe['id']=='grant-amendment'and year==2026:grant=D(str(probe['value']))
  local=D(str(delivery['local_public_bus']));private=cost-grant-local;infra=D(str(case['infrastructure']['cost']))if year==2026 else D(0);ig=D(str(selected['Infrastructure grant 2026'][5]))if year==2026 else D(0);il=D(str(case['infrastructure']['local_public']))if year==2026 else D(0);ip=infra-ig-il
  vals={20:single,21:double,27:cost,31:grant,36:private,37:local,76:infra,80:ig,85:ip,86:il}
  for row,v in vals.items():inputs['I- User Proforma'][col+str(row)]=v
  bridge.append([year,cost,grant,local,private,infra,ig,il,ip])
 return {'audit':audit,'inputs':inputs,'bridge':bridge,'selected':{k:r[0]for k,r in selected.items()}}
