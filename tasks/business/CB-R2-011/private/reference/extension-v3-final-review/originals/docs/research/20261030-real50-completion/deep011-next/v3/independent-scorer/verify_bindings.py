from pathlib import Path
import json,hashlib,difflib
ROOT=Path('/Users/xfz/enisia/CoworkAgent');D=Path(__file__).resolve().parents[1];E=D/'complete-evidence';T=ROOT/'bench/business-real50-v2/construction/candidates/root011-extension-v3/CB-R2-011';OLD=T.parents[1]/'group-a-011-extension-v2/CB-R2-011';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();r={'checks':0,'issues':[]}
def ck(ok,label):
 r['checks']+=1
 if not ok:r['issues'].append(label)
for rel,h in json.loads((E/'download-binding.json').read_text())['sha256'].items():ck(sha(E/rel)==h,'archive:'+rel)
for rel,h in json.loads((D/'upload.json').read_text())['sha256'].items():
 if rel.startswith('CB-R2-011/'):ck(sha(T/rel.split('/',1)[1])==h,'candidate:'+rel)
for x in json.loads((E/'regrade-summary.json').read_text()):
 p=E/f"native/{x['role']}/steps/stage-{x['stage']:02}/verifier/evaluation.json";j=json.loads(p.read_text());ck(j['reward']==x['expected'] and x['matches'],'native:'+str(p));ck(j['reward']==int(bool(j['checks']) and all(c['passed'] for c in j['checks'])),'native_checks:'+str(p))
for x in json.loads((E/'gap-controls/summary.json').read_text()):
 j=json.loads((E/'gap-controls'/x['case']/'verifier/evaluation.json').read_text());ck(j['reward']==x['expected'] and x['matches'],'control:'+x['case']);ck(j['reward']==int(bool(j['checks']) and all(c['passed'] for c in j['checks'])),'control_checks:'+x['case'])
for st in range(7,11):
 ck((T/f'steps/stage-{st:02}/tests/evaluate.py').read_bytes()==(T/'steps/stage-10/tests/evaluate.py').read_bytes(),'same_scorer:'+str(st))
for folder in ['environment','public','solution']:
 for p in (OLD/folder).rglob('*'):
  if p.is_file():ck(sha(p)==sha(T/p.relative_to(OLD)),'unchanged:'+str(p.relative_to(OLD)))
for st in range(1,11):
 for folder in ['solution','workdir']:
  for p in (OLD/f'steps/stage-{st:02}'/folder).rglob('*'):
   if p.is_file():ck(sha(p)==sha(T/p.relative_to(OLD)),'unchanged:'+str(p.relative_to(OLD)))
old=(OLD/'steps/stage-10/tests/evaluate.py').read_text();new=(T/'steps/stage-10/tests/evaluate.py').read_text();(D/'independent-scorer/scorer.diff').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='v2',tofile='v3')));r['status']='pass' if not r['issues'] else 'needs_fix';(D/'independent-scorer/bindings.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
