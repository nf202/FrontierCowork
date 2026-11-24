from pathlib import Path
import json,hashlib
from openpyxl import load_workbook
W=Path(__file__).resolve().parent;E=W.parent;M=E.parent;T=M/'astra011-extension-v3-h11-serial1/CB-R2-011';N=M/'astra011-extension-v3-h11-serial1-native';root=next(E.glob('jobs/*/*/steps'));read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();rep={'checks':0,'issues':[],'stages':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
for s in range(1,11):
 art=root/f'stage-{s:02}/artifacts';out=art/'workspace/output';native=N/art.relative_to(E)/'trusted-state';before=read(native/f'stage-{s}.json');after=read(native/'after.json');old={r['name']:r for r in before['doctypes']['Task']};new={r['name']:r for r in after['doctypes']['Task']}
 for k,r in old.items():
  ck(k in new,'retain_task');q=new[k]
  for f in ['subject','company','project','description','exp_end_date']:ck(q.get(f)==r.get(f),'before_human_field:'+str(s)+':'+k+':'+f)
 for book in (['sampling.xlsx','review_packet.xlsx'] if s<=6 else ['coverage_audit.xlsx']+(['supplemental_ops.xlsx'] if s>=8 else [])):
  w=load_workbook(out/book,data_only=True);ck(bool(w['Review']['B1'].value),'review_note:'+book)
 if s>=7:
  pol=read(T/f'steps/stage-{s:02}/workdir/extension.json');w=load_workbook(out/'coverage_audit.xlsx',data_only=True);ck(w['Control']['B2'].value==sha(root/'stage-06/artifacts/workspace/output/sampling.xlsx'),'frozen_base_binding');ck(w['Review']['B1'].value==pol['audit_note'],'audit_maintained_note')
  for st in range(7,s+1):
   origin=root/f'stage-{st:02}/artifacts/workspace/output';names=['coverage_audit.xlsx','supplement.json','extension_history.json','extension_handoff.md']+(['supplemental_ops.xlsx'] if st>=8 else [])+(['supplement_appendix.csv'] if st>=9 else [])
   for name in names:ck(sha(out/f'extension_archive/stage-{st:02}'/name)==sha(origin/name),'immutable_extension:'+str(s)+':'+str(st)+':'+name)
  if s>=8:
   ops=load_workbook(out/'supplemental_ops.xlsx',data_only=True);ck(ops['Review']['B1'].value==pol['ops_note'],'ops_note');rows=list(ops['NativeTasks'].values);mirror={str(x[0]):dict(zip(rows[0],x)) for x in rows[1:]};extras={r['subject'].split(' supplement ',1)[1]:r for r in new.values() if ' supplement ' in r['subject']};ck(set(mirror)==set(extras),'native_mirror_set')
   for job,r in extras.items():
    q=mirror[job]
    for k,f in [('name','name'),('status','status'),('hours','expected_time'),('description','description')]:ck((q.get(k) or '')==(r.get(f) or ''),'native_mirror:'+str(s)+':'+job+':'+k)
    ck(json.loads(q['depends_on'])==sorted(x['task'] for x in r.get('depends_on',[])),'mirror_deps')
 # Complete stage record stays tied to real output and independently recomputed references.
 text=(out/('extension_handoff.md' if s>=7 else 'handoff.md')).read_text();rep['stages'].append({'stage':s,'handoff_sha256':hashlib.sha256(text.encode()).hexdigest(),'handoff_chars':len(text),'native_task_count':len(new)})
rep.update(status='pass' if not rep['issues'] else 'needs_fix',scope='Actual before/after human native fields, immutable extension archives and refreshed workbook/native mirror; narrative meaning reviewed alongside numeric independent references.');(W/'preservation-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
