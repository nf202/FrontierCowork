from pathlib import Path
import hashlib,json,tarfile
R=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parent;H=D.parent;B=R/'bench/business-real50-v2';T=B/'construction/candidates/root006-lineage-ready-v4/CB-R2-006';OLD=B/'construction/candidates/root006-lineage-ready-v3/CB-R2-006';S=B/'construction/candidates/root006-lineage-v4/CB-R2-006';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[],'archives':{}}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
receipt=read(H/'READY-FOR-INDEPENDENT-REVIEW-v4.json');ck(sha(T/'release_manifest.json')==receipt['manifest_sha256'],'receipt_manifest')
for n,h in read(T/'release_manifest.json')['sha256'].items():ck((T/n).exists() and sha(T/n)==h,'manifest:'+n)
for n,h in read(T/'EXECUTION-FROZEN.json')['files'].items():ck((T/n).exists() and sha(T/n)==h,'execution_frozen:'+n)
delta=read(T/'private/validation/lineage-v4/execution-delta.json');ck(len(delta['unchanged_sha256'])==178,'unchanged178')
for n,h in delta['unchanged_sha256'].items():ck(sha(T/n)==sha(OLD/n)==sha(S/n)==h,'unchanged:'+n)
changed=set()
for prefix in ['environment','steps','public','solution','tests']:
 for p in (T/prefix).rglob('*'):
  if not p.is_file() or '__pycache__' in p.parts:continue
  n=str(p.relative_to(T))
  if not (OLD/n).exists() or sha(p)!=sha(OLD/n):changed.add(n);ck(any(n.startswith(f'steps/stage-{i:02}/tests/') for i in range(6,11)),'only_scorer:'+n);ck(sha(p)==sha(S/n),'scorer_source:'+n)
ck(changed==set(delta['changed_files']),'exact_delta')
E=H/'revision-v4';download=read(E/'download-binding.json')
for n,h in download['sha256'].items():ck(sha(E/n)==h,'download:'+n)
results=read(E/'revision-controls-v4/results.json');ck(len(results)==43,'controls43');ck(sum(x['case'].startswith(('author','nop','reset')) for x in results)==15,'frozen_regrades15')
for x in results:ck(x['matched'] and x['original_unchanged'] and x['readonly_unchanged'],'control:'+x['case'])
# Bind all original native evidence and signed previous independent audit to current assembly.
prior=read(H/'independent-review-v3/REVIEW.json');ck(prior['status']=='needs_fix' and len(prior['blocking_findings'])==2,'prior_preserved')
for n,h in prior['evidence_sha256'].items():ck((R/n).is_file() and sha(R/n)==h,'prior_signed:'+n)
for ab in (T/'private/validation').rglob('archive-bindings.json'):
 rel=str(ab.relative_to(T))
 for name,record in read(T/rel).items():
  archive=T/record['path'];ck(sha(archive)==record['sha256'],'archive:'+name);expected=record.get('members',record.get('member_sha256'));seen=set()
  with tarfile.open(archive,'r|gz') as tar:
   for m in tar:
    ck(m.isfile() and m.name not in seen,'member_unique:'+name+m.name);seen.add(m.name);ck(hashlib.sha256(tar.extractfile(m).read()).hexdigest()==expected[m.name],'member_bytes:'+name+m.name)
  ck(seen==set(expected),'member_population:'+name);rep['archives'][rel+':'+name]=len(seen)
# Bind uploaded runtime and sealed tar contents to current package, not merely local copies.
upload=read(E/'upload-manifest.json')['sha256']
for n,h in read(T/'EXECUTION-FROZEN.json')['files'].items():ck(upload.get('CB-R2-006/'+n)==h,'uploaded_execution:'+n)
for stage in range(6,11):
 tests=T/f'steps/stage-{stage:02}/tests'
 for archive in (tests/'verifier-payload').glob('*.tar'):
  with tarfile.open(archive) as tar:
   for member in tar:
    if member.isfile():ck(hashlib.sha256(tar.extractfile(member).read()).hexdigest()==sha(tests/member.name),'sealed_payload:'+str(stage)+member.name)
rep.update(status='pass' if not rep['issues'] else 'needs_fix',manifest_sha256=sha(T/'release_manifest.json'));(D/'binding-checks.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep,indent=2))
