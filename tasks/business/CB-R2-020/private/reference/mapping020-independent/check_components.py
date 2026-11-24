"""Run only verify_extra against isolated in-memory factual workbooks."""
import copy, importlib.util, json, tempfile, hashlib
from pathlib import Path
from openpyxl import Workbook

R=Path.cwd();O=Path(__file__).resolve().parent
T=R/'bench/business-real50-v2/construction/candidates/standard-v2-mapping020-v3/CB-R2-020'
path=T/'steps/stage-05/tests/verify_extra.py'
module=importlib.util.spec_from_file_location('reviewed_extra',path);extra=importlib.util.module_from_spec(module);module.loader.exec_module(extra)
spec=json.loads((T/'steps/stage-05/tests/spec.json').read_text())
expected=spec['mapping_extension']
wb=Workbook();wb.remove(wb.active)
for name in ['Mappings','ObservedVersions']:
    ws=wb.create_sheet(name);ws.append(spec['headers'][name])
    for row in spec['tables'][name].values():ws.append(row)
base={'source_coverage.json':{'publications':copy.deepcopy(expected['coverage'])},
      'decision_audit.json':{'request_id':expected['request_id'],'as_of':expected['as_of'],'records':copy.deepcopy(expected['audit'])},
      'clarification.json':{'proposal_id':'NORMALIZE-05','normalization_authorized':False,
          'unresolved_exact_relations':copy.deepcopy(expected['unresolved_composites']),'requested_authority':'controller','request':'Please establish valid exact-scope authority.'}}
cases=[('baseline',base,True)]
for name in ['record_order','extra_metadata','free_prose','integer_booleans','missing_month','duplicate_record','whitespace_relation_keys','wrong_authority']:
    value=copy.deepcopy(base)
    if name=='record_order':
        value['source_coverage.json']['publications'].reverse();value['decision_audit.json']['records'].reverse();value['clarification.json']['unresolved_exact_relations'].reverse()
    if name=='extra_metadata':
        value['source_coverage.json']['publications'][0]['notes']='context';value['decision_audit.json']['records'][0]['explanation']='validity analysis';value['clarification.json']['comment']='additional context'
    if name=='free_prose':value['clarification.json']['request']='请核实这两项精确关系的授权，保留原文。'
    if name=='integer_booleans':value['decision_audit.json']['records'][0]['eligible']=int(value['decision_audit.json']['records'][0]['eligible'])
    if name=='missing_month':value['source_coverage.json']['publications'].pop()
    if name=='duplicate_record':value['decision_audit.json']['records'].append(value['decision_audit.json']['records'][0])
    if name=='whitespace_relation_keys':value['clarification.json']['unresolved_exact_relations']=[json.dumps(json.loads(x)) for x in value['clarification.json']['unresolved_exact_relations']]
    if name=='wrong_authority':value['clarification.json']['requested_authority']='analyst'
    cases.append((name,value,name in ['record_order','extra_metadata','free_prose','whitespace_relation_keys']))
results=[]
with tempfile.TemporaryDirectory(prefix='020-extra-',dir='/tmp') as temp:
    for name,payload,expected_pass in cases:
        folder=Path(temp)/name;folder.mkdir()
        for file,value in payload.items():(folder/file).write_text(json.dumps(value))
        checks=[]
        def ck(name,value,detail=None):checks.append(dict(name=name,passed=bool(value),detail=detail))
        extra.verify(spec,ck,wb,folder)
        actual=all(x['passed'] for x in checks)
        results.append(dict(case=name,expected_pass=expected_pass,actual_pass=actual,expected_outcome=actual==expected_pass,checks=checks))
report=dict(scope='verify_extra component only on reviewer-built in-memory workbook, no Calc/ERP/full verifier/model.',
    verifier_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),cases=results,
    expected_outcomes=sum(r['expected_outcome'] for r in results),case_count=len(results))
(O/'component-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print([(r['case'],r['actual_pass'],r['expected_outcome']) for r in results])
