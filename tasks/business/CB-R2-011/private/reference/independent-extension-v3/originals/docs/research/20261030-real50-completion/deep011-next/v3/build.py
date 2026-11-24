"""Accept both disclosed population denominator interpretations; preserve v2."""
from pathlib import Path
import hashlib,importlib.util,json,shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
BASE=ROOT/'bench/business-real50-v2'
SOURCE=BASE/'construction/candidates/group-a-011-extension-v2/CB-R2-011'
TARGET=BASE/'construction/candidates/root011-extension-v3/CB-R2-011'
assert not TARGET.exists()
shutil.copytree(SOURCE,TARGET,ignore=shutil.ignore_patterns('__pycache__','*.pyc','._*'))
old=(SOURCE/'steps/stage-10/tests/evaluate.py').read_text()
marker="  for i,row in enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2):\n   key=row[0];n=newpop if key==probe_key else cells[key]['n'];floor="
replacement="""  # The disclosed n/45211 form keeps the original population denominator.
  # A formula summing the table population is also valid. Require one coherent
  # denominator across the complete table, never a frozen share or mixed rules.
  population_rows=list(enumerate(b['Coverage'].iter_rows(min_row=2,values_only=True),2))
  denominators=[den for den in (len(source),len(source)+1000)
                if all(near(pop['Coverage'].cell(i,6).value,
                            (newpop if row[0]==probe_key else cells[row[0]]['n'])/den)
                       for i,row in population_rows)]
  ck('editable_population_consistent_denominator',bool(denominators))
  denominator=denominators[0] if denominators else len(source)+1000
  for i,row in population_rows:
   key=row[0];n=newpop if key==probe_key else cells[key]['n'];floor="""
assert old.count(marker)==1
new=old.replace(marker,replacement).replace('6:n/(len(source)+1000),8:abs(n/(len(source)+1000)-bn/len(primary))','6:n/denominator,8:abs(n/denominator-bn/len(primary))')
spec=importlib.util.spec_from_file_location('seal',BASE/'runtime/erp/seal_verifier_context.py');seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
for stage in range(7,11):
    tests=TARGET/f'steps/stage-{stage:02}/tests'
    assert (tests/'evaluate.py').read_text()==old
    (tests/'evaluate.py').write_text(new);seal.seal(tests,TARGET.name,stage)
(TARGET/'private/reference/author-extension/evaluate.py').write_text(new)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for section in ['environment','public','solution']:
    for p in (SOURCE/section).rglob('*'):
        if p.is_file():assert sha(p)==sha(TARGET/p.relative_to(SOURCE))
for stage in range(1,11):
    for part in ['solution','workdir']:
        for p in (SOURCE/f'steps/stage-{stage:02}'/part).rglob('*'):
            if p.is_file():assert sha(p)==sha(TARGET/p.relative_to(SOURCE))
meta=json.loads((TARGET/'task.json').read_text());meta.update(candidate_version='root011-extension-v3',construction_status='scoring_equivalence_revision_pending_independent_review')
(TARGET/'task.json').write_text(json.dumps(meta,indent=2)+'\n')
(TARGET/'review.md').write_text('# Review status\n\nRoot scoring correction accepts fixed original population or dynamic total population denominator consistently. Source, public contract, author scripts and native environment unchanged. Independent limited scoring review and final assembly remain pending. No measured long-horizon claim.\n')
manifest={'task_id':TARGET.name,'status':'candidate_not_accepted','sha256':{str(p.relative_to(TARGET)):sha(p) for p in TARGET.rglob('*') if p.is_file() and p!=TARGET/'release_manifest.json'}}
(TARGET/'release_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
record={'source':str(SOURCE.relative_to(ROOT)),'candidate':str(TARGET.relative_to(ROOT)),
        'changed':[str(p.relative_to(TARGET)) for p in TARGET.rglob('*') if p.is_file() and (SOURCE/p.relative_to(TARGET)).exists() and sha(p)!=sha(SOURCE/p.relative_to(TARGET))],
        'source_manifest_sha256':sha(SOURCE/'release_manifest.json'),'candidate_manifest_sha256':sha(TARGET/'release_manifest.json'),
        'execution_unchanged_except_scoring':True,'fresh_reset_claimed':False,'independent_review':'required_for_root_authored_change'}
(HERE/'build-binding.json').write_text(json.dumps(record,indent=2)+'\n');print(TARGET)
