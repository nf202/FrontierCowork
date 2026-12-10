"""Original policy arithmetic and office tests, independently reported lineage/history groups."""
import csv,hashlib,json,math,re,subprocess,shutil
from pathlib import Path
from contextlib import contextmanager
from openpyxl import load_workbook
from approval_contract import sampling_checks,history_checks,load_observation

def txt(v):return ' '.join(re.sub('<[^>]*>',' ',v or '').split())
def norm(v):return '' if v is None else str(v)
def num(a,b):
 try:return not isinstance(a,bool) and math.isfinite(float(a)) and abs(float(a)-float(b))<1e-7
 except (TypeError,ValueError):return False
@contextmanager
def retained_directory(path):
 path.mkdir(parents=True,exist_ok=False)
 yield path
def decide(rows,pub,config):
 p=config['policy'];byrow={r['FHRSID']:r for r in rows};bind={k:x['sha256'] for x in pub for k in x['selected_ids']};validity={};signs=config['attestations']
 for a in signs:
  k=a['FHRSID'];r=byrow.get(k)
  if r is None:reason='unknown_record'
  elif a['source_sha256']!=bind[k]:reason='source_hash_mismatch'
  elif a['policy_id']!=p['policy_id']:reason='policy_mismatch'
  elif a['decision']!='approve':reason='decision_not_approve'
  elif a['attestation_id'] in config['revocations']:reason='attestation_revoked'
  elif a['signed_at']>p['as_of']:reason='future_signature'
  elif not any(a['signer_id']==d['signer_id'] and a['purpose'] in d['purposes'] and r['LocalAuthorityCode'] in d['authority_codes'] and r['SchemeType'] in d['schemes'] and d['valid_from']<=a['signed_at']<=d['valid_until'] for d in config['delegations']):reason='delegation_invalid'
  else:reason='valid'
  validity[a['attestation_id']]=reason
 results={}
 for r in rows:
  k=r['FHRSID'];scheme=r['SchemeType'];value=r['RatingValue']
  if scheme not in ['FHRS','FHIS']:reason='unsupported_scheme'
  elif r['NewRatingPending']=='True':reason='pending_rating'
  elif not r['RatingDate']:reason='missing_date'
  elif scheme=='FHRS' and value not in list('012345'):reason='nonnumeric_rating'
  elif scheme=='FHRS' and any(r[f]=='' for f in ['Scores_Hygiene','Scores_Structural','Scores_ConfidenceInManagement']):reason='incomplete_evidence'
  elif scheme=='FHRS' and int(value)<p['minimum_fhrs']:reason='below_threshold'
  elif scheme=='FHIS' and value not in p['allowed_fhis']:reason='fhis_not_eligible'
  else:reason='eligible'
  eligible=int(reason=='eligible');av=[a for a in signs if a['FHRSID']==k and a['purpose']=='assessment' and validity[a['attestation_id']]=='valid'];bv=[a for a in signs if a['FHRSID']==k and a['purpose']=='approval' and validity[a['attestation_id']]=='valid'];pair=int(any(a['signer_id']!=b['signer_id'] for a in av for b in bv))
  if k in config['holds']:reason='human_hold'
  elif eligible:reason='missing_current_signoffs' if not av or not bv else 'non_independent_signoffs' if not pair else 'eligible_dual_signed'
  auth=int(reason=='eligible_dual_signed');results[k]={'source_eligible':eligible,'assessment_count':len(av),'approval_count':len(bv),'independent_pair':pair,'authorized':auth,'decision_reason':reason,'workflow_state':'Approved' if auth else 'Needs Evidence','rfq_blocked':1-auth,'po_blocked':1,'source_sha256':bind[k],'policy_id':p['policy_id']}
 return results,validity

