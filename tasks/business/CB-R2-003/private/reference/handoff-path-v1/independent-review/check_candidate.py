from pathlib import Path
import json,hashlib,tomllib,tarfile,io
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];B=R/'bench/business-real50-v2';read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=0;bindings={}
def ck(v,n):
 global checks
 assert v,n;checks+=1
def bind(p):bindings[str(p.relative_to(R))]=sha(p)
ready=read(H/'READY-FOR-REVIEW.json');images=read(H/'actual-controls/image-binding.json');old="ck('handoff_present',bool(Path('/workspace/output/handoff.md').read_text().strip()))";new="ck('handoff_present',any(p.is_file() and bool(p.read_text().strip()) for p in [Path('/workspace/output/handoff.md'),Path('/workspace/handoff.md')]))"
for item in ready['candidates']:
 t=R/item['candidate'];o=B/'tasks'/item['task_id'];ck(sha(t/'release_manifest.json')==item['manifest_sha256'],'candidate_manifest');bind(t/'release_manifest.json')
 for n,h in read(t/'release_manifest.json')['sha256'].items():ck(sha(t/n)==h,'file:'+n)
 delta=read(t/'private/validation/handoff-path-v1/execution-delta.json');ck(len(delta['changed'])==25,'25paths')
 for n,h in delta['before'].items():ck(sha(o/n)==h,'original_unchanged:'+n)
 for n,h in delta['after'].items():ck(sha(t/n)==h,'execution:'+n)
 a=tomllib.loads((o/'task.toml').read_text());b=tomllib.loads((t/'task.toml').read_text());ck(b['artifacts']==[{'source':'/workspace/handoff.md','service':'main'}]+a['artifacts'],'artifact_append');b['artifacts']=a['artifacts'];ck(a==b,'only_artifact_change')
 for n in delta['changed']:ck(n=='task.toml' or n.startswith('tests/') or n.startswith('steps/') and '/tests/' in n,'scoring_only')
 for context in [t/'tests',*sorted(t.glob('steps/*/tests'))]:
  rel=context.relative_to(t);a=(o/rel/'evaluate.py').read_text();b=(context/'evaluate.py').read_text();ck(a.count(old)==1 and a.replace(old,new)==b,'single_expression_change');ck((context/'spec.json').read_bytes()==(o/rel/'spec.json').read_bytes(),'same_business_spec');ck((context/'test.sh').read_bytes()==(o/rel/'test.sh').read_bytes(),'same_invocation');stage=read(context/'spec.json')['stage'];ck({str(p.relative_to(context)):sha(p) for p in context.rglob('*') if p.is_file()}==images[f"{item['task_id']}-s{stage}"]['context_sha256'],'actual_context');ck(images[f"{item['task_id']}-s{stage}"]['architecture']=='amd64','architecture')
  with tarfile.open(next(context.glob('verifier-payload/*.tar'))) as tar:
   for member in tar:
    ck(member.isfile() and not Path(member.name).is_absolute() and '..' not in Path(member.name).parts,'safe_seal_member');ck(tar.extractfile(member).read()==(context/member.name).read_bytes(),'sealed_exact')
 bind(t/'EXECUTION-FROZEN.json');bind(t/'private/validation/handoff-path-v1/execution-delta.json')
E=H/'actual-controls'
for n,h in read(E/'download-binding.json')['sha256'].items():ck(sha(E/n)==h,'actual_control_download:'+n);bind(E/n)
rows=read(E/'controls/results.json');ck(len(rows)==48,'48controls');ck({(r['task_id'],r['stage'],r['mode']) for r in rows}=={(i['task_id'],s,m) for i in ready['candidates'] for s in range(1,4) for m in ['root','output']}|{(i['task_id'],3,m) for i in ready['candidates'] for m in ['missing','blank']},'exact_controls')
for r in rows:
 d=E/'controls'/f"{r['task_id']}-s{r['stage']}-{r['mode']}";v=read(d/'verifier/evaluation.json');failed=[x['name'] for x in v['checks'] if not x['passed']];positive=r['mode'] in ['root','output'];ck(v['reward']==int(positive),'actual_reward');ck(failed==([] if positive else ['handoff_present']),'target_only');ck(r['original_unchanged'] and r['readonly_unchanged'],'original_retention')
 original=r['original_sha256'];submitted=r['submitted_sha256'];expected=dict(original)
 if r['mode'] in ['root','missing']:expected.pop('output/handoff.md',None)
 # Input inventory includes output/ prefix; submission inventory is scoped to output.
 expected={n.removeprefix('output/'):h for n,h in expected.items() if n.startswith('output/')}
 if r['mode']=='blank':expected['handoff.md']=hashlib.sha256(b' \n\t').hexdigest()
 ck(expected==submitted,'only_handoff_varied');ck(r['root_handoff_sha256']==(original.get('output/handoff.md') if r['mode']=='root' else hashlib.sha256(b'\n').hexdigest() if r['mode']=='blank' else None),'root_exact')
for p in [Path(__file__),H/'READY-FOR-REVIEW.json',H/'candidate-binding.json',E/'download-binding.json']:bind(p)
rep={'status':'pass','checks':checks,'candidates':ready['candidates'],'evidence_sha256':bindings};(W/'candidate-controls-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(checks)
