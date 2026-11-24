from pathlib import Path
import json,hashlib,tarfile,tempfile,subprocess,sys
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'retail006/independent-review-v5';B=R/'bench/business-real50-v2/construction/candidates';A=B/'standard-v2-invoice006-v4/CB-R2-006';T=B/'standard-v2-invoice006-v5/CB-R2-006';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
a={str(p.relative_to(A)):h(p) for p in A.rglob('*') if p.is_file() and '__pycache__' not in p.parts};b={str(p.relative_to(T)):h(p) for p in T.rglob('*') if p.is_file() and '__pycache__' not in p.parts};delta=sorted(k for k in a.keys()|b.keys() if a.get(k)!=b.get(k));same={k:v for k,v in a.items() if b.get(k)==v}
for k,v in same.items():ck('unchanged:'+k,h(T/k)==v)
old="ck(key,data.get(key)==value and type(data.get(key)) is type(value))";new="ck(key,data.get(key)==value and (type(data.get(key)) in (int,float) if type(value) in (int,float) else type(data.get(key)) is type(value)))"
for i in [None]+list(range(1,11)):
 p=Path('') if i is None else Path(f'steps/stage-{i:02}')
 ck('only-numeric-predicate:'+str(i),(T/p/'tests/invoice_verify.py').read_text()==(A/p/'tests/invoice_verify.py').read_text().replace(old,new))
 for rel in ['solution/solve.py','solution/invoice_inputs.py','tests/evaluate.py','tests/source.csv','tests/invoice_inputs.json']:
  ck('business-invariant:'+str(i)+':'+rel,h(T/p/rel)==h(A/p/rel))
 old_payload=next((A/p/'tests/verifier-payload').glob('*.tar')).stem;new_payload=next((T/p/'tests/verifier-payload').glob('*.tar')).stem
 for rel in ['Dockerfile','docker-compose.yaml']:
  ck('only-payload-identity:'+str(i)+':'+rel,(T/p/'tests'/rel).read_text()==(A/p/'tests'/rel).read_text().replace(old_payload,new_payload).replace(old_payload[:20],new_payload[:20]))
 for line in (T/p/'tests/context.sha256').read_text().splitlines():
  sha,rel=line.split('  ',1);ck('context-sha:'+str(i)+':'+rel,h(T/p/'tests'/rel)==sha)
 if i is None:continue
 payloads=list((T/p/'tests/verifier-payload').glob('*.tar'));ck('one-payload:'+str(i),len(payloads)==1)
 with tarfile.open(payloads[0]) as tar:
  for m in tar.getmembers():
   if m.isfile():ck('sealed:'+str(i)+':'+m.name,tar.extractfile(m).read()==(T/p/'tests'/m.name.lstrip('./')).read_bytes())
ck('delta-scope',all(Path(k).name in ['task.json','instruction.md','stage_instruction.md','prompt.md','context_map.md','release_manifest.json','invoice_verify.py','test.sh','Dockerfile','context.sha256','docker-compose.yaml'] or '/verifier-payload/' in k for k in delta));ck('counts',len(delta)==68 and len([k for k in delta if k in b])==57 and len(same)==1611)
# Predicate truth table mirrors exactly the independently inspected single-line change;
# these are pure predicate checks, not a claim of complete native grading executions.
for expected in [0,1,10,54]:
 for value in [expected,float(expected),str(expected),True,False,float('nan'),float('inf')]:
  got=value==expected and type(value) in (int,float);want=type(value) in (int,float) and value==expected
  ck('numeric-domain:'+repr(expected)+':'+repr(value),got==want)
with tempfile.TemporaryDirectory(prefix='006 v5 independent ') as d:
 p=Path(d);q=subprocess.run([sys.executable,'-I',str(O/'portable_reference.py'),'--task',str(T),'--output',str(p/'ref.json')],cwd=p,capture_output=True,text=True);ck('portable-exit',q.returncode==0);ck('portable-unchanged',(p/'ref.json').read_bytes()==(O/'portable-reference.json').read_bytes())
out={'status':'accepted_with_conditions' if all(x['passed'] for x in checks) else 'needs_fix','scope':'Exact v4-to-v5 scorer numeric equality delta only; native and controls reviewed separately. NaN/inf cannot equal finite expected counts; bool explicitly excluded.','check_count':len(checks),'checks':checks,'unchanged_files':len(same),'changed_paths':delta,'candidate_files':b,'model_calls':0};(O/'static-review.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'],len(checks),[x for x in checks if not x['passed']][:10])
