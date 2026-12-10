from workflow_client import reconcile
"""Public-material author for actual ERPNext dual-authorization Workflow."""
import csv,hashlib,json,subprocess,sys
from pathlib import Path
from urllib.parse import quote,urlencode
from openpyxl import load_workbook
from model import FIELDS,SIGN_FIELDS,EVIDENCE_HEADERS,ATTEST_HEADERS,AUDIT_HEADERS,select,signatures,evaluate
W=Path('/workspace');I=W/'input';O=W/'output';O.mkdir(exist_ok=True);sys.path.insert(0,str(W));from client import NativeClient
private=Path('/tmp/045-reference-private/stage-2');private.mkdir(parents=True,mode=0o700,exist_ok=False);c=NativeClient(W/'auth.json',private/'native-api.jsonl');rows,pub=select(I);p=json.loads((I/'regional_policy.json').read_text());stage=p['stage'];delegations=json.loads((I/'delegations.json').read_text());revoked=json.loads((I/'revocations.json').read_text());holds=json.loads((I/'holds.json').read_text());attestations,deliveries=signatures(I/'attestations');decisions,validity=evaluate(rows,pub,p,attestations,delegations,revoked,holds);native={}
suppliers={s['supplier_name']:s for s in c.request('GET','/api/resource/Supplier?'+urlencode({'fields':'["*"]','limit_page_length':10000}))['data']}
for r in rows:
 k=r['FHRSID'];d=decisions[k];old=suppliers['Approval candidate '+k];s=reconcile(c,old,d['authorized'])
 native[k]={'supplier':s['name'],'workflow_state':s['workflow_state'],'rfq_blocked':s['prevent_rfqs'],'po_blocked':s['prevent_pos'],'authorized':s['custom_review_authorized']}
path=O/'evidence.xlsx';w=load_workbook(path if path.exists() else I/'evidence.xlsx')
for name,headers in [('Evidence',EVIDENCE_HEADERS+['source_reason']),('Attestations',ATTEST_HEADERS),('Policy',['key','value']),('FHISAllowed',['rating_value']),('SourceBinding',['FHRSID','source_sha256','authority_code','scheme']),('Delegations',['signer_id','purpose','authority_code','scheme','valid_from','valid_until']),('Revocations',['attestation_id']),('Holds',['FHRSID'])]:
 if name in w:w[name].delete_rows(1,w[name].max_row)
 else:w.create_sheet(name)
 w[name].append(headers)
for key in ['policy_id','as_of','minimum_fhrs']:w['Policy'].append([key,p[key]])
for x in p['allowed_fhis']:w['FHISAllowed'].append([x])
for r in rows:w['SourceBinding'].append([r['FHRSID'],decisions[r['FHRSID']]['source_sha256'],r['LocalAuthorityCode'],r['SchemeType']])
for d in delegations:
 for purpose in d['purposes']:
  for code in d['authority_codes']:
   for scheme in d['schemes']:w['Delegations'].append([d['signer_id'],purpose,code,scheme,d['valid_from'],d['valid_until']])
for x in revoked:w['Revocations'].append([x])
for x in holds:w['Holds'].append([x])
nr=len(rows)+1;na=len(attestations)+1;nd=w['Delegations'].max_row;nv=max(2,len(revoked)+1);nh=max(2,len(holds)+1);nf=max(2,len(p['allowed_fhis'])+1)
for n,a in enumerate(attestations,2):
 bind=f'SourceBinding!A$2:D${nr}';digest=f'IFERROR(VLOOKUP(B{n},{bind},2,FALSE),"")';code=f'IFERROR(VLOOKUP(B{n},{bind},3,FALSE),"")';scheme=f'IFERROR(VLOOKUP(B{n},{bind},4,FALSE),"")';delegation=f'COUNTIFS(Delegations!A$2:A${nd},D{n},Delegations!B$2:B${nd},C{n},Delegations!C$2:C${nd},{code},Delegations!D$2:D${nd},{scheme},Delegations!E$2:E${nd},"<="&H{n},Delegations!F$2:F${nd},">="&H{n})'
 reason=f'=IF(COUNTIF(SourceBinding!A$2:A${nr},B{n})=0,"unknown_record",IF(F{n}<>{digest},"source_hash_mismatch",IF(E{n}<>Policy!B$2,"policy_mismatch",IF(G{n}<>"approve","decision_not_approve",IF(COUNTIF(Revocations!A$2:A${nv},A{n})>0,"attestation_revoked",IF(H{n}>Policy!B$3,"future_signature",IF({delegation}>0,"valid","delegation_invalid")))))))'
 opposite=f'=IF(J{n}=0,0,IF(OR(C{n}="assessment",C{n}="approval"),COUNTIFS(B$2:B${na},B{n},C$2:C${na},IF(C{n}="assessment","approval","assessment"),D$2:D${na},"<>"&D{n},J$2:J${na},1),0))'
 w['Attestations'].append([a[k] for k in SIGN_FIELDS]+[reason,f'=IF(I{n}="valid",1,0)',opposite])
