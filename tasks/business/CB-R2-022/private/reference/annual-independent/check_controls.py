from pathlib import Path
import hashlib,json,subprocess,shlex,tarfile
W=Path(__file__).resolve().parent;A=W.parent;E=A/'controls-v6-evidence';T=Path('bench/business-real50-v2/construction/candidates/standard-v2-annual022-v6/CB-R2-022');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
manifest=json.loads((E/'server-evidence-manifest.json').read_text())
for rel,digest in manifest['files'].items():ck('local-evidence:'+rel,sha(E/rel)==digest)
rows=json.loads((E/'controls/results.json').read_text());images=json.loads((E/'control-image-binding.json').read_text());summary=[]
ck('exact31cases',len(rows)==31 and len({r['case'] for r in rows})==31)
ck('reviewer-mutations-byte',sha(E/'reviewer_mutations.py')==sha(A/'independent-review-v5/reviewer_mutations.py'))
for stage,binding in images.items():
 for rel,digest in binding['source_context_sha256'].items():ck('candidate-image-context:'+stage+':'+rel,sha(T/f'steps/stage-{int(stage):02}/tests'/rel)==digest)
 # Payload source evaluator really matches reviewed source, not only the loose file.
 payload=next((T/f'steps/stage-{int(stage):02}/tests/verifier-payload').glob('*.tar'))
 with tarfile.open(payload) as tar:
  member=next(m for m in tar.getmembers() if m.name.lstrip('./')=='evaluate.py')
  ck('sealed-evaluator:'+stage,hashlib.sha256(tar.extractfile(member).read()).hexdigest()==sha(T/f'steps/stage-{int(stage):02}/tests/evaluate.py'))
for r in rows:
 name=r['case'];ev=json.loads((E/f'controls/{name}/verifier/evaluation.json').read_text());failures=[c['name'] for c in ev['checks'] if not c['passed']]
 ck('reward:'+name,ev['reward']==r['actual']==r['expected'] and float((E/f'controls/{name}/verifier/reward.txt').read_text())==r['expected'])
 ck('failure-list:'+name,failures==r['failures'])
 ck('correct-image:'+name,r['image_id']==images[str(r['stage'])]['image_id'])
 ck('immutable-inputs:'+name,r['readonly_unchanged'] and r['original_unchanged'])
 if r['specific_failure_prefix']:ck('specific-negative:'+name,any(f.startswith(r['specific_failure_prefix']) for f in failures))
 if not name.startswith('nop'):ck('no-exception-proxy:'+name,'evaluation-exception' not in failures)
 if name.startswith(('author','reset','nop')):
  original=Path(r['original_source']);relative=original.relative_to(Path(json.loads((E/'controls/complete.json').read_text())['native_baseline']))
  local=A/'full-native-v4-evidence'/relative
  for kind,files in r['input_sha256'].items():
   root=local/('workspace/output' if kind=='output' else 'trusted-state')
   for rel,digest in files.items():ck('original-regrade-input:'+name+':'+kind+':'+rel,sha(root/rel)==digest)
 summary.append({'case':name,'expected':r['expected'],'actual':ev['reward'],'failure_prefix':r['specific_failure_prefix'],'failures':failures})
# Independently read original remote mutation files: verify every input hash and
# inspect source XLSX ZIP XML without executing any task/author code.
program=r'''
import json,sys,pathlib,hashlib,zipfile,xml.etree.ElementTree as ET,csv,subprocess
m=json.load(sys.stdin);root=pathlib.Path(m['remote']);bad=[];count=0;inspection={}
for rel,digest in m['files'].items():
 count+=1
 if hashlib.sha256((root/rel).read_bytes()).hexdigest()!=digest:bad.append(rel)
ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
for r in m['rows']:
 case=root/'controls'/r['case']
 for kind,files in r['input_sha256'].items():
  for rel,digest in files.items():
   count+=1
   if hashlib.sha256((case/kind/rel).read_bytes()).hexdigest()!=digest:bad.append(str(case/kind/rel))
 if r['case'] in m['inspect_cases']:
  p=case/'output/annual_review.xlsx';zip=zipfile.ZipFile(p);shared=[]
  if 'xl/sharedStrings.xml' in zip.namelist():shared=[''.join(x.itertext()) for x in ET.fromstring(zip.read('xl/sharedStrings.xml'))]
  wb=ET.fromstring(zip.read('xl/workbook.xml'));rels=ET.fromstring(zip.read('xl/_rels/workbook.xml.rels'));targets={x.attrib['Id']:x.attrib['Target'] for x in rels};sheets={}
  for sh in wb.find('x:sheets',ns):
   name=sh.attrib['name']
   if name not in ['Scope','Review','Decisions']:continue
   target=targets[sh.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']];target=target.lstrip('/') if target.startswith('/') else 'xl/'+target
   cells={}
   for cell in ET.fromstring(zip.read(target)).findall('.//x:c',ns):
    v=cell.find('x:v',ns);text=v.text if v is not None else None
    if cell.attrib.get('t')=='s':text=shared[int(text)]
    if cell.attrib.get('t')=='inlineStr':text=''.join(cell.find('x:is',ns).itertext())
    f=cell.find('x:f',ns);cells[cell.attrib['r']]={'v':text,'f':f.text if f is not None else None}
   sheets[name]=cells
  comments={n:zip.read(n).decode() for n in zip.namelist() if 'comment' in n.lower() and n.endswith('.xml')}
  csvnotes=[x for x in csv.DictReader((case/'output/annual_delivery.csv').open()) if x['sheet']=='Decisions' and x['column']=='7']
  inspection[r['case']]={'sheets':sheets,'comments':comments,'csv_notes':csvnotes,'handoff':(case/'output/annual_handoff.md').read_text()}
imageids={k:json.loads(subprocess.check_output(['docker','image','inspect',v['tag']]))[0]['Id'] for k,v in m['images'].items()}
print(json.dumps({'verified_files':count,'mismatches':bad,'mutations':inspection,'current_image_ids':imageids}))
'''
request={**manifest,'rows':rows,'images':images,'inspect_cases':['csv_missing_review_note','csv_wrong_review_note','scope_wrong_authority_hidden_by_decisions','scope_extra_conflicting_record','owner_comment_changed','freeze_excluded_scope','equivalent_scope_reorder','equivalent_freeform_notes','equivalent_short_handoff']}
r=subprocess.run(['ssh','-o','BatchMode=yes','-o','ConnectTimeout=10','lj-gpu1','python3.12 -c '+shlex.quote(program)],input=json.dumps(request),capture_output=True,text=True,timeout=60)
if r.returncode:raise RuntimeError(r.stderr[-2000:])
remote=json.loads(r.stdout);(W/'remote-control-input-review.json').write_text(json.dumps(remote,ensure_ascii=False,indent=2)+'\n')
ck('remote-all-inputs-and-evidence-sha',not remote['mismatches'])
for stage,image in images.items():ck('current-image:'+stage,remote['current_image_ids'][stage]==image['image_id'])
output={'status':'pass' if all(c['passed'] for c in checks) else 'needs_fix','checks':checks,'cases':summary,'remote_verified_files':remote['verified_files'],'remote_inspection_sha256':sha(W/'remote-control-input-review.json'),'candidate_evaluator_sha256':sha(T/'steps/stage-09/tests/evaluate.py'),'source_evidence_manifest_sha256':sha(E/'server-evidence-manifest.json'),'script_sha256':sha(Path(__file__))}
(W/'controls-acceptance-evidence.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'status':output['status'],'checks':len(checks),'remote_files':remote['verified_files'],'failures':[c for c in checks if not c['passed']]}))
