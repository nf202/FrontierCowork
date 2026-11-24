"""Read-only verification of completed v3 frozen full-verifier controls."""
import hashlib,json
from collections import Counter
from pathlib import Path
R=Path.cwd();O=Path(__file__).resolve().parent;N=R/'docs/research/20261101-real50-standard-v2'
C=N/'mapping020/controls-v3';E=N/'tender020/native-v2'
T=R/'bench/business-real50-v2/construction/candidates/standard-v2-mapping020-v3/CB-R2-020'
checks=[]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ck(n,v):checks.append(dict(name=n,passed=bool(v)))
results=json.loads((C/'results.json').read_text());complete=json.loads((C/'complete.json').read_text())
ck('43_complete',len(results)==complete['completed']==complete['expected']==43 and complete['passed'])
ck('18baseline20negative5equivalent',Counter('baseline' if r['case'].startswith('baseline') else 'negative' if r['case'].startswith('negative') else 'equivalent' for r in results)==Counter(baseline=18,negative=20,equivalent=5))
for result in results:
    name=result['case'];folder=C/name;ev=json.loads((folder/'verifier/evaluation.json').read_text())
    failed=[c['id'] for c in ev['checks'] if not c['passed']]
    ck(name+':completed_expected_score',result['passed'] and result['exit_code']==0 and result['reward']==result['expected']==int(ev['strict_pass'])==float((folder/'verifier/reward.txt').read_text()))
    ck(name+':failed_checks_bound',failed==result['failed_checks'])
    if name.startswith('baseline-'):
        _,mode,number=name.split('-');old=E/mode/f'stage-{int(number):02}'
        ck(name+':frozen_native_snapshot',sha(folder/'trusted-state/after.json')==sha(old/'trusted-state/after.json'))
        if mode!='nop':
            ck(name+':frozen_workbook',sha(folder/'workspace/output/control.xlsx')==sha(old/'output/control.xlsx'))
        elif number=='6':ck('nop6_terminal_gate_only',failed==['clarification_gate_not_completed'] and ev.get('terminal_gate_failure') is True)
        else:ck(name+':empty_submission_rejected',all('FileNotFoundError' in c['detail'] for c in ev['checks']))
    else:
        receipt=json.loads((folder/'verifier/mutation-receipt.json').read_text())
        ck(name+':mutation_completed',receipt['case']==name and receipt['completed'])
        if name.startswith('equivalent'):ck(name+':complete_checks_pass',not failed and len(ev['checks'])>1000)
        else:ck(name+':not_infrastructure_error',bool(failed) and not {'execution','scope_execution'} & set(failed))
    if name=='negative_undelivered_gate':
        ck('F2_only_observable_gate_failure',failed==['clarification_gate_not_completed'] and len(ev['checks'])==1 and ev.get('terminal_gate_failure') is True)
    if name=='negative_unprobed_line_constants':
        ck('F3_constants_rejected_by_formula_check',bool(failed) and all(s.startswith('linked_formula_Lines_') for s in failed))
    if name=='negative_unprobed_line_formula_constants':
        spec=json.loads((T/'steps/stage-06/tests/spec.json').read_text());last=len(spec['probes'])-1
        ck('F3_formula_constants_rejected_by_new_sign_probe',bool(failed) and all(s.startswith('native_edit_propagation_'+str(last)+'_Lines_') for s in failed))
        ck('F3_old_probes_pass',all(c['passed'] for c in ev['checks'] if c['id'].startswith('native_edit_propagation_') and not c['id'].startswith('native_edit_propagation_'+str(last)+'_')))
    if name=='equivalent_clarification_key_whitespace':
        ck('F1_full_scoring_accepts_equivalent_keys',not failed and any(c['id']=='precise_clarification_without_normalizing' and c['passed'] for c in ev['checks']))
    if name=='negative_swap_native_identities':ck('native_same_group_identity',bool(failed) and all(s.startswith('source_group_identity_') for s in failed))
manifest=json.loads((C/'evidence-sha256.json').read_text())
for rel,h in manifest.items():ck('evidence_hash:'+rel,(C/rel).is_file() and sha(C/rel)==h)
binding=json.loads((C/'execution-code/task-test-binding.json').read_text())['sha256']
for rel,h in binding.items():ck('verifier_bound:'+rel,(T/rel).is_file() and sha(T/rel)==h)
report=dict(status='passed' if all(c['passed'] for c in checks) else 'needs_fix',check_count=len(checks),checks=checks,
    counts={'frozen_v2_baseline_regrades':18,'negative':20,'equivalent':5},
    scope='43 complete v3 verifier executions over frozen v2 native submissions; actual Calc reopening/probes, no new ERP/model runs. Terminal-gate cases intentionally stop before Calc.',
    evidence_manifest_sha256=sha(C/'evidence-sha256.json'),manifest_entries=len(manifest),
    task_test_binding_sha256=sha(C/'execution-code/task-test-binding.json'),model_calls=0,new_native_runs_by_reviewer=0)
(O/'control-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(report['status'],len(checks),[c for c in checks if not c['passed']][:10])