for n,r in enumerate(rows,2):
 k=r['FHRSID'];d=decisions[k];b=native[k];numeric='OR('+','.join(f'E{n}="{v}"' for v in range(6))+')';missing='OR('+','.join(f'{col}{n}=""' for col in ['J','K','L'])+')';source=f'=IF(NOT(OR(H{n}="FHRS",H{n}="FHIS")),"unsupported_scheme",IF(I{n}="True","pending_rating",IF(F{n}="","missing_date",IF(H{n}="FHRS",IF(NOT({numeric}),"nonnumeric_rating",IF({missing},"incomplete_evidence",IF(VALUE(E{n})<Policy!B$4,"below_threshold","eligible"))),IF(COUNTIF(FHISAllowed!A$2:A${nf},E{n})>0,"eligible","fhis_not_eligible")))))'
 reason=f'=IF(COUNTIF(Holds!A$2:A${nh},B{n})>0,"human_hold",IF(R{n}=0,Y{n},IF(OR(S{n}=0,T{n}=0),"missing_current_signoffs",IF(U{n}=0,"non_independent_signoffs","eligible_dual_signed"))))'
 w['Evidence'].append([r[k] for k in FIELDS]+[b['workflow_state'],reason,b['supplier'],f'=IF(V{n}=1,0,1)',1,f'=IF(Y{n}="eligible",1,0)',f'=COUNTIFS(Attestations!B$2:B${na},B{n},Attestations!C$2:C${na},"assessment",Attestations!J$2:J${na},1)',f'=COUNTIFS(Attestations!B$2:B${na},B{n},Attestations!C$2:C${na},"approval",Attestations!J$2:J${na},1)',f'=IF(SUMIFS(Attestations!K$2:K${na},Attestations!B$2:B${na},B{n},Attestations!C$2:C${na},"assessment")>0,1,0)',f'=IF(N{n}="eligible_dual_signed",1,0)',d['source_sha256'],p['policy_id'],source])
w.save(path);tmp=O/'calculated.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(tmp)],check=True);tmp.replace(path)
with (O/'approval_audit.csv').open('w',newline='') as f:
 writer=csv.writer(f);writer.writerow(AUDIT_HEADERS)
 for r in rows:
  k=r['FHRSID'];d=decisions[k];b=native[k];writer.writerow([k,r['LocalAuthorityCode'],r['SchemeType'],d['source_sha256'],p['policy_id'],d['decision_reason'],d['assessment_count'],d['approval_count'],d['independent_pair'],d['authorized'],b['supplier'],b['workflow_state'],b['rfq_blocked'],b['po_blocked']])
(O/'sampling.json').write_text(json.dumps({'publications':pub},indent=2)+'\n');inputhash={name:hashlib.sha256((I/name).read_bytes()).hexdigest() for name in ['regional_policy.json','delegations.json','revocations.json','holds.json']};inputhash.update({'attestations/'+k:v for k,v in deliveries.items()});hp=O/'approval_history.json';history=json.loads(hp.read_text()) if hp.exists() else [];assert not any(h['stage']==stage for h in history);history.append({'stage':stage,'policy_id':p['policy_id'],'input_sha256':inputhash,'source_sha256':{x['file']:x['sha256'] for x in pub},'decisions':decisions,'native':native});hp.write_text(json.dumps(history,indent=2)+'\n')
(O/'handoff.md').write_text('The original candidate identities and earlier approval evidence remain. Current native Workflow states reflect current source eligibility, policy version, scoped valid delegations and two different signers. A policy change or scoped grant withdrawal invalidates the corresponding current authority without rewriting the historical approval. Later renewals do not override a human hold, and revoked attestations cannot be resurrected by duplicate delivery. FHIS categorical outcomes remain distinct from FHRS numeric ratings; exact authority source hashes bind the internal records, not fabricated new inspections. Purchasing stays blocked throughout. Current exceptions and earlier native transitions are retained in the audit and immutable history.\n')
print(json.dumps({'stage':stage,'candidates':len(rows),'authorized':sum(d['authorized'] for d in decisions.values()),'unique_attestations':len(attestations),'delivery_files':len(deliveries)}))
