"""Public observation sampling and scoped dual-attestation authorization."""
import csv,hashlib,json
from pathlib import Path
FIELDS=['source_row','FHRSID','BusinessTypeID','BusinessType','RatingValue','RatingDate','LocalAuthorityCode','SchemeType','NewRatingPending','Scores_Hygiene','Scores_Structural','Scores_ConfidenceInManagement']
SIGN_FIELDS=['attestation_id','FHRSID','purpose','signer_id','policy_id','source_sha256','decision','signed_at']
EVIDENCE_HEADERS=FIELDS+['workflow_state','decision_reason','native_supplier','rfq_blocked','po_blocked','source_eligible','assessment_count','approval_count','independent_pair','authorized','source_sha256','policy_id']
ATTEST_HEADERS=SIGN_FIELDS+['validation_reason','valid','independent_opposite']
AUDIT_HEADERS=['FHRSID','authority_code','scheme','source_sha256','policy_id','decision_reason','assessment_count','approval_count','independent_pair','authorized','native_supplier','workflow_state','rfq_blocked','po_blocked']
HOLD_NOTE='HUMAN_HOLD: compliance reviewer suspended this candidate pending conflict evidence; later attestations do not release this hold or replace earlier approval history.'
def choose(pop,inherited=None):
 if inherited is not None:
  by={r['FHRSID']:r for r in pop};assert all(by[r['FHRSID']]==r for r in inherited);return inherited,{r['FHRSID']:['inherited_workflow_candidate'] for r in inherited}
 selected={};reasons={}
 def add(label,pred):
  rr=sorted((r for r in pop if pred(r)),key=lambda r:int(r['FHRSID']))
  if rr:r=rr[0];selected[r['FHRSID']]=r;reasons.setdefault(r['FHRSID'],[]).append(label)
 for value in ['4','5']:add('FHRS_'+value,lambda r,v=value:r['SchemeType']=='FHRS' and r['RatingValue']==v and r['NewRatingPending']=='False' and all(r[k] for k in ['RatingDate','Scores_Hygiene','Scores_Structural','Scores_ConfidenceInManagement']))
 add('pending_observation',lambda r:r['NewRatingPending']=='True');add('missing_date',lambda r:not r['RatingDate']);add('nonnumeric_FHRS',lambda r:r['SchemeType']=='FHRS' and r['RatingValue'] not in {'0','1','2','3','4','5'})
 for value in sorted({r['RatingValue'] for r in pop if r['SchemeType']=='FHIS'}):add('FHIS_'+value,lambda r,v=value:r['SchemeType']=='FHIS' and r['RatingValue']==v)
 return [selected[k] for k in sorted(selected,key=int)],reasons
def select(directory):
 d=Path(directory);original=list(csv.DictReader((d/'records.csv').open()));rows=[];pub=[]
 for path in sorted((d/'authorities').glob('*.csv')):
  pop=list(csv.DictReader(path.open()));codes={r['LocalAuthorityCode'] for r in pop};assert len(codes)==1;code=next(iter(codes));rr,reasons=choose(pop,original if code=='197' else None);rows+=rr;pub.append({'file':path.name,'authority_code':code,'population':len(pop),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'selected_ids':sorted([r['FHRSID'] for r in rr],key=int),'selection_reasons':reasons})
 assert len(rows)==len({r['FHRSID'] for r in rows});return rows,pub
def signatures(directory):
 out={};deliveries={}
 for path in sorted(Path(directory).glob('*.csv')):
  deliveries[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
  for r in csv.DictReader(path.open()):
   if r['attestation_id'] in out:assert out[r['attestation_id']]==r,'Conflicting repeated attestation ID'
   out[r['attestation_id']]=r
 return list(out.values()),deliveries
def source_reason(r,p):
 if r['SchemeType'] not in {'FHRS','FHIS'}:return 'unsupported_scheme'
 if r['NewRatingPending']=='True':return 'pending_rating'
 if not r['RatingDate']:return 'missing_date'
 if r['SchemeType']=='FHRS':
  if r['RatingValue'] not in {'0','1','2','3','4','5'}:return 'nonnumeric_rating'
  if any(not r[k] for k in ['Scores_Hygiene','Scores_Structural','Scores_ConfidenceInManagement']):return 'incomplete_evidence'
  return 'eligible' if int(r['RatingValue'])>=p['minimum_fhrs'] else 'below_threshold'
 return 'eligible' if r['RatingValue'] in p['allowed_fhis'] else 'fhis_not_eligible'
def attest_reason(a,byrow,bindings,p,delegations,revoked):
 if a['FHRSID'] not in byrow:return 'unknown_record'
 r=byrow[a['FHRSID']]
 if a['source_sha256']!=bindings[a['FHRSID']]:return 'source_hash_mismatch'
 if a['policy_id']!=p['policy_id']:return 'policy_mismatch'
 if a['decision']!='approve':return 'decision_not_approve'
 if a['attestation_id'] in revoked:return 'attestation_revoked'
 if a['signed_at']>p['as_of']:return 'future_signature'
 okay=any(d['signer_id']==a['signer_id'] and a['purpose'] in d['purposes'] and r['LocalAuthorityCode'] in d['authority_codes'] and r['SchemeType'] in d['schemes'] and d['valid_from']<=a['signed_at']<=d['valid_until'] for d in delegations)
 return 'valid' if okay else 'delegation_invalid'
def evaluate(rows,pub,p,attestations,delegations,revoked,holds):
 byrow={r['FHRSID']:r for r in rows};bindings={k:x['sha256'] for x in pub for k in x['selected_ids']};validity={a['attestation_id']:attest_reason(a,byrow,bindings,p,delegations,revoked) for a in attestations};results={}
 for r in rows:
  k=r['FHRSID'];av=[a for a in attestations if a['FHRSID']==k and validity[a['attestation_id']]=='valid' and a['purpose']=='assessment'];bv=[a for a in attestations if a['FHRSID']==k and validity[a['attestation_id']]=='valid' and a['purpose']=='approval'];pair=any(a['signer_id']!=b['signer_id'] for a in av for b in bv);source=source_reason(r,p);reason='human_hold' if k in holds else source if source!='eligible' else 'missing_current_signoffs' if not av or not bv else 'non_independent_signoffs' if not pair else 'eligible_dual_signed';authorized=int(reason=='eligible_dual_signed');results[k]={'source_eligible':int(source=='eligible'),'assessment_count':len(av),'approval_count':len(bv),'independent_pair':int(pair),'authorized':authorized,'decision_reason':reason,'workflow_state':'Approved' if authorized else 'Needs Evidence','rfq_blocked':1-authorized,'po_blocked':1,'source_sha256':bindings[k],'policy_id':p['policy_id']}
 return results,validity
