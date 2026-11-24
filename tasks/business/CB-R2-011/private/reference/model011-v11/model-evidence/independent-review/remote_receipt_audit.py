"""Read-only server audit; return hashes/scalars, never request/response contents."""
from pathlib import Path
import json,hashlib
r=Path('/shared/CoworkBench/03_Business_Operations/_work/real50v2-20261030-astra011-extension-v3-h11-serial1');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
checks=0;issues=[];bindings={};stages=[]
def ck(v,n):
 global checks
 checks+=1
 if not v:issues.append(n)
reg=read(r/'registration.json')
for n,h in reg['pre_network_allocation_sha256'].items():
 if n.startswith('harness/'):ck(sha(r/n)==h,'remote_harness:'+n);bindings[n]=sha(r/n)
for trace in sorted(r.glob('jobs/*/*/steps/*/agent/trace.jsonl')):
 ev=list(map(json.loads,trace.read_text().splitlines()));nreq=0;nwire=0
 for a in [x for x in ev if x['kind']=='model_request_attempt']:
  p=trace.parent/'private'/a['attempt_file'];request=p.parent/f"response-{a['logical_request']:03d}.request.json";meta=p.with_suffix('.transport.json');wire=p.with_suffix('.raw.sse');payload=read(request);receipts=[x for x in ev if x['kind']=='transport_attempt_receipt' and x['logical_request']==a['logical_request'] and x['attempt']==a['attempt']];ck(len(receipts)==1,'one_receipt');receipt=receipts[0];actual=read(meta)
  ck(hashlib.sha256(json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()==a['payload_sha256'],'actual_request_hash');ck(sha(meta)==receipt['receipt_sha256'],'receipt_actual_sha');ck(sha(wire)==receipt['wire_sha256'],'wire_actual_sha');ck(wire.stat().st_size==receipt['wire_bytes'],'wire_size');ck(all(actual[k]==receipt[k] for k in ['terminal_event_validated','refusal_observed','wire_sha256','wire_bytes','parsed_events']),'receipt_scalar_binding')
  for f in [request,meta,wire,p]:bindings[str(f.relative_to(r))]=sha(f)
  if not receipt['terminal_event_validated']:
   parsed=[json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()];ck(len(parsed)==receipt['parsed_events'],'buffered_failed_event_count');ck(not any(x.get('type') in ['response.completed','response.refusal.done','response.refusal.delta'] for x in parsed),'no_terminal_or_refusal_in_failed_buffer')
  nreq+=1;nwire+=wire.stat().st_size
 stages.append({'stage':trace.parts[-3],'attempts':nreq,'wire_bytes':nwire,'trace_sha256':sha(trace)})
print(json.dumps({'status':'pass' if not issues else 'needs_fix','checks':checks,'issues':issues,'stages':stages,'remote_file_sha256':bindings,'scope':'Actual private request payload digests, raw stream and receipt bytes verified on server; private contents not exported; no model calls.'}))
