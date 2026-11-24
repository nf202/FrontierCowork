"""Independent operational preparation inputs; no stock release, shipment or lab order."""
import itertools,json,math
from pathlib import Path
FILES={'laboratory':'laboratory-capability.json','courier':'courier-service-windows.json','storage':'cold-space-allocation.json','personnel':'specimen-preparation-delegation.json','budget':'laboratory-budget-reservation.json','custodian':'evidence-retention-instructions.json'}
HEADERS=['lot','known_expected_packs','minimum_aliquot_packs','lab','route','staff','required_litres','reserved_litres','cost_gbp','budget_gbp','remaining_gbp','gate','native_task']
def load(root):return {k:json.loads((Path(root)/n).read_text()) for k,n in FILES.items()}
def feasible(r,lot,expected):
 need=r['custodian']['lots'][lot];allocation=r['storage']['lots'][lot];budget=r['budget']['lots'][lot];options=[]
 for lab,route,staff in itertools.product(r['laboratory']['labs'],r['courier']['routes'],r['personnel']['people']):
  if expected is None or expected<need['minimum_packs'] or need['release_to_prepare'] is not True:continue
  if not lab['active'] or need['assay'] not in lab['assays'] or need['matrix'] not in lab['matrices']:continue
  if route['status']!='available' or route['destination']!=lab['id'] or route['lot']!=lot:continue
  if route['arrival_hour']>lab['intake_close_hour'] or route['departure_hour']<need['earliest_ready_hour']:continue
  if route['temperature_max_c']>need['max_temperature_c'] or allocation['temperature_max_c']>need['max_temperature_c']:continue
  litres=need['minimum_packs']*need['litres_per_pack']
  if allocation['reserved_litres']<litres or allocation['available'] is not True:continue
  if not staff['active'] or lot not in staff['lots'] or 'prepare_internal_evidence_plan' not in staff['permissions'] or staff['qualification']!=lab['required_preparer']:continue
  cost=lab['fee_gbp']+route['fee_gbp']
  if budget['state']!='reserved' or lab['id'] not in budget['eligible_labs'] or cost>budget['cap_gbp']:continue
  options.append([lot,expected,need['minimum_packs'],lab['id'],route['id'],staff['id'],litres,allocation['reserved_litres'],cost,budget['cap_gbp'],budget['cap_gbp']-cost,'ready_internal_preparation'])
 return options

def plan(r,lot,expected,last=False):
 choices=feasible(r,lot,expected)
 if choices:return sorted(choices)[-1 if last else 0]
 need=r['custodian']['lots'][lot];budget=r['budget']['lots'][lot]
 return [lot,expected,need['minimum_packs'],None,None,None,need['minimum_packs']*need['litres_per_pack'],r['storage']['lots'][lot]['reserved_litres'],0,budget['cap_gbp'],budget['cap_gbp'],'blocked_internal_preparation']
def valid(r,row,expected):
 if len(row)!=12 or any(type(row[i]) not in [int,float] or not math.isfinite(row[i]) for i in [2,6,7,8,9,10]):return False
 if row[1] is not None and (type(row[1]) not in [int,float] or not math.isfinite(row[1])):return False
 return row in feasible(r,row[0],expected) if row[-1]=='ready_internal_preparation' else row==plan(r,row[0],expected)
