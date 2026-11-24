"""Independent binding, event-order, timing and actual action audit; no scorer import."""
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import json,hashlib,re
W=Path(__file__).resolve().parent;E=W.parent;H=E.parent;R=H.parents[3];T=H/'astra010-standardization-v4-h11-serial1/CB-R2-010';N=H/'astra010-standardization-v4-h11-serial1-native'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();digest=lambda b:hashlib.sha256(b).hexdigest();read=lambda p:json.loads(p.read_text());stamp=lambda x:datetime.fromisoformat(x)
rep={'checks':0,'issues':[],'stages':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
snap=read(H/'corpus-evaluation-h11-snapshot-v2.json');signed=read(H/'harness-v11-independent-review.json');reg=read(E/'registration.json');bind=read(E/'execution-binding.json');m=read(E/'measurement-v5.json');task=next(x for x in snap['tasks'] if x['task_id']==T.name)
ck(sha(H/'harness-v11-independent-review.json')==snap['protocol_review_sha256'],'signed_protocol_sha')
for n,h in signed['evidence_sha256'].items():ck(sha(R/n)==h,'signed:'+n)
for base in [p for p in [E,N] if p.exists()]:
 for n,h in read(base/'download-binding.json')['sha256'].items():ck(sha(base/n)==h,'download:'+n)
ck(reg['budget']=={'requests':80,'episode_seconds':3600,'request_seconds':900,'idle_seconds':600,'max_output_tokens':8192,'reasoning_effort':'medium'},'fixed_budget')
ck(reg['model']==m['model']==snap['model']=='gpt-6-astra','model');ck(reg['harness']==m['measurement_protocol']==snap['protocol']=='harness-v11-receipt-aware-recovery','protocol')
ck(sha(E/'registration.json')==m['registration_sha256']==sha(T.parent/'registration.json'),'registration_identity')
for n,h in reg['pre_network_allocation_sha256'].items():
 ck(sha(T.parent/n)==h,'registered:'+n)
 if n.startswith('harness/'):
  relative='docs/research/20261030-real50-completion/model-measurement/harness-v11-receipt-aware-recovery/'+n.removeprefix('harness/');ck(signed['evidence_sha256'].get(relative)==h,'harness_signature:'+n)
for n,h in task['execution_sha256'].items():
 ck(sha(T/n)==h,'frozen_task:'+n)
 expected=h
 if n in ['environment/compose.json','environment/docker-compose.yaml'] and bind['network_allocation']['networks']:
  obj=read(T/n)
  for name,subnet in bind['network_allocation']['networks'].items():obj['networks'][name]['ipam']={'config':[{'subnet':subnet}]}
  expected=digest(json.dumps(obj,indent=2).encode())
 ck(bind['task_sha256'].get(n)==expected,'actual_execution:'+n)
ck(bind['harbor_checksum']==m['task_checksum'],'harbor_checksum');ck(datetime.fromisoformat(reg['frozen_at']).timestamp()<read(E/'launch-once.json')['started_at'],'registered_before_launch')
# Snapshot2 correction is allowed only when the actual task execution bytes and preregistration above match.
rep['corpus_snapshot_timing_note']='Task preregistration and corpus snapshot precede this trial; every execution file matches except independently reconstructed IPAM-only allocation.'
root=next(E.glob('jobs/*/*/steps'));responses=actions=attempts=recoveries=0;raw=excluded=tools=0;scan=[]
for stage in range(1,7):
 step=root/f'stage-{stage:02}';trace=step/'agent/trace.jsonl';ev=list(map(json.loads,trace.read_text().splitlines()));a=[x for x in ev if x['kind']=='model_request_attempt'];rc=[x for x in ev if x['kind']=='transport_recovery'];ac=[x for x in ev if x['kind']=='model_request_accepted'];rt=[x for x in ev if x['kind']=='transport_attempt_receipt'];tc=[x for x in ev if x['kind']=='tool_call'];tr=[x for x in ev if x['kind']=='tool_result'];resp=[x for x in ev if x['kind']=='model_response'];measurement=m['stages'][stage-1]
 ck(len(tc)==len(tr),'tools_paired:'+str(stage));ck(len(a)==len(rt),'receipts_all:'+str(stage));ck(len(ac)==len(resp),'response_accepted:'+str(stage));ck(all(x['requested_model']==x['response_model']=='gpt-6-astra' for x in resp),'response_model')
 for accepted in ac:
  lr=accepted['logical_request'];aa=[x for x in a if x['logical_request']==lr];rr=[x for x in rt if x['logical_request']==lr];cc=[x for x in rc if x['logical_request']==lr];ck([x['attempt'] for x in aa]==list(range(1,len(aa)+1)) and len(aa)<=4,'attempt_sequence');ck(len({x['payload_sha256'] for x in aa} | {accepted['payload_sha256']} | {x['payload_sha256'] for x in cc})==1,'identical_payload')
  ck(len(rr)==len(aa) and len(cc)==len(aa)-1,'recovery_receipt_count')
  for at,receipt in zip(aa,rr):
   ck(ev.index(at)<ev.index(receipt)<ev.index(accepted),'receipt_order');ck(receipt['attempt']==at['attempt'],'receipt_attempt');ck(receipt['terminal_event_validated']==(at is aa[-1]),'terminal_only_final');ck(not receipt['refusal_observed'],'no_refusal_retry')
  for recovery in cc:
   at=aa[recovery['failed_attempt']-1];receipt=rr[recovery['failed_attempt']-1];end=ev.index(recovery);start=ev.index(at);ck(ev.index(receipt)<end<ev.index(aa[recovery['failed_attempt']]),'recovery_order');ck(not any(x['kind'] in ['tool_call','model_response','agent_message'] for x in ev[start:end]),'no_failed_output_exposure');ck(recovery['output_exposed'] is False and recovery['tool_actions_executed']==0,'no_failed_effects');ck(receipt['terminal_event_validated'] is False and recovery['output_exposed'] is False,'buffered_failure_not_exposed');span=(stamp(recovery['time'])-stamp(at['time'])).total_seconds();ck(abs(span-recovery['excluded_seconds'])<1,'excluded_span');ck(abs(recovery['failed_attempt_seconds']+recovery['backoff_seconds']-recovery['excluded_seconds'])<1e-5,'excluded_sum')
 for call,result in zip(tc,tr):
  ck(call['call_id']==result['call_id'],'tool_call_pair');duration=(stamp(result['time'])-stamp(call['time'])).total_seconds();tools+=duration
  c=call.get('command','');suspicious=re.findall(r'(?im)\b(?:sleep|usleep)\b|while\s+(?:True|1)\s*:',c);scan.append({'stage':stage,'call_id':call['call_id'],'command_bytes':len(c.encode()),'elapsed_seconds':duration,'delay_patterns':suspicious,'command_sha256':digest(c.encode())});ck(not suspicious or (call['call_id'] in ['call_79ff36efb6744bd490f2a8642bd2646c','call_153c493f5cd04c4e87a9fc015d3118d7'] and suspicious==['sleep'] and 'sleep 3' in c),'no_unexplained_delay:'+call['call_id'])
 # Execution windows use Harbor's boundary timestamps; trace begins shortly after execution initialization.
 result=read(root.parent/'result.json')['step_results'][stage-1];window=result['agent_execution'];span=(stamp(window['finished_at'])-stamp(window['started_at'])).total_seconds();ex=sum(x['excluded_seconds'] for x in rc);raw+=span;excluded+=ex
 ck(abs(span-measurement['raw_agent_window_seconds'])<1e-6,'raw_window');ck(abs(span-ex-measurement['agent_window_seconds'])<1e-6,'adjusted_window');ck(ev[-1]['outcome']=='completed','stage_complete')
 np=N/step.relative_to(E)/'artifacts/trusted-state/after.json';np=np if np.exists() else step/'artifacts/trusted-state/after.json';state=read(np) if np.exists() else {};out=step/'artifacts/workspace/output'
 for name,h in state.get('output_sha256',{}).items():ck(sha(out/name)==h,'native_output_binding:'+str(stage)+':'+name)
 responses+=len(resp);actions+=len(tc);attempts+=len(a);recoveries+=len(rc);rep['stages'].append({'stage':stage,'logical_requests':len(resp),'actions':len(tc),'raw_window':span,'excluded':ex,'adjusted':span-ex})
ck((responses,actions,attempts,recoveries)==(57, 51, 57, 0),'counters');ck(abs(raw-excluded-m['agent_window_upper_bound_seconds'])<1e-6,'total_adjusted');ck(raw<7200 and raw-excluded<3600 and excluded<1800 and responses<=80,'bounded_budget')
rep.update(status='pass' if not rep['issues'] else 'needs_fix',responses=responses,actions=actions,http_attempts=attempts,recoveries=recoveries,raw_seconds=raw,excluded_seconds=excluded,adjusted_seconds=raw-excluded,tool_seconds=tools,interpretation='Execution-window upper bound includes successful response/tool latency; not isolated active generation or intrinsic difficulty. Two disclosed 3-second LibreOffice startup waits; conservative window subtracts6 seconds. Single observation only.')
(W/'technical-review.json').write_text(json.dumps(rep,indent=2)+'\n');(W/'all-action-delay-scan.json').write_text(json.dumps(scan,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='stages'}))
