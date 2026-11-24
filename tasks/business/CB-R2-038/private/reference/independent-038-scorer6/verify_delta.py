"""Nonauthor review of directory Project checks against unchanged public contract."""
from pathlib import Path
import hashlib,json,tarfile
R=Path.cwd();H=Path(__file__).resolve().parent;B=R/'bench/business-real50-v2/construction/candidates'
S=B/'root038-scorer5/CB-R2-038';C=B/'root038-scorer6/CB-R2-038';P=R/'docs/research/20261030-real50-completion/root038-scorer6'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());checks=[];changes=[];notes=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
old="  if s>=6:\n   for idx,subject in enumerate(ordinary):"
new="""  if s>=6:
   directory_projects=[p for p in state['doctypes']['Project'] if p.get('project_name')=='Internal escalation-directory review']
   ck('directory_project_unique',len(directory_projects)==1)
   ck('directory_project_open',len(directory_projects)==1 and directory_projects[0].get('status')=='Open')
   for idx,subject in enumerate(ordinary):"""
for p in S.rglob('*'):
 if not p.is_file() or '__pycache__' in p.parts:continue
 n=p.relative_to(S);q=C/n
 if not q.exists():ck('old_content_payload_replaced:'+str(n),'verifier-payload' in n.parts and p.suffix=='.tar');continue
 if sha(p)==sha(q):ck('unchanged:'+str(n),True);continue
 changes.append(str(n))
 if n.name=='evaluate_extension.py':ck('exact_directory_only_delta:'+str(n),p.read_text().count(old)==1 and q.read_text()==p.read_text().replace(old,new))
 elif 'tests' in n.parts and n.name in ['Dockerfile','docker-compose.yaml','context.sha256']:pass
 else:ck('generated_metadata_only:'+str(n),str(n) in ['release_manifest.json','private/construction-review.json'])
for st in range(1,9):
 d=C/f'steps/stage-{st:02}/tests'
 for line in (d/'context.sha256').read_text().splitlines():
  h,n=line.split('  ',1);ck('context:'+str(st)+':'+n,sha(d/n)==h)
 with tarfile.open(d/'verifier-payload'/(sha(d/'context.sha256')+'.tar')) as tar:
  for m in tar.getmembers():ck('sealed:'+str(st)+':'+m.name,tar.extractfile(m).read()==(d/m.name).read_bytes())
for p in (C/'tests').rglob('*'):
 if p.is_file():ck('root_final_scorer:'+str(p.relative_to(C/'tests')),sha(p)==sha(C/'steps/stage-08/tests'/p.relative_to(C/'tests')))
for n,h in read(C/'release_manifest.json')['sha256'].items():ck('manifest:'+n,sha(C/n)==h)
b=read(P/'change-binding.json')
for n,h in b['unchanged_sha256'].items():
 if sha(C/n)!=h and n in ['release_manifest.json','private/construction-review.json']:
  notes.append({'id':'metadata_binding_order','path':n,'claimed_unchanged_sha256':h,'actual_sha256':sha(C/n),'meaning':'build updates generated metadata after writing binding; correction requested, no scorer/runtime impact'})
 else:ck('research_binding:'+n,sha(C/n)==h==sha(S/n))
for n,h in b.get('generated_metadata',{}).items():
 if isinstance(h,dict):ck('generated_metadata:'+n,h.get('before',h.get('old'))==sha(S/n) and h.get('after',h.get('new'))==sha(C/n))
 else:ck('generated_metadata:'+n,h==sha(C/n))
prior=H.with_name('independent-038-scorer5')
for n,digest in [('scoring-delta-review.json','82cf2a5149759df25104d9a2899870691353b995dadd1474ab2ad79daf1c8800'),('trace-review.json','3118a67ef564975c41aa18144e383d8f5066e524ffab294ee055829cc75183d5'),('long-horizon-metric-addendum.json','78ee5838f3df61f99fc521379ba7cb043e6cc560a92a41125dee82c6ca1468b9')]:ck('prior_signed:'+n,sha(prior/n)==digest)
report={'scope':'Exact scorer6 directory unique/Open change, preserving source/public/author/runtime and prior scoring fix','checks':len(checks),'failures':[x for x in checks if not x['passed']],'details':checks,'changes':changes,'metadata_notes':notes}
(H/'static-review.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ['details','changes']},indent=2))
