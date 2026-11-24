from pathlib import Path
import csv,json,hashlib,tarfile,tempfile,subprocess,sys,shutil
from openpyxl import load_workbook
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'retail006/independent-review-v1';T=R/'bench/business-real50-v2/construction/candidates/standard-v2-invoice006-v1/CB-R2-006';OLD=R/'bench/business-real50-v2/tasks/CB-R2-006';M=R/'docs/materials/20261101-business-real50-v2/retail006-invoice-projections-v1';ref=json.loads((O/'portable-reference.json').read_text());h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
def content(rows):return hashlib.sha256(json.dumps([[r[k] for k in ref['source_fields']] for r in sorted(rows,key=lambda r:int(r['source_row']))],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
for stage in range(1,11):
 folder=T/f'steps/stage-{stage:02}';expected=ref['stages'][str(stage)];docs=list((folder/'workdir/invoices').glob('*.json'));ck('incremental-stage:'+str(stage),sorted(p.stem for p in docs)==expected['new_invoice_ids'])
 for p in docs:ck('exact-reviewed-projection:'+str(stage)+':'+p.stem,h(p)==h(M/p.name))
 ck('no-full-public-csv:'+str(stage),not any((folder/'workdir'/name).exists() for name in ['source.csv','lineage_source.csv']))
 text=(folder/'workdir/setup.sh').read_text();ck('setup-no-old-source-copy:'+str(stage),'$HERE/source.csv' not in text and '$HERE/lineage_source.csv' not in text)
 spec=json.loads((folder/'tests/invoice_inputs.json').read_text());ck('complete-invoice-spec:'+str(stage),set(spec['files'])==set(expected['documents']))
 for key,d in expected['documents'].items():ck('spec-original-invoice-binding:'+str(stage)+':'+key,spec['files'][key]=={'sha256':d['source_file_sha256'],'source_row_ids':d['source_row_ids']})
 rows=list(csv.DictReader((folder/'tests/source.csv').open()));ck('independent-canonical-content:'+str(stage),content(rows)==expected['source_content_sha256'] and len(rows)==expected['source_rows'])
 payloads=list((folder/'tests/verifier-payload').glob('*.tar'));ck('one-private-payload:'+str(stage),len(payloads)==1)
 with tarfile.open(payloads[0]) as tar:
  for item in tar.getmembers():
   if item.isfile():ck('sealed:'+str(stage)+':'+item.name,tar.extractfile(item).read()==(folder/'tests'/item.name.lstrip('./')).read_bytes())
 for p in (OLD/f'steps/stage-{stage:02}/workdir').rglob('*'):
  if p.is_file() and p.name not in ['source.csv','lineage_source.csv','setup.sh','stage_instruction.md']:
   new=folder/'workdir'/p.relative_to(OLD/f'steps/stage-{stage:02}/workdir');ck('original-policy-human-script:'+str(stage)+':'+p.name,new.exists() and h(new)==h(p))
for base in ['public/input','environment/public/input']:
 ck('no-full-initial-csv:'+base,not any((T/base/p).exists() for p in ['source.csv','lineage_source.csv']));ck('initial39-only:'+base,{p.stem for p in (T/base/'invoices').glob('*.json')}==set(ref['stages']['1']['received_invoice_ids']))
 orig=load_workbook(OLD/base/'reconciliation.xlsx');current=load_workbook(T/base/'reconciliation.xlsx');rows=list(current['Source'].iter_rows(min_row=2,values_only=True));ck('39-source-preview:'+base,len(rows)==39 and len({r[1] for r in rows})==39);oldnotes={str(r[0]):r[-1] for r in orig['Source'].iter_rows(min_row=2,values_only=True) if r[-1]};newnotes={str(r[0]):r[-1] for r in rows if r[-1]};ck('exact-all-existing-human-notes:'+base,oldnotes==newnotes and set(oldnotes)=={'54382'})
 original={str(r[0]):list(r) for r in orig['Source'].iter_rows(min_row=2,values_only=True) if r[0]}
 for row in rows:ck('preview-original-eight-strings:'+base+':'+row[0],list(row[:8])==original[row[0]][:8] and all(type(v) is str for v in row[:8]))
 for sheet in ['Accounts','Review','Control']:ck('original-other-sheet-values:'+base+':'+sheet,list(current[sheet].values)==list(orig[sheet].values))
compose=json.loads((T/'environment/docker-compose.yaml').read_text());main=compose['services']['main'];ck('solver-only-workspace-mount',main['volumes']==['workspace:/workspace']);docker=(T/'environment/Dockerfile').read_text();ck('no-context-copy-to-solver',not any(line.strip().startswith(('COPY ','ADD ')) for line in docker.splitlines()));ck('public-no-author-helper',not any(p.name in ['invoice_inputs.py','invoice_verify.py','solve.py','evaluate.py'] for root in ['public','environment/public'] for p in (T/root).rglob('*') if p.is_file()))
with tempfile.TemporaryDirectory(prefix='006 standalone invoice reference ') as name:
 temp=Path(name);task=temp/'task';shutil.copy2(O/'portable_reference.py',temp/'reference.py');needed=list(ref['input_files'])+['public/input/commission.json','provenance/invoice-source-review/source-checks.json']
 for rel in needed:(task/rel).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(T/rel,task/rel)
 work=temp/'unrelated';work.mkdir();result=subprocess.run([sys.executable,'-I',str(temp/'reference.py'),'--task',str(task),'--output',str(temp/'ref.json')],cwd=work,capture_output=True,text=True);ck('isolated-no-author-scorer-exit',result.returncode==0);ck('isolated-source-reference-identical',(temp/'ref.json').read_bytes()==(O/'portable-reference.json').read_bytes())
meta=json.loads((T/'task.json').read_text());ck('no-measurement-claim',meta['features_accepted']==[] and meta['current_version_model_runs']==0 and meta['long_horizon_claim'] is False);source=json.loads((T/'source_record.json').read_text());ck('source-counts-separate',source['invoice_unit_delivery']['source_dataset_count']==1 and source['invoice_unit_delivery']['original_invoice_documents']==0 and source['invoice_unit_delivery']['effective_resource_acceptance'] is False)
report={'status':'pass' if all(c['passed'] for c in checks) else 'needs_fix','scope':'Invoice source/reference/input-isolation/static assembly checks only; design findings and runtime acceptance separate.','check_count':len(checks),'checks':checks,'candidate_files':{str(p.relative_to(T)):h(p) for p in T.rglob('*') if p.is_file() and '__pycache__' not in p.parts},'reference_sha256':h(O/'portable-reference.json'),'source_recovery':'54 complete projected units checked against entire original CSV in reference generation; standalone reference using original projection bytes yields identical result.','limitations':['Mount/Dockerfile static inspection is not runtime image/namespace leak verification.','Existing full output archives legitimately persist after first reconstruction.','No external model, fresh native execution or effective-resource count accepted.'],'model_calls':0};(O/'static-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(checks),[c for c in checks if not c['passed']][:10])
