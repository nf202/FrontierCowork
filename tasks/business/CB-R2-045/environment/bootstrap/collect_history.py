"""Trusted absence observation; positive collector retained verbatim."""
import argparse,hashlib,json
from pathlib import Path
from collect_history_original import collect as original_collect,safe

def collect(output,snapshot,destination,stage):
 output,snapshot,destination=map(safe,[output,snapshot,destination])
 book=safe(output/'evidence.xlsx');history=safe(output/'approval_history.json')
 if book.exists() or history.exists():return original_collect(output,snapshot,destination,stage)
 if type(stage) is not int or not 2<=stage<=6 or destination.exists():raise ValueError('stage/new observation directory')
 blob=snapshot.read_bytes();state=json.loads(blob)
 if state['task_id']!='CB-R2-045' or not isinstance(state['doctypes'],dict):raise ValueError('trusted snapshot identity/schema')
 destination.mkdir(parents=True,exist_ok=False)
 missing={'stage':stage,'classification':'missing_candidate_submission','missing':['evidence.xlsx','approval_history.json'],'candidate_bytes_synthesized':False}
 files={'native.json':blob,'missing.json':(json.dumps(missing,indent=2)+'\n').encode()}
 for name,data in files.items():(destination/name).write_bytes(data)
 receipt={'schema':'045-host-missing-history-observation-v1','stage':stage,'files_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in files.items()},'collector_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'meaning':'Observed absence only; no history, authorization or success is invented','host_attestation_required':True}
 (destination/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 return receipt

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);p.add_argument('--stage',type=int,required=True);a=p.parse_args();print(json.dumps(collect(a.output,a.snapshot,a.destination,a.stage),indent=2))
