"""Public business rules, not hidden answers. Records come from nine owners."""
import datetime

RESOURCE_FILES={
 'intake':'intake_requests.json','custody':'archive_custody.json',
 'ownership':'review_owner_roster.json','capacity':'review_capacity_bookings.json',
 'exceptions':'risk_exception_register.json','quality':'quality_sample_orders.json',
 'retention':'records_retention_cases.json','disclosure':'disclosure_routing.json',
 'access':'evidence_access_grants.json'}

def decisions(resources,known_releases):
 """One responsibility work item per independent source record.

 Inputs are operational records with separate owners/lifecycles. Their native
 tasks depend on the relevant existing publication gates. Nothing changes FTS.
 """
 if set(resources)!=set(RESOURCE_FILES):raise ValueError('Missing independent responsibility input')
 out=[]
 for kind,data in resources.items():
  if data.get('origin')!='constructed_business_record' or not data.get('owner'):raise ValueError('Undisclosed business input')
  seen=set()
  for row in data['records']:
   ident=row['id'];releases=row['releases']
   if ident in seen or not releases or len(set(releases))!=len(releases):raise ValueError('Duplicate/missing record identity')
   seen.add(ident)
   if not set(releases)<=set(known_releases):continue # Do not use undelivered FTS records.
   date=datetime.date.fromisoformat(row['due']);priority='Medium';hours=1;reason=''
   if kind=='intake':
    ready=row['accepted'] is True;hours=row['review_hours'];priority=row['priority'];reason='accepted_work_order' if ready else 'intake_not_accepted'
   elif kind=='custody':ready=row['sealed'] is True and row['checksum_verified'] is True;reason='custody_verified' if ready else 'custody_exception'
   elif kind=='ownership':ready=row['assigned'] is True and row['conflict_declared'] is False;reason='accountable_owner' if ready else 'owner_or_conflict_unresolved'
   elif kind=='capacity':ready=row['available_minutes']>=row['required_minutes'];hours=row['required_minutes']/60;reason='capacity_booked' if ready else 'capacity_shortfall'
   elif kind=='exceptions':ready=row['open_findings']==0;priority='High' if row['severity']=='high' else 'Medium';reason='risk_cleared' if ready else 'risk_findings_open'
   elif kind=='quality':ready=row['observed_checks']>=row['required_checks'] and row['failed_checks']==0;reason='quality_evidence_sufficient' if ready else 'quality_gap'
   elif kind=='retention':ready=row['classification_confirmed'] is True;date=datetime.date.fromisoformat(row['review_by']);reason='retention_review_recorded' if ready else 'retention_classification_pending'
   elif kind=='disclosure':ready=row['audience']=='internal_review' and row['redaction_reviewed'] is True;reason='internal_route_only' if ready else 'disclosure_route_unapproved'
   elif kind=='access':ready=row['grant_active'] is True and row['scope']=='internal_evidence_review';reason='review_access_active' if ready else 'review_access_missing'
   if type(hours) not in (int,float) or hours<=0 or priority not in ['Low','Medium','High']:raise ValueError('Invalid work allocation')
   out.append({'resource_id':kind,'record_id':ident,'owner':data['owner'],
               'subject':'B23 responsibility '+kind+' '+ident,'release_ids':list(releases),
               'status':'Working' if ready else 'Pending Review','reason':reason,
               'priority':priority,'due':date.isoformat(),'expected_time':hours})
 return out
