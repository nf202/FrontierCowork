from pathlib import Path
import json,hashlib,tarfile,ast
W=Path(__file__).resolve().parent;H=W.parent;R=H.parents[3]
M=H.parent/'model-measurement';C=R/'bench/business-real50-v2/construction/candidates/root016-policy-ready-v5/CB-R2-016';V=C/'private/validation/policy-v5';E=H/'actual-controls'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text())
rep={'checks':0,'issues':[],'controls':[]}
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
ck(sha(C/'release_manifest.json')=='885af1bd2e73a042958fd9387a8f467bb9a14dac25dea5eed0da7c04deba23ca','manifest')
for n,h in read(C/'release_manifest.json')['sha256'].items():ck(sha(C/n)==h,'manifest:'+n)
snapshot=read(M/'corpus-evaluation-h12-snapshot-v1.json');old=next(t['execution_sha256'] for t in snapshot['tasks'] if t['task_id']=='CB-R2-016');new=read(C/'EXECUTION-FROZEN.json')['files'];delta=read(V/'execution-delta.json');observed={n for n in old.keys()|new.keys() if old.get(n)!=new.get(n)}
ck(len(observed)==6 and observed==set(delta['changed']),'exact_delta')
ck(delta['original_frozen_execution_sha256']==old and delta['current_execution_sha256']==new,'delta_binding')
for n in observed:ck(n.startswith('steps/stage-03/tests/'),'stage3_scoring_only:'+n)
for n,h in new.items():ck(sha(C/n)==h,'execution:'+n)
for n,h in old.items():
 if n not in observed:ck(sha(C/n)==h,'unchanged:'+n)
for p in (C/'tests').rglob('*'):
 if p.is_file():ck(sha(p)==sha(C/'steps/stage-10/tests'/p.relative_to(C/'tests')),'root_stage10_alias:'+str(p))
for n,h in read(H/'candidate-binding.json')['sha256'].items():
 ck(sha(H/n)==h,'isolated_binding:'+n);ck(sha(C/Path(n).relative_to('candidate/CB-R2-016'))==h,'assembled:'+n)
for n,h in read(E/'download-binding.json')['sha256'].items():ck(sha(E/n)==h,'download:'+n)
archive=read(V/'archive-binding.json');ck(sha(C/archive['path'])==archive['sha256'],'archive');seen={}
with tarfile.open(C/archive['path'],'r|gz') as tar:
 for x in tar:
  ck(x.isfile() and x.name not in seen and '..' not in Path(x.name).parts and not Path(x.name).is_absolute(),'archive_safe');seen[x.name]=hashlib.sha256(tar.extractfile(x).read()).hexdigest()
ck(seen==archive['members'],'archive_inventory')
for n,h in seen.items():ck(sha(E/n)==h,'archive_member:'+n)
rows=read(E/'controls/results.json');ck(len(rows)==11 and len({v['case'] for v in rows})==11,'11_controls');ck(rows==read(V/'selected-control-results.json')['rows'],'selected_exact')
binding=read(E/'image-binding.json')
for row in rows:
 name=row['case'];case=E/'controls'/name;ev=read(case/'verifier/evaluation.json');score=ev.get('reward',int(ev.get('strict_pass',False)))
 ck(row['matched'] and row['readonly_unchanged'] and row['original_unchanged'] and row['actual']==row['expected']==score,'control:'+name)
 ck(row['image_id']==binding['old' if name=='original-model3' else 'new']['image_id'],'image:'+name)
 for n,h in row['submitted_sha256'].items():ck(sha(case/'output'/n)==h,'submitted:'+name+n)
 if row['source_path'].startswith('/shared/CoworkBench/03_Business_Operations/_work/real50v2-20261030-astra016-portfolio-v4-h12-serial2/'):
  for n,h in row['source_sha256'].items():
   base=M/('astra016-portfolio-v4-h12-serial2-native' if n.startswith('trusted-state/') else 'astra016-portfolio-v4-h12-serial2-evidence');art=next(base.glob('jobs/*/*/steps/stage-03/artifacts'));ck(sha(art/n)==h,'original_model:'+name+n)
 rep['controls'].append({'case':name,'expected':row['expected'],'actual':score,'failed_checks':len(row['failed']),'image_id':row['image_id']})
ctx=C/'steps/stage-03/tests';inventory={str(p.relative_to(ctx)):sha(p) for p in ctx.rglob('*') if p.is_file()}
ck(inventory==binding['new']['context_sha256'],'actual_built_context')
oldcode=M/'astra016-portfolio-v4-h12-serial2/CB-R2-016/steps/stage-03/tests/evaluate.py';newcode=ctx/'evaluate.py';oa=ast.parse(oldcode.read_text());na=ast.parse(newcode.read_text());f=lambda a:{n.name:ast.dump(n) for n in a.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
ck(f(oa)==f(na),'all_functions_unchanged')
os=oldcode.read_text();ns=newcode.read_text();start=ns.index(' # Region is a numeric primitive');end=ns.index(' if cfg.get(\'cross\'):',start)
reduced=ns[:start]+ns[end:]
reduced=reduced.replace("tmp=Path(tmp);pw=load_workbook(book)\n   if probe_pol['threshold']!=pol['threshold']:pw['Policy']['B2']=probe_pol['threshold']\n   if probe_pol['scope']!=pol['scope']:pw['Policy']['B3']=probe_pol['scope']", "tmp=Path(tmp);pw=load_workbook(book);pw['Policy']['B2']=probe_pol['threshold'];pw['Policy']['B3']=probe_pol['scope']")
ck(reduced==os,'only_conditional_changed_fields_and_scope_loop')
ck("region_choices=sorted({int(x[2]) for x in rows})+['all']" in ns and "check_book(load_workbook(tmp/'recalc.xlsx',data_only=True),rows,scope_policy,label)" in ns,'all_actual_source_scopes_checked')
ck(sha(M/'astra016-portfolio-v4-h12-serial2-independent/independent-review.json')=='097b339b419989a0e3c3ed33faeba91ae8e5bad79a00e72768ebe4de31c51c8c','original_needs_fix_retained')
rep.update(status='pass' if not rep['issues'] else 'needs_fix',candidate_manifest_sha256=sha(C/'release_manifest.json'),execution_files=len(new),changed_paths=len(observed),archive_members=len(seen))
(W/'assembly-review.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='controls'}))
