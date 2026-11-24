from pathlib import Path
import json,hashlib,tarfile,importlib.util,math
from openpyxl import load_workbook,Workbook
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'visual010/independent-review-v3';BASE=R/'bench/business-real50-v2/construction/candidates';A=BASE/'standard-v2-visual010-v2/CB-R2-010';T=BASE/'standard-v2-visual010-v3/CB-R2-010';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
a={str(p.relative_to(A)):h(p) for p in A.rglob('*') if p.is_file() and '__pycache__' not in p.parts};b={str(p.relative_to(T)):h(p) for p in T.rglob('*') if p.is_file() and '__pycache__' not in p.parts};same={k:v for k,v in a.items() if b.get(k)==v};delta={k for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
for rel,sha in same.items():ck('unchanged:'+rel,h(T/rel)==sha)
ck('only-geometry-and-metadata',all(k in ['task.json','release_manifest.json'] or k.startswith('steps/') and '/tests/' in k and (Path(k).name in ['visual_layout.py','Dockerfile','context.sha256','docker-compose.yaml'] or '/verifier-payload/' in k) for k in delta))
for stage in range(2,7):
 p=Path(f'steps/stage-{stage:02}/tests');ck('only-new-geometry:'+str(stage),h(T/p/'visual_layout.py')==h(N/'visual010_layout_v3.py'));ck('test-chain-unchanged:'+str(stage),h(T/p/'test.sh')==h(A/p/'test.sh'));old=next((A/p/'verifier-payload').glob('*.tar')).stem;new=next((T/p/'verifier-payload').glob('*.tar')).stem
 for rel in ['Dockerfile','docker-compose.yaml']:ck('only-seal-tag:'+str(stage)+':'+rel,(T/p/rel).read_text()==(A/p/rel).read_text().replace(old,new).replace(old[:20],new[:20]))
 with tarfile.open(T/p/'verifier-payload'/(new+'.tar')) as tar:
  for item in tar.getmembers():
   if item.isfile():ck('sealed:'+str(stage)+':'+item.name,tar.extractfile(item).read()==(T/p/item.name.lstrip('./')).read_bytes())
 for line in (T/p/'context.sha256').read_text().splitlines():
  sha,rel=line.split('  ',1);ck('context:'+str(stage)+':'+rel,h(T/p/rel)==sha)
# Unit-level scorer checks use actual native stored column ranges and one explicit
# hidden range; they are not native grading or independent business references.
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=module(N/'visual010_layout.py','old_geometry');new=module(N/'visual010_layout_v3.py','new_geometry');book=load_workbook(N/'visual010/native-v2/author/stage-05/output/channels.xlsx');point=lambda width:(math.floor(width*7+.5)+5)*.75
for sheet,index,width in [('Dashboard',3,7),('Dashboard',12,7),('Comparison',3,12),('Comparison',6,12),('Comparison',12,5)]:ck('actual-group-width:'+sheet+':'+str(index),new.col_points(book[sheet],index)==point(width) and old.col_points(book[sheet],index)!=point(width))
unit=Workbook().active;unit.column_dimensions.group('B','F',hidden=True);ck('hidden-range-C',new.col_points(unit,3)==0);ck('outside-hidden-range-G',new.col_points(unit,7)>0)
side=N/'visual010/side-layout-v3/equivalent_side_by_side_notes/workspace/output/channels.xlsx';w=load_workbook(side);before=old.inspect(w,5);after=new.inspect(w,5);ck('demonstrated-old-side-false-rejection',any(x['name']=='visual_native:Comparison:chart0:clear_of_retained_notes' and not x['passed'] for x in before));ck('actual-side-now-accepted',all(x['passed'] for x in after));ck('side-notes-wrapped',all(w['Comparison'].cell(i,1).alignment.wrap_text for i in range(1,5)) and {str(r) for r in w['Comparison'].merged_cells.ranges}=={'A1:D1','A2:D2','A3:D3','A4:D4'})
report={'status':'accepted_with_conditions' if all(c['passed'] for c in checks) else 'needs_fix','scope':'Exact scorer-only v2->v3 revision with sealed context and actual range/side-layout predicate checks. Full native and reference facts inherited under unchanged bytes; separate current controls required.','check_count':len(checks),'checks':checks,'unchanged_files':len(same),'changed_paths':sorted(delta),'candidate_files':b,'unit_check_scope':'Imported scorer functions only for targeted unit checks, not for independent expected business derivation. No app or model executed.','side_layout_old_failed':[x for x in before if not x['passed']],'side_layout_current_checks':after,'model_calls':0};(O/'static-review.json').write_text(json.dumps(report,indent=2)+'\n');print(report['status'],len(checks),[c for c in checks if not c['passed']][:10])
