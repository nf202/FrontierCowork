"""Trusted host-boundary copy helper, never an agent-facing endpoint; no network/process."""
import argparse,hashlib,json
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def safe(p):
 p=Path(p).absolute()
 if any(q.is_symlink() for q in [p,*p.parents]):raise ValueError('symlink path')
 return p

def collect(output,snapshot,destination,stage):
 output,snapshot,destination=map(safe,[output,snapshot,destination])
 if type(stage) is not int or not 2<=stage<=6 or destination.exists():raise ValueError('stage/new observation directory')
 source=safe(output/'approval_history.json');amend=safe(output/'approval_history_amendments.json')
 history=source.read_bytes();json.loads(history)
 amendments=amend.read_bytes() if amend.is_file() else b'[]\n';json.loads(amendments)
 snap=snapshot.read_bytes()
 if json.loads(snap).get('task_id')!='CB-R2-045':raise ValueError('snapshot task')
 destination.mkdir(parents=True,exist_ok=False)
 payload={'history.json':history,'amendments.json':amendments,'native.json':snap}
 for name,blob in payload.items():(destination/name).write_bytes(blob)
 receipt={'schema':'045-host-history-observation-v2','stage':stage,'files_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in payload.items()},'collector_sha256':sha(Path(__file__)),'meaning':'Observed submitted bytes only; neither policy nor success authorization','host_attestation_required':True}
 (destination/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');return receipt
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--destination',type=Path,required=True);p.add_argument('--stage',type=int,required=True);a=p.parse_args();print(json.dumps(collect(a.output,a.snapshot,a.destination,a.stage),indent=2))
