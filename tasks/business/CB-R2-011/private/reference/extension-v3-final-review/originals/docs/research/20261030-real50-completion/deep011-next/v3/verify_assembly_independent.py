from pathlib import Path
import hashlib,json,subprocess,tarfile,tempfile,sys
R=Path('/Users/xfz/enisia/CoworkAgent');H=Path(__file__).resolve().parent;T=R/'bench/business-real50-v2/construction/candidates/reviewed011-extension-ready-v3/CB-R2-011';S=T.parents[1]/'root011-extension-v3/CB-R2-011';BASE=R/'bench/business-real50-v2/tasks/CB-R2-011';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();r={'checks':0,'issues':[]}
def ck(ok,msg):
 r['checks']+=1
 if not ok:r['issues'].append(msg)
ready=json.loads((H/'READY-FOR-ASSEMBLY-REVIEW.json').read_text());ck(sha(T/'release_manifest.json')==ready['manifest_sha256'],'ready_manifest')
for rel,h in json.loads((T/'release_manifest.json').read_text())['sha256'].items():ck(sha(T/rel)==h,'manifest:'+rel)
F=T/'private/reference/independent-extension-v3';mapping=json.loads((F/'original-path-map.json').read_text())
for rel,h in mapping['sha256'].items():ck(sha(F/mapping['root']/rel)==h,'mapped:'+rel)
for rel in [x['path'] for x in ready['component_reviews']]:
 review=json.loads((F/'originals'/rel).read_text())
 for p,h in review['evidence_sha256'].items():ck(p in mapping['sha256'] and mapping['sha256'][p]==h,'signed_path_map:'+p)
execution=[]
for folder in ['environment','public','steps','solution','tests']:
 for p in (S/folder).rglob('*'):
  if p.is_file():ck(sha(p)==sha(T/p.relative_to(S)),'execution:'+str(p.relative_to(S)));execution.append(str(p.relative_to(S)))
for st in range(1,7):
 for p in (BASE/f'steps/stage-{st:02}').rglob('*'):
  if p.is_file():ck(sha(p)==sha(T/p.relative_to(BASE)),'baseline:'+str(p.relative_to(BASE)))
archives=[]
for name,a in ready['archives'].items():
 p=T/a['path'];ck(sha(p)==a['sha256'],'archive_sha:'+name)
 with tarfile.open(p) as tf:
  members=[m for m in tf.getmembers() if m.isfile()];ck(len(members)==a['verified_members'],'archive_count:'+name)
  for m in members:
   ck(not Path(m.name).is_absolute() and '..' not in Path(m.name).parts,'safe_member:'+m.name)
   source=R/a['source']/m.name;ck(source.is_file() and hashlib.sha256(tf.extractfile(m).read()).hexdigest()==sha(source),'archive_member:'+name+':'+m.name)
 archives.append({'name':name,'members':len(members)})
for name in ['source_record.json','context_map.md','rights.md','reset_report.json','review.md','release_manifest.json','SOP-MAPPING.md','task.toml','instruction.md']:ck((T/name).is_file(),'sop:'+name)
meta=json.loads((T/'task.json').read_text());ck(meta['stages']==10 and 'dynamic_adaptation' in meta['design_targets'],'stage_feature');ck(meta['long_horizon_accepted'] is False and meta['long_horizon_claim'] is False,'no_long_horizon_overclaim')
with tempfile.TemporaryDirectory(prefix='review011-portable-') as td:
 root=Path(td);E=root/'evidence';E.mkdir()
 with tarfile.open(T/'private/validation/extension-v3/native-v1.tar.gz') as tf:tf.extractall(E,filter='data')
 report=H/'independent-portable-replay.json';args=[sys.executable,str(F/'verify_source.py'),'--task-dir',str(T),'--raw-source',str(F/'raw-source.csv'),'--evidence',str(E),'--report',str(report)]
 run=subprocess.run(args,cwd=root,capture_output=True,text=True,timeout=180);(H/'independent-portable-replay.log').write_text(run.stdout+run.stderr);ck(run.returncode==0,'portable_exit');out=json.loads(report.read_text());r['portable_replay']=out;ck(not out.get('failures'),'portable_failures')
r['status']='pass' if not r['issues'] else 'needs_fix';r['archives']=archives;r['execution_files_unchanged']=len(execution);(H/'assembly-checks-independent.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps({k:v for k,v in r.items() if k!='portable_replay'},indent=2))
