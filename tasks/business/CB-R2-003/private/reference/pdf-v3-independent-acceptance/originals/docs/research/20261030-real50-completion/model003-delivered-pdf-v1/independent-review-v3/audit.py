from pathlib import Path
import json,hashlib,tarfile,re,difflib
from pypdf import PdfReader
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3];C=R/'bench/business-real50-v2/construction/candidates/root003-delivered-pdf-ready-v3/CB-R2-003';O=R/'bench/business-real50-v2/tasks/CB-R2-003';E=H/'evidence-v2';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ready=read(H/'READY-FOR-REVIEW-v3.json');ck(sha(C/'release_manifest.json')==ready['manifest_sha256'],'seal')
for root,m in [(C,'release_manifest.json'),(E,'download-binding.json')]:
 for n,h in read(root/m)['sha256'].items():ck(sha(root/n)==h,'digest:'+n)
new=read(C/'EXECUTION-FROZEN.json')['files'];old={}
for part in ['environment','public','steps','tests','solution']:
 for p in (O/part).rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts:old[str(p.relative_to(O))]=sha(p)
old.update({n:sha(O/n) for n in ['instruction.md','task.toml']});changes={n for n in set(old)|set(new) if old.get(n)!=new.get(n)}
ck(all(n.startswith('tests/') or re.match(r'steps/stage-0[1-3]/tests/',n) for n in changes),'only_scoring')
for n,h in new.items():ck(sha(C/n)==h,'execution:'+n)
rep['diffs']={}
for prefix in ['tests']+[f'steps/stage-{s:02}/tests' for s in range(1,4)]:
 p=Path(prefix);lines=(C/p/'context.sha256').read_text().splitlines();names={line.split()[1] for line in lines}|{'context.sha256'};tar=next((C/p/'verifier-payload').iterdir());seen=set()
 with tarfile.open(tar) as tf:
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'safe_member');seen.add(m.name);ck(tf.extractfile(m).read()==(C/p/m.name).read_bytes(),'payload:'+prefix+':'+m.name)
 ck(seen==names,'payload_complete')
 for line in lines:h,n=line.split();ck(sha(C/p/n)==h,'context:'+n)
 for n in names-{'context.sha256'}:
  if n=='delivered_pdf.py':
   original=(H/n).read_text();expected=original.replace("    report['checks'].extend(checks)\n","    report['checks'].extend(checks)\n    if 'passed' in report: report['passed']=sum(bool(c['passed']) for c in report['checks'])\n    if 'total' in report: report['total']=len(report['checks'])\n");ck((C/p/n).read_text()==expected,'pdf_shared_with_counterfix')
  elif n=='test.sh':ck((C/p/n).read_bytes()==(O/p/n).read_bytes()+b'python3 /tests/delivered_pdf.py\n','only_append')
  else:ck((C/p/n).read_bytes()==(O/p/n).read_bytes(),'old_scorer_same:'+n)
 for n in ['Dockerfile','docker-compose.yaml']:
  norm=lambda t:re.sub('[a-f0-9]{20,64}','<SHA>',t)
  ck(norm((C/p/n).read_text())==norm((O/p/n).read_text()),'seal_only:'+n)
for label,a in read(C/'private/validation/delivered-pdf-v2/archive-bindings.json').items():
 ck(sha(C/a['path'])==a['sha256'],'archive:'+label);seen={}
 with tarfile.open(C/a['path'],'r|gz') as tf:
  for m in tf:
   ck(m.isfile() and m.name not in seen and '..' not in Path(m.name).parts and not Path(m.name).is_absolute(),'archive_safe');seen[m.name]=hashlib.sha256(tf.extractfile(m).read()).hexdigest()
 ck(seen==a['member_sha256'],'archive_inventory')
rows=read(E/'controls/results.json');ck(len(rows)==11,'11controls')
for r in rows:
 d=E/'controls'/r['case'];ev=read(d/'verifier/evaluation.json');ck(ev['reward']==r['expected']==r['actual'] and r['matched'] and r['readonly_unchanged'] and r['original_unchanged'],'control:'+r['case'])
 for n,h in r['input_sha256'].items():ck(sha(d/'output'/n)==h,'artifact:'+r['case']+n)
 if not r['case'].startswith('old'):ck(ev['passed']==sum(c['passed'] for c in ev['checks']) and ev['total']==len(ev['checks']),'counts:'+r['case'])
 if r['case'][:3]!='nop':
  pdf=PdfReader(d/'output/dashboard.pdf');ck(len(pdf.pages)==(2 if 'two-pages' in r['case'] else 1),'actual_pagecount:'+r['case'])
  for pg in pdf.pages:
   w,h=float(pg.mediabox.width),float(pg.mediabox.height)
   if pg.rotation%180:w,h=h,w
   ck(abs(w-1190.55)<3 and abs(h-841.89)<3,'actual_A3:'+r['case'])
a=E/'controls/old-two-pages/output';b=E/'controls/corrected-two-pages/output';r=read(H/'independent-review-v2/replay-results.json');aa,bb=r['cases'][-2:];ck(aa['output_sha256']==bb['output_sha256'] and aa['actual']==1 and bb['actual']==0 and r['same_counterexample_bytes'],'independent_identical_counterexample');rep['original_counterexample_note']='Author duplicate PDFs differ by bytes; independent replay used the exact same old-two-page artifact against old and corrected images.'
rep.update(status='pass' if not rep['issues'] else 'needs_fix',candidate_manifest_sha256=ready['manifest_sha256'],changed_execution_paths=sorted(changes));(W/'audit-results.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
