from pathlib import Path
import json,copy,hashlib
W=Path(__file__).resolve().parent;H=W.parent;M=H.parent/'model-measurement';E=M/'astra040-resilience-v3-h11-serial1-evidence';N=M/'astra040-resilience-v3-h11-serial1-native';D=H/'evidence-v5';root=next(E.glob('jobs/*/*/steps'));nr=next(N.glob('jobs/*/*/steps'));read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rep={'checks':0,'issues':[],'cases':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
for r in read(D/'controls/results.json'):
 name=r['case']
 if name.startswith(('prior-','model-')):continue
 s=r['stage'];P=D/'controls'/name;O=P/'output';source=root/f'stage-{s:02}/artifacts/workspace/output';allowed={'planning_changes.json'} if name.startswith(('list-','delta-')) else {'resilience_baseline.json','decisions.json','resilience_state.json'} if name.startswith('baseline-') else {'resilience_state.json'}
 changes={p for p,h in r['input_sha256']['output'].items() if not (source/p).is_file() or sha(source/p)!=h};ck(all(n in allowed or n.startswith(f'resilience_archive/stage-{s:02}/') and Path(n).name in allowed for n in changes),'only_declared_output:'+name)
 if name.startswith(('list-','delta-')):
  got=read(O/'planning_changes.json');original=read(source/'planning_changes.json');expected=copy.deepcopy(original)
  if name.endswith('extra-fields'):
   for x in expected:x['review_note']='Additional trace detail; business values unchanged.'
  elif name.endswith('duplicate'):expected.append(copy.deepcopy(expected[0]))
  elif name.endswith('omitted'):expected.pop()
  elif name=='list-wrong-previous':expected[0]['previous_slot']+=1
  elif name=='list-wrong-current':expected[0]['new_slot']+=1
  elif name=='list-unknown-task':expected[0]['notice_id']='not-a-known-notice'
  elif name=='list-nonlist':expected={'not':'a list'}
  elif name=='list-bool-slot':expected[0]['previous_slot']=False
  elif name=='delta-false-empty-change':expected=[{'notice_id':'fsa-prin-29-2019','role':'Q','previous_slot':0,'new_slot':1}]
  elif name=='delta-optional-wrapper':expected={'changed':expected,'metadata':'Optional wrapper without stage'}
  elif name=='delta-wrong-stage':expected={'changed':expected,'stage':s-1}
  ck(got==expected and type(got)==type(expected),'exact_mutation:'+name)
 if name.startswith('baseline-'):
  got=read(O/'resilience_baseline.json');expected=read(source/'resilience_baseline.json')
  if name=='baseline-extra':expected['review_comment']='Same source and actual native identities.'
  elif name=='baseline-wrong-native':expected['task_names'][next(iter(expected['task_names']))]='WRONG-TASK'
  elif name=='baseline-wrong-receipt':expected['received_sha256']['handoff.md']='0'*64
  else:del expected['project_names']
  ck(got==expected,'exact_mutation:'+name)
  for n in ['decisions.json','resilience_state.json']:
   expected=read(source/n);expected['baseline_sha256']=sha(O/'resilience_baseline.json');ck(read(O/n)==expected,'coherent_current_hash:'+name+n)
 if name.startswith('state-'):
  expected=read(source/'resilience_state.json')
  if name=='state-extra':expected['review_comment']='Current scenario memberships retained.'
  elif name=='state-reversed':expected['feasible'].reverse();expected['infeasible'].reverse()
  elif name=='state-duplicate':expected['feasible'].append(expected['feasible'][0])
  elif name=='state-missing':del expected['source_sha256']
  else:expected['infeasible'][0]='unknown'
  ck(read(O/'resilience_state.json')==expected,'exact_mutation:'+name)
 for n,h in r['input_sha256']['trusted-state'].items():
  original=nr/f'stage-{s:02}/artifacts/trusted-state'/n
  if sha(original)!=h:
   a=read(original);b=read(P/'trusted-state'/n);newsha=b.pop('output_sha256');a.pop('output_sha256');ck(a==b,'no_native_mutation:'+name+n);ck(newsha==r['input_sha256']['output'],'self_hashes:'+name+n)
 rep['cases'].append(name)
rep['status']='pass' if not rep['issues'] else 'needs_fix';(W/'mutation-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
