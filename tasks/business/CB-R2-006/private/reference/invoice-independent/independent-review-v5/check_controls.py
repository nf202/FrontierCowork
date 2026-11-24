from pathlib import Path
import json,hashlib
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'retail006/independent-review-v5';BASE=R/'bench/business-50-erp-v11/validation/20261101-tender006/native-v3';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[];allrows=[];boundaries=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
negatives=['duplicate_unit','missing_unit','wrong_file_hash','wrong_source_rows','invent_original_document','wrong_content_hash','invent_native_issue','missing_native_issue','invent_negative_relation','infer_paid_status','boolean_dataset','wrong_native_task'];equivs=['equivalent_document_order','equivalent_metadata','equivalent_json','equivalent_numeric'];baselines=['author1','author5','author6','author10'];expected_cases={'controls-v3':set(baselines+negatives+equivs[:-1]),'controls-v5':set(baselines+['boolean_dataset','equivalent_numeric'])}
for version in ['controls-v3','controls-v5']:
 root=N/'invoice006'/version;ck('complete:'+version,(root/'complete.json').exists())
 if not (root/'complete.json').exists():continue
 completion=json.loads((root/'complete.json').read_text());results=json.loads((root/'results.json').read_text());ck('all-cases:'+version,{r['case'] for r in results}==expected_cases[version] and len(results)==len(expected_cases[version]) and completion['passed']);ck('precise-candidate:'+version,completion['task'].endswith(('standard-v2-invoice006-v4' if version=='controls-v3' else 'standard-v2-invoice006-v5')+'/CB-R2-006'))
 manifest=json.loads((root/'evidence-sha256.json').read_text())
 for rel,sha in manifest.items():ck('evidence:'+version+':'+rel,(root/rel).exists() and h(root/rel)==sha)
 for row in results:
  name=row['case'];p=root/name;stage=row['stage'];expected=0 if name in negatives else 1;ev=json.loads((p/'verifier/evaluation.json').read_text());fail=[x for x in ev['checks'] if not x['passed']];ck('actual-native-grade:'+version+':'+name,row['exit_code']==0 and row['passed'] and row['expected']==expected==row['reward']==ev['reward']==float((p/'verifier/reward.txt').read_text()));ck('no-harness-exception:'+version+':'+name,not any('exception' in x['name'].lower() for x in fail) and (not any(x['name'].endswith(':readable') for x in fail) or name=='missing_unit' and any(x['name']=='invoice_input:distinct_invoice_keys' for x in fail)));ck('intended-failure:'+version+':'+name,all(x['name'].startswith('invoice_input:') for x in fail) and bool(fail)==(expected==0))
  baseline=BASE/'author'/f'stage-{stage:02}'
  for f in (baseline/'trusted-state').rglob('*'):
   if f.is_file():ck('frozen-native-state:'+version+':'+name+':'+str(f.relative_to(baseline/'trusted-state')),h(f)==h(p/'trusted-state'/f.relative_to(baseline/'trusted-state')))
  usage='invoice_usage.json' if stage<=5 else 'relation_invoice_usage.json';a=json.loads((baseline/'output'/usage).read_text());b=json.loads((p/'workspace/output'/usage).read_text())
  if name in baselines:ck('unmodified-author-usage:'+version+':'+name,a==b)
  elif name=='equivalent_numeric':
   want=dict(a)
   for key in ['stage','source_datasets','original_invoice_documents','reconstructed_invoice_units']:want[key]=float(want[key])
   ck('only-numeric-equivalence:'+version,b==want and all(type(b[k]) is float for k in ['stage','source_datasets','original_invoice_documents','reconstructed_invoice_units']))
  elif name=='boolean_dataset':
   want=dict(a);want['source_datasets']=True;ck('actual-boolean-mutation:'+version,b==want and type(b['source_datasets']) is bool)
  elif name=='equivalent_document_order':
   want=dict(a);want['documents']=list(reversed(a['documents']));ck('actual-equivalent-order:'+version,b==want)
  elif name=='equivalent_metadata':ck('metadata-only:'+version,{k:v for k,v in b.items() if k!='note'}==a and 'note' in b)
  elif name=='equivalent_json':ck('format-only:'+version,a==b and h(baseline/'output'/usage)!=h(p/'workspace/output'/usage))
  else:ck('actual-negative-usage-mutation:'+version+':'+name,a!=b)
  allrows.append({'version':version,**row});boundaries.append({'version':version,'case':name,'failed_checks':[x['name'] for x in fail]})
unique={r['case'] for r in allrows};ck('25-executions20-distinct',len(allrows)==25 and len(unique)==20)
out={'status':'accepted_with_conditions' if all(x['passed'] for x in checks) else 'needs_fix','scope':'19 actual v4 and6 actual v5 local ARM frozen-native native-Calc grading executions. V5 only changed count type equality; source/hash/native-ID and other predicates identical. Old negative/equivalent controls are exact-delta inherited, not represented as all freshly rerun onv5.','check_count':len(checks),'checks':checks,'grading_executions':len(allrows),'distinct_cases':len(unique),'distinct_baselines':len(unique&set(baselines)),'distinct_negatives':len(unique&set(negatives)),'distinct_equivalents':len(unique&set(equivs)),'actual_results':allrows,'actual_failure_boundaries':boundaries,'handled_invalid_input_note':'missing_unit returns normal verifier exit0 and fails distinct_invoice_keys, then catches the missing key as invoice_input:readable; it is an intended malformed-submission rejection with explicit business predicate failure, not a harness crash.','model_calls':0};(O/'grading-control-review.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'],len(checks),[x for x in checks if not x['passed']][:12])
