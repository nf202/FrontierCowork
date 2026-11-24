"""Independent scoped re-review; reuse frozen public-first derivation and original comparison."""
from pathlib import Path
import json,hashlib,tarfile,difflib
from openpyxl import load_workbook
ROOT=Path(__file__).resolve().parents[4];O=Path(__file__).parent;B=ROOT/'bench/business-real50-v2/construction/candidates';OLD=B/'group-b-long038-v2/CB-R2-038';P=B/'group-b-long038-v2-scorer4/CB-R2-038';E=P/'private/validation/scorer4';checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text())
def ck(name,ok):
 checks.append({'name':name,'passed':bool(ok)})
 if not ok:raise AssertionError(name)
prior=js(O/'review.json');frozen=js(O/'public-expected.json');ck('public_expected_frozen',sha(O/'public-expected.json')==prior['verified']['public_freeze_sha256']);ck('prior_independent_6215',js(O/'artifact-check.json')['checks']==6215 and not js(O/'artifact-check.json')['errors']);ck('prior_report_bound',sha(O/'artifact-check.json')==prior['evidence_sha256']['private/reference/independent-long038-v2/artifact-check.json'])
for n,h in frozen['public_sha256'].items():ck('public:'+n,sha(P/n)==h)
change=js(ROOT/'docs/research/20261030-real50-completion/group-b/long038-v2/scorer4-change-binding.json')
for n,h in change['unchanged_sha256'].items():ck('unchanged:'+n,sha(P/n)==h==sha(OLD/n))
counts={}
for version in ['native-a1','scorer-a2','scorer4']:
 d=P/'private/validation'/version;m=js(d/'export-binding.json');counts[version]=len(m['sha256'])
 for n,h in m['sha256'].items():ck('evidence:'+version+':'+n,sha(d/n)==h)
# Old native and old scorer evidence retain exact bytes reviewed by predecessor.
for version in ['native-a1','scorer-a2']:
 ck('retained-original-binding:'+version,sha(P/f'private/validation/{version}/export-binding.json')==sha(OLD/f'private/validation/{version}/export-binding.json'))
for stage in range(1,9):
 t=P/f'steps/stage-{stage:02}/tests';old=OLD/f'steps/stage-{stage:02}/tests';native=P/f'private/validation/native-a1/CB-R2-038/steps/stage-{stage:02}'
 for subtree in ['workdir','solution']:
  for f in (P/f'steps/stage-{stage:02}'/subtree).rglob('*'):
   if f.is_file():ck('native-stage-input:'+str(f.relative_to(P)),sha(f)==sha(native/subtree/f.relative_to(P/f'steps/stage-{stage:02}'/subtree)))
 d=js(t/'stage.json');od=js(old/'stage.json');operation=d['operations'].pop('operation_date');public=js(P/f'steps/stage-{stage:02}/workdir/operations.json');ck('date_from_public:'+str(stage),operation==public['operation_date']);ck('spec_only_date_added:'+str(stage),d==od)
 for f in t.rglob('*'):
  if f.is_file():ck('executed_scorer_context:'+str(f.relative_to(P)),sha(f)==sha(E/'CB-R2-038'/f.relative_to(P)))
 for line in (t/'context.sha256').read_text().splitlines():
  h,n=line.split(maxsplit=1);ck('sealed_context:'+str(stage)+':'+n,sha(t/n.lstrip('*'))==h)
 payload=next((t/'verifier-payload').glob('*.tar'))
 with tarfile.open(payload) as tf:
  for m in tf.getmembers():
   if m.isfile():ck('sealed_payload:'+str(stage)+':'+m.name,hashlib.sha256(tf.extractfile(m).read()).hexdigest()==sha(t/m.name))
# Current assertions introduce only explicit public facts and allow extra helper columns.
for filename in ['verify.py','evaluate_extension.py']:
 diff=''.join(difflib.unified_diff((OLD/'tests'/filename).read_text().splitlines(True),(P/'tests'/filename).read_text().splitlines(True),fromfile='old/'+filename,tofile='scorer4/'+filename));(O/('independent-'+filename+'.diff')).write_text(diff)