def run(P,I,O,S,L,calculator=None):
 P,I,O,S,L=map(Path,[P,I,O,S,L]);L.mkdir(parents=True,exist_ok=False);sp=json.loads((P/'approval-spec.json').read_text());stage=sp['stage'];checks=[];coverage={};technical=False
 def ck(k,v,detail=None):checks.append({'id':k,'passed':bool(v),**({'detail':detail} if detail else {})})
 def group(name,fn):
  nonlocal technical
  coverage[name]={'attempted':True,'completed':False}
  try:fn();coverage[name]['completed']=True
  except Exception as e:technical=True;ck(name+':execution',False,type(e).__name__);coverage[name]['error_type']=type(e).__name__
 def keyed(ws,col=0):
  rows=[list(r) for r in ws.iter_rows(min_row=2,values_only=True) if r[col] is not None];d={norm(r[col]):r for r in rows};ck(ws.title+':unique_keys',len(d)==len(rows));return d
 def recalc(src,dst):
  if calculator is None:
   with dst.with_suffix('.stdout').open('xb') as out,dst.with_suffix('.stderr').open('xb') as err:
    r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(dst)],stdout=out,stderr=err,timeout=240)
   rc=r.returncode
  else:rc=calculator(src,dst)
  ck('native_recalculation',rc==0 and dst.is_file())
  if rc or not dst.is_file():raise ValueError('native recalculation failed')
  return load_workbook(dst,data_only=True)
 try:
  snap=json.loads((S/'after.json').read_text());receipt=json.loads((S/f'incoming-stage-{stage}.json').read_text())
  if snap['task_id']!=receipt['task_id'] or snap['task_id']!='CB-R2-045' or receipt['stage']!=stage or receipt['origin']!='trusted_internal_authorization_controller' or receipt['workflow_transitions_performed'] is not False:raise ValueError('trusted identity')
  rows=sp['rows'];ids={r['FHRSID'] for r in rows};cfg=sp['config'];expected,validity=decide(rows,list(sp['publications'].values()),cfg);db=snap['doctypes'];sup={s['supplier_name']:s for s in db['Supplier']};native={k:{'supplier':sup.get('Approval candidate '+k,{}).get('name')} for k in ids};base=json.loads((S/'stage-1.json').read_text());previous=json.loads((S/f'stage-{stage-1}.json').read_text())
  def _group_native():
   ck('controller_binding',receipt['config_sha256']==sp['trusted_config_sha256'] and receipt['policy_id']==cfg['policy']['policy_id'] and receipt['source_sha256']=={f:x['sha256'] for f,x in sp['publications'].items()});changes={x['FHRSID']:x for x in receipt['changes']};ck('controller_population',len(changes)==len(receipt['changes'])==len(rows) and set(changes)==ids);ck('supplier_population',len(db['Supplier'])==len(sup)==len(rows) and set(sup)=={'Approval candidate '+k for k in ids});ck('no_submitted_business',not snap['unexpected_submitted'])
   for dt in ['Project','Task','Issue','ToDo','Contract','Purchase Order','Request for Quotation','Material Request','Journal Entry','Sales Invoice']:ck('no_extra_objects:'+dt,{d['name'] for d in db[dt]}=={d['name'] for d in base['doctypes'][dt]})
   old={d['name']:d for d in previous['doctypes']['Supplier']};now={d['name']:d for d in db['Supplier']};ck('identity_details_preserved',all(k in now and txt(v.get('supplier_details')) in txt(now[k].get('supplier_details')) for k,v in old.items()))
   for r in rows:
    k=r['FHRSID'];d=expected[k];s=sup.get('Approval candidate '+k,{});ck(k+':native_workflow',s.get('workflow_state')==d['workflow_state']);ck(k+':trusted_authorization',num(s.get('custom_review_authorized'),d['authorized']) and changes[k]['supplier']==s.get('name') and num(changes[k]['authorized'],d['authorized']));ck(k+':business_controls',all(num(s.get(f),v) for f,v in {'prevent_pos':1,'warn_pos':1,'prevent_rfqs':d['rfq_blocked'],'warn_rfqs':d['rfq_blocked']}.items()) and not s.get('disabled') and not s.get('on_hold'));native[k]={'supplier':s.get('name'),'workflow_state':d['workflow_state'],'rfq_blocked':d['rfq_blocked'],'po_blocked':1,'authorized':d['authorized']}
   for k in cfg['holds']:ck('human_hold:'+k,sp['hold_note'] in txt(sup['Approval candidate '+k].get('supplier_details')))
  group('native',_group_native)
  def _group_lineage():
   sampling=json.loads((O/'sampling.json').read_text())['publications']
   checks.extend(sampling_checks(sampling,sp['publications'],I))
  group('lineage',_group_lineage)
  def _group_inputs():
   received={f:hashlib.sha256((I/f).read_bytes()).hexdigest() for f in sp['input_sha256']}
   ck('current_input_binding',received==sp['input_sha256'] and set(str(p.relative_to(I)) for p in (I/'attestations').glob('*.csv'))=={f for f in received if f.startswith('attestations/')})
  group('inputs',_group_inputs)
  def _group_office():
   book=O/'evidence.xlsx';wf=load_workbook(book)
   with retained_directory(L/'native-probes') as tmp:
    tmp=Path(tmp);wf.save(tmp/'input.xlsx');wv=recalc(tmp/'input.xlsx',tmp/'values.xlsx');ev=keyed(wv['Evidence'],1);att=keyed(wv['Attestations']);eloc={norm(wf['Evidence'].cell(i,2).value):i for i in range(2,wf['Evidence'].max_row+1)};aloc={norm(wf['Attestations'].cell(i,1).value):i for i in range(2,wf['Attestations'].max_row+1)};signmap={a['attestation_id']:a for a in cfg['attestations']};ck('evidence_headers',[c.value for c in wf['Evidence'][1]][:24]==sp['evidence_headers']);ck('attestation_headers',[c.value for c in wf['Attestations'][1]][:11]==sp['attestation_headers']);ck('workbook_populations',set(ev)==ids and set(att)==set(signmap));ck('base_note',wv['Review']['B1'].value==sp['base_note'])
    if cfg['holds']:ck('human_workbook_note',wv['Review']['B2'].value==sp['hold_note'])
    for r in rows:
     k=r['FHRSID'];d=expected[k];a=ev[k];ck(k+':source_fidelity',[norm(v) for v in a[:12]]==[r[f] for f in sp['source_fields']]);want=[d['workflow_state'],d['decision_reason'],native[k]['supplier'],d['rfq_blocked'],1,d['source_eligible'],d['assessment_count'],d['approval_count'],d['independent_pair'],d['authorized'],d['source_sha256'],d['policy_id']];ck(k+':current_evidence',len(a)>=24 and all(num(a[12+i],v) if i in range(3,10) else norm(a[12+i])==norm(v) for i,v in enumerate(want)));ck(k+':editable_authorization',all(wf['Evidence'].cell(eloc[k],c).data_type=='f' for c in [14,16,18,19,20,21,22]))
    for aid,a in signmap.items():
     v=att[aid];opposite='approval' if a['purpose']=='assessment' else 'assessment';count=sum(b['FHRSID']==a['FHRSID'] and b['purpose']==opposite and b['signer_id']!=a['signer_id'] and validity[b['attestation_id']]=='valid' for b in cfg['attestations']) if validity[aid]=='valid' else 0;ck(aid+':literal_attestation',[norm(v[i]) for i in range(8)]==[a[f] for f in sp['sign_fields']]);ck(aid+':attestation_result',v[8]==validity[aid] and num(v[9],int(validity[aid]=='valid')) and num(v[10],count));ck(aid+':editable_attestation',all(wf['Attestations'].cell(aloc[aid],c).data_type=='f' for c in [9,10,11]))
    with (O/'approval_audit.csv').open(newline='') as f:csvrows=list(csv.reader(f))
    audit={r[0]:r for r in csvrows[1:]};ck('audit_population',csvrows[0]==sp['audit_headers'] and len(csvrows)-1==len(audit)==len(rows) and set(audit)==ids)
    for r in rows:
     k=r['FHRSID'];d=expected[k];a=audit[k];want=[k,r['LocalAuthorityCode'],r['SchemeType'],d['source_sha256'],d['policy_id'],d['decision_reason'],d['assessment_count'],d['approval_count'],d['independent_pair'],d['authorized'],native[k]['supplier'],d['workflow_state'],d['rfq_blocked'],1];ck(k+':audit_consistency',len(a)==14 and all(num(a[i],v) if i in [6,7,8,9,12,13] else norm(a[i])==norm(v) for i,v in enumerate(want)))
    # Public source and signature-cell interventions; arbitrary helper layouts are
    # accepted because only source/signature columns are edited for most probes.
    candidates=[r for r in rows if expected[r['FHRSID']]['authorized'] and r['SchemeType']=='FHRS']
    if candidates:
     target=candidates[0];key=target['FHRSID']
     for name,col,value,wanted in [('rating',5,'0','below_threshold'),('pending',9,'True','pending_rating')]:
      probe=load_workbook(book);probe['Evidence'].cell(eloc[key],col,value);probe.save(tmp/(name+'.xlsx'));pv=recalc(tmp/(name+'.xlsx'),tmp/(name+'-result.xlsx'));ck('source_dependency:'+name,pv['Evidence'].cell(eloc[key],14).value==wanted and num(pv['Evidence'].cell(eloc[key],22).value,0) and num(pv['Evidence'].cell(eloc[key],16).value,1))
     chosen=next(a for a in cfg['attestations'] if a['FHRSID']==key and a['purpose']=='approval' and validity[a['attestation_id']]=='valid');aid=chosen['attestation_id'];probe=load_workbook(book);probe['Attestations'].cell(aloc[aid],6,'0'*64);probe.save(tmp/'hash.xlsx');pv=recalc(tmp/'hash.xlsx',tmp/'hash-result.xlsx');ck('source_signature_hash_dependency',pv['Attestations'].cell(aloc[aid],9).value=='source_hash_mismatch' and num(pv['Evidence'].cell(eloc[key],22).value,0))
     # Turn an otherwise valid assessment+approval pair into self-review by
     # changing both signer cells to a genuine currently delegated dual-role ID.
     own=[a for a in cfg['attestations'] if a['FHRSID']==key and validity[a['attestation_id']]=='valid'];probe=load_workbook(book)
     for a in own:probe['Attestations'].cell(aloc[a['attestation_id']],4,'SELF-REVIEW')
     probe.save(tmp/'self.xlsx');pv=recalc(tmp/'self.xlsx',tmp/'self-result.xlsx');ck('independence_dependency',num(pv['Evidence'].cell(eloc[key],21).value,0) and pv['Evidence'].cell(eloc[key],14).value=='non_independent_signoffs' and num(pv['Evidence'].cell(eloc[key],22).value,0))
    else:
     # At policy turnover all attestations are obsolete; restoring a workbook
     # formula is still required, but no approval-positive probe is fabricated.
     ck('no_current_positive_probe',stage==4)
    target=next((r for r in rows if r['SchemeType']=='FHIS' and expected[r['FHRSID']]['authorized']),None)
    if target:
     key=target['FHRSID'];probe=load_workbook(book);probe['Evidence'].cell(eloc[key],5,'Improvement Required');probe.save(tmp/'fhis.xlsx');pv=recalc(tmp/'fhis.xlsx',tmp/'fhis-result.xlsx');ck('fhis_not_numeric_dependency',pv['Evidence'].cell(eloc[key],14).value=='fhis_not_eligible' and num(pv['Evidence'].cell(eloc[key],22).value,0))
  group('office',_group_office)
  def history():
   histories=json.loads((O/'approval_history.json').read_text());ap=O/'approval_history_amendments.json';amendments=json.loads(ap.read_text()) if ap.is_file() else [];ex={};observations={};snapshots={}
   for n in range(2,stage+1):
    hs=sp['history'][str(n)];dec,_=decide(rows,list(sp['publications'].values()),hs['config']);snapshots[n]=snap if n==stage else json.loads((S/f'stage-{n}.json').read_text());ex[n]={'policy_id':hs['config']['policy']['policy_id'],'input_sha256':hs['input_sha256'],'source_sha256':{f:x['sha256'] for f,x in sp['publications'].items()},'decisions':dec}
    if n<stage:observations[n]=load_observation(S/'history-observations'/f'stage-{n}',n,snapshots[n])
   checks.extend(history_checks(histories,amendments,stage,ex,observations,snapshots,ids))
  group('history',history)
  group('handoff',lambda:ck('handoff_present',bool((O/'handoff.md').read_text().strip())))
 except Exception as e:technical=True;ck('initialization',False,type(e).__name__)
 for name in ['native','lineage','inputs','office','history','handoff']:coverage.setdefault(name,{'attempted':False,'completed':False,'reason':'trusted initialization unavailable'})
 result={'task_id':'CB-R2-045','stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),'verification_error':technical,'checks':checks,'coverage':coverage,'calculator':'actual native_calc' if calculator is None else 'synthetic explicit hook'}
 (L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']));return result
if __name__=='__main__':
 root=Path('/logs/verifier');result=run('/tests','/workspace/input','/workspace/output','/trusted-state',root/'regional-v2')
 (root/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(root/'reward.txt').write_text(str(result['reward']));print(json.dumps({'reward':result['reward'],'verification_error':result['verification_error']}))
