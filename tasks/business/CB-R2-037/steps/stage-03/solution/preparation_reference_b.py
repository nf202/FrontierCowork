"""Independent feasibility derivation, not calling the grader predicate."""
def choose(r,lot,expected):
 custody=r['custodian']['lots'][lot];cold=r['storage']['lots'][lot];fund=r['budget']['lots'][lot];need=custody['minimum_packs']*custody['litres_per_pack'];valid=[]
 if expected is not None and expected>=custody['minimum_packs'] and custody['release_to_prepare'] is True and cold['available'] is True and cold['reserved_litres']>=need and cold['temperature_max_c']<=custody['max_temperature_c'] and fund['state']=='reserved':
  for route in reversed(r['courier']['routes']):
   if route['lot']!=lot or route['status']!='available' or route['temperature_max_c']>custody['max_temperature_c'] or route['departure_hour']<custody['earliest_ready_hour']:continue
   for lab in reversed(r['laboratory']['labs']):
    if lab['id']!=route['destination'] or not lab['active'] or custody['assay'] not in lab['assays'] or custody['matrix'] not in lab['matrices'] or route['arrival_hour']>lab['intake_close_hour'] or lab['id'] not in fund['eligible_labs']:continue
    cost=sum([route['fee_gbp'],lab['fee_gbp']])
    if cost>fund['cap_gbp']:continue
    for person in reversed(r['personnel']['people']):
     if person['active'] and lot in person['lots'] and person['qualification']==lab['required_preparer'] and 'prepare_internal_evidence_plan' in person['permissions']:
      valid.append([lot,expected,custody['minimum_packs'],lab['id'],route['id'],person['id'],need,cold['reserved_litres'],cost,fund['cap_gbp'],fund['cap_gbp']-cost,'ready_internal_preparation'])
 if valid:return valid[0]
 return [lot,expected,custody['minimum_packs'],None,None,None,need,cold['reserved_litres'],0,fund['cap_gbp'],fund['cap_gbp'],'blocked_internal_preparation']