prior_matrix={r['case']:r for r in js(P/'private/validation/scorer-a2/regression/summary.json')};matrix=js(E/'regrade/summary.json');ck('exact_case_count',len(matrix)==54 and len({r['case'] for r in matrix})==54)
manual={'independent-baseline6':1,'independent-wrong_directory_initial_effort_dates':0,'independent-allowed_dossiers_helper_column':1,'new-directory_hours_only':0,'new-directory_dates_only':0,'new-directory_midnight_dates':1,'new-mirror_helper':1,'new-mirror_wrong_basis':0,'new-mirror_duplicate':0,'new-dossier_required_tamper':0,'new-human_note_with_helper':0}
for r in matrix:
 n=r['case'];c=E/'regrade'/n;t=P/f"steps/stage-{r['stage']:02}/tests";expected=prior_matrix[n.removeprefix('prior-')]['expected'] if n.startswith('prior-') else manual[n]
 ck('reward:'+n,r['reward']==expected==r['expected'] and r['exit_code']==0)
 ev=js(c/'verifier/evaluation.json');ck('actual_result:'+n,ev['reward']==expected==int((c/'verifier/reward.txt').read_text()))
 for f,h in r['scorer_sha256'].items():ck('current-scorer:'+n+':'+f,sha(t/f)==h)
 if n.startswith('prior-'):source=P/'private/validation/scorer-a2/regression'/n.removeprefix('prior-')/'artifacts'
 elif n.startswith('independent-'):source=O/'independent-controls-a1'/n.removeprefix('independent-')/'artifacts'
 else:source=P/f"private/validation/scorer-a2/regression/author-{r['stage']}/artifacts"
 for f,h in r['source_sha256'].items():
  ck('original-case:'+n+':'+f,sha(source/f)==h)
  if not n.startswith('new-'):ck('unchanged-case:'+n+':'+f,sha(c/'artifacts'/f)==h)
 if n in manual:
  fails=[v.get('name',v.get('id','')) for v in ev['checks'] if not v['passed']]
  ck('focused_control_no_crash:'+n,not any('exception' in k.lower() or 'execution_error' in k.lower() for k in fails))
  if 'directory' in n and n!='independent-allowed_dossiers_helper_column':
   tasks=[x for x in js(c/'artifacts/trusted-state/after.json')['doctypes']['Task'] if x['subject'].startswith('B38 operations ')]
   ck('two_actual_directory_tasks:'+n,len(tasks)==2)
   if 'hours' in n or 'effort_dates' in n:ck('wrong_effort_rejected:'+n,all(x['expected_time']==999 for x in tasks) and any(k.endswith(':hours') for k in fails))
   if 'dates_only' in n or 'effort_dates' in n:ck('wrong_dates_rejected:'+n,all(str(x['exp_start_date'])[:10]=='2020-01-01' for x in tasks) and any(k.endswith(':start_date') for k in fails))
   if 'midnight' in n:ck('midnight_equivalence:'+n,all(x['exp_start_date']=='2026-11-05 00:00:00' for x in tasks) and expected==1)
# Inspect actual legal helper edits and required-column preservation.
for name,book,sheet,width in [('independent-allowed_dossiers_helper_column','recall_relations.xlsx','Dossiers',7),('new-mirror_helper','operations.xlsx','SourceMirror',3)]:
 w=load_workbook(E/'regrade'/name/'artifacts/workspace/output'/book,data_only=True);ck('helper_materialized:'+name,w[sheet].max_column>width and bool(w[sheet].cell(2,width+1).value))
manifest=js(P/'release_manifest.json')['sha256']
for n,h in manifest.items():ck('candidate-manifest:'+n,sha(P/n)==h)
actual={str(f.relative_to(P)) for f in P.rglob('*') if f.is_file() and f!=P/'release_manifest.json' and '__pycache__' not in f.parts};ck('manifest_complete',actual==set(manifest))
report={'reviewer':'real50_v2_source_review','independent_of_author':True,'status':'pass','scope':'Current scorer4 closure of two independently reproduced defects; reused frozen source-first reference and original16native-stage6215 checks, not new native solve/reset/model test','checks':len(checks),'failed':[r for r in checks if not r['passed']],'current_matrix_cases':54,'composition':{'native_prior':24,'special_prior':19,'independent_found':3,'new_boundaries':8},'evidence_counts':counts,'public_frozen_sha256':sha(O/'public-expected.json'),'unchanged_public_runtime_solution_files':136,'prior_review_sha256':sha(O/'review.json'),'prior_artifact_check_sha256':sha(O/'artifact-check.json'),'closed_blockers':['DIRECTORY_INITIAL_LIFECYCLE_UNCHECKED','ALLOWED_HELPER_COLUMN_REJECTED'],'candidate_manifest_reviewed_sha256':sha(P/'release_manifest.json'),'qualifications':prior['nonblocking_limits']}
(O/'scorer4-recheck.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
