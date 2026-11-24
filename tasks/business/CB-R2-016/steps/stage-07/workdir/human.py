"""Scheduled scope approval; does not approve analytical correctness."""
from pathlib import Path
import hashlib,json,shutil
from openpyxl import load_workbook
from shape import CATEGORIES
I=Path('/workspace/input');O=Path('/workspace/output')
stage=json.loads((I/'portfolio_phase.json').read_text())['stage']
if stage!=6:raise SystemExit(0)
expected={'source_sha256':hashlib.sha256((I/'source.csv').read_bytes()).hexdigest(),'n':440,
    'categories':CATEGORIES,'quantile_rule':'inclusive_linear_n_minus_1','fence_multiplier':1.5,
    'mode_purpose':'sensitivity_only_source_unchanged'}
errors=[]
try:
    got=json.loads((O/'portfolio_method.json').read_text())
    for field,value in expected.items():
        if not isinstance(got,dict) or got.get(field)!=value:errors.append('method field missing or inconsistent: '+field)
    w=load_workbook(O/'portfolio.xlsx')
    if 'Review' not in w:errors.append('portfolio.xlsx needs its persistent Review sheet')
except Exception as e:errors.append(type(e).__name__+': '+str(e))
note='Human: approve this method and source scope for descriptive comparison only; retain raw observations, prior views and every historical delivery. No action or causal claim is approved.'
if not errors:
    p=O/'portfolio-approved/method.json';p.parent.mkdir(exist_ok=True);shutil.copy2(O/'portfolio_method.json',p)
    w['Review'].append(['human_method_scope',note]);w.save(O/'portfolio.xlsx')
(I/'portfolio_approval.json').write_text(json.dumps({'origin':'constructed_scheduled_internal_scope_review',
    'stage':stage,'approved':not errors,'blocking_reasons':errors,'scope':'method/source only, not numerical correctness or production','note':note if not errors else None},indent=2)+'\n')
