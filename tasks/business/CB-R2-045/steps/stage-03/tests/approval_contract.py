"""Exact public path aliases and policy/observed-native historical separation."""
import hashlib,json
from pathlib import Path
COLLECTOR_SHA='1e7be3ddab728607c470d7df87427575c8692dd883bb3f4b04d4882e133b6903'

def canonical_record(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def publication_key(value,known):
 if not isinstance(value,str):raise ValueError('publication path must be text')
 aliases={k:k for k in known};aliases.update({'authorities/'+k:k for k in known})
 if value not in aliases:raise ValueError('unknown/noncanonical publication path')
 return aliases[value]
# r2 repair: accept documented-equivalent shapes: IDs as numbers, reason->IDs orientation of selection_reasons.
REASONS={'inherited_workflow_candidate','FHRS_4','FHRS_5','pending_observation','missing_date','nonnumeric_FHRS'}
def reasons_by_id(m):
 if not isinstance(m,dict):return None
 if m and all(str(k) in REASONS or str(k).startswith('FHIS_') for k in m):
  out={}
  for reason,keys in m.items():
   for key in keys:out.setdefault(str(key),set()).add(str(reason))
  return out
 return {str(k):{str(x) for x in v} for k,v in m.items()}
def same_number(a,b):return not isinstance(a,bool) and isinstance(a,(int,float,str)) and str(a).strip()!='' and float(a)==float(b)
def sampling_checks(sampling,publications,input_root):
 checks=[];mapped={};seen=set()
 if any(not isinstance(k,str) or Path(k).name!=k or not k.endswith('.csv') for k in publications):raise ValueError('trusted publication basename schema')
 def ck(k,v):checks.append({'id':k,'passed':bool(v)})
 if not isinstance(sampling,list):return [{'id':'source_publications','passed':False}]
 for item in sampling:
  try:
   if not isinstance(item,dict):raise ValueError('entry')
   key=publication_key(item.get('file'),publications)
   if key in seen:raise ValueError('duplicate canonical publication')
   seen.add(key);mapped[key]=item
  except (ValueError,TypeError):ck('source_publication_entry',False)
 ck('source_publications',len(sampling)==len(mapped)==len(publications) and set(mapped)==set(publications))
 for file,expected in publications.items():
  item=mapped.get(file,{})
  try:
   ids=item.get('selected_ids',[]);reasons=item.get('selection_reasons',{})
   valid=str(item.get('authority_code'))==expected['authority_code'] and same_number(item.get('population'),expected['population']) and item.get('sha256')==expected['sha256'] and isinstance(ids,list) and len(ids)==len({str(x) for x in ids}) and {str(x) for x in ids}==set(expected['selected_ids']) and reasons_by_id(reasons)=={k:set(v) for k,v in expected['selection_reasons'].items()}
  except (TypeError,AttributeError):valid=False
  ck(file+':sample_lineage',valid)
  # Resolve only the fixed expected filename. Never read the submitted path.
  p=Path(input_root)/'authorities'/file
  safe=not any(x.is_symlink() for x in [p,*p.parents]);ck(file+':source_received',safe and p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==expected['sha256'])
 return checks

def native_map(snapshot,ids):
 if snapshot.get('task_id')!='CB-R2-045':raise ValueError('snapshot task')
 rows=snapshot['doctypes']['Supplier'];by={d['supplier_name']:d for d in rows}
 if len(by)!=len(rows) or set(by)!={'Approval candidate '+k for k in ids}:raise ValueError('snapshot supplier population')
 result={}
 for k in ids:
  d=by['Approval candidate '+k]
  result[k]={'supplier':d['name'],'workflow_state':d['workflow_state'],'rfq_blocked':d['prevent_rfqs'],'po_blocked':d['prevent_pos'],'authorized':d['custom_review_authorized']}
 return result

def history_checks(history,amendments,stage,expected,observations,snapshots,ids):
 """Snapshots observe actual outcomes, including failed approvals. Collection is not authorization."""
 C=[]
 def ck(k,v):C.append({'id':k,'passed':bool(v)})
 if not isinstance(history,list) or not isinstance(amendments,list):return [{'id':'history_schema','passed':False}]
 entries={h.get('stage'):h for h in history if isinstance(h,dict)}
 ck('history_stages',len(entries)==len(history)==stage-1 and set(entries)==set(range(2,stage+1)))
 # Immutable full earlier entries; correction is an append-only separate record.
 for n in range(2,stage):
  observed=observations.get(n)
  ck('history_observation_present:'+str(n),isinstance(observed,dict))
  if not isinstance(observed,dict):continue
  old=observed['history'];oldam=observed['amendments'];ck('history_prefix:'+str(n),canonical_record(history[:len(old)])==canonical_record(old));ck('amendments_prefix:'+str(n),canonical_record(amendments[:len(oldam)])==canonical_record(oldam))
 effective={};targets=set()
 for amendment in amendments:
  valid=False
  try:
   keys={'stage','target_stage','record_sha256','reason','native'};n=amendment['target_stage'];introduced=amendment['stage'];h=entries[n];actual=native_map(snapshots[n],ids)
   first=next((k for k in range(2,stage) if amendment in observations.get(k,{}).get('amendments',[])),stage)
   valid=set(amendment)==keys and type(n) is int and type(introduced) is int and 2<=n<introduced<=stage and introduced==first and n not in targets and amendment['reason']=='correct_recorded_native_observation' and amendment['record_sha256']==canonical_record(h) and h['native']!=actual and amendment['native']==actual
   if valid:effective[n]=amendment['native'];targets.add(n)
  except (KeyError,TypeError,ValueError):pass
  ck('history_amendment',valid)
 for n,h in entries.items():
  if n not in expected:continue
  e=expected[n]
  ck('history_policy:'+str(n),h.get('policy_id')==e['policy_id'] and h.get('input_sha256')==e['input_sha256'] and h.get('source_sha256')==e['source_sha256'] and h.get('decisions')==e['decisions'])
  try:actual=native_map(snapshots[n],ids);valid=effective.get(n,h.get('native'))==actual
  except (KeyError,ValueError,TypeError):valid=False
  ck('history_native_observation:'+str(n),valid)
 return C

def load_observation(root,stage,snapshot):
 root=Path(root)
 if any(p.is_symlink() for p in [root,*root.parents]):raise ValueError('symlink observation')
 expected={'history.json','amendments.json','native.json','receipt.json'}
 if {p.name for p in root.iterdir()}!=expected or any(not p.is_file() or p.is_symlink() for p in root.iterdir()):raise ValueError('observation population')
 receipt=json.loads((root/'receipt.json').read_text())
 if receipt.get('collector_sha256')!=COLLECTOR_SHA or receipt.get('schema')!='045-host-history-observation-v2' or receipt.get('stage')!=stage or set(receipt['files_sha256'])!=expected-{'receipt.json'}:raise ValueError('observation schema')
 for name,digest in receipt['files_sha256'].items():
  if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest:raise ValueError('observation hash')
 if json.loads((root/'native.json').read_text())!=snapshot:raise ValueError('observed native snapshot binding')
 return {'history':json.loads((root/'history.json').read_text()),'amendments':json.loads((root/'amendments.json').read_text())}
