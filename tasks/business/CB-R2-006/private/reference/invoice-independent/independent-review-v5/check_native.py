from pathlib import Path
from decimal import Decimal
import json,hashlib
from openpyxl import load_workbook
R=Path.cwd();N=R/'docs/research/20261101-real50-standard-v2';O=N/'retail006/independent-review-v5';RUN=R/'bench/business-50-erp-v11/validation/20261101-tender006/native-v3';T=R/'bench/business-real50-v2/construction/candidates/standard-v2-invoice006-v3/CB-R2-006';h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'name':n,'passed':bool(v)})
def equal(a,b):
 if isinstance(b,(str,int,float,Decimal)):
  try:return Decimal(str(a))==Decimal(str(b))
  except:return a==b
 return a==b
ref=json.loads((O/'portable-reference.json').read_text());results=json.loads((RUN/'results.json').read_text());binding=json.loads((RUN/'task-binding.json').read_text())
for rel,sha in binding['sha256'].items():ck('deployed-source:'+rel,h(T/rel)==sha==h(RUN/'task'/rel))
manifest=RUN/'evidence-sha256.json';ck('complete-evidence-manifest',manifest.exists())
if manifest.exists():
 for rel,sha in json.loads(manifest.read_text()).items():ck('native-evidence:'+rel,(RUN/rel).exists() and h(RUN/rel)==sha)
complete=RUN/'complete.json';ck('thirty-native-complete',len(results)==30 and complete.exists() and json.loads(complete.read_text())['passed'])
projects=[];counts=[]
for variant in ['author','nop','reset']:
 root=RUN/variant
 if not (root/'adaptation.json').exists():continue
 projects.append(json.loads((root/'adaptation.json').read_text())['project']);before=json.loads((root/'stage-01/trusted-state/before.json').read_text());ck('fresh-seeded-native:'+variant,len(before['doctypes']['Project'])==1 and len(before['doctypes']['Task'])==2 and not before['doctypes']['Issue'] and {x['subject'] for x in before['doctypes']['Task']}=={'CB-R2-006 review 12346/r1/analysis','CB-R2-006 review 12346/r1/qa'} and all(x['status']=='Open' for x in before['doctypes']['Task']))
 config=json.loads((root/'environment/local-compose.json').read_text());ck('agent-no-trusted-mount:'+variant,not any('/trusted-state' in x for x in config['services']['main']['volumes']));ck('backend-readonly-workspace:'+variant,'workspace:/solver-workspace:ro' in config['services']['backend']['volumes'])
 for stage in range(1,11):
  matches=[x for x in results if x['variant']==variant and x['stage']==stage]
  if not matches:continue
  row=matches[0];p=root/f'stage-{stage:02}';s=ref['stages'][str(stage)];ev=json.loads((p/'verifier/evaluation.json').read_text());expect=0 if variant=='nop' else 1
  ck(f'actual-execution:{variant}:{stage}',row['passed'] and all(row[k]==0 for k in ['author_exit_code','snapshot_exit_code','verifier_exit_code','capture_exit_code']) and row['reward']==float((p/'verifier/reward.txt').read_text())==ev['reward']==expect)
  ck(f'actual-source-population:{variant}:{stage}',{x.stem for x in (p/'input/invoices').glob('*.json')}==set(s['received_invoice_ids']));ck(f'no-precombined-csv:{variant}:{stage}',not (p/'input/source.csv').exists() and not (p/'input/lineage_source.csv').exists())
  for inv,d in s['documents'].items():ck(f'actual-source-sha:{variant}:{stage}:{inv}',h(p/'input/invoices'/f'{inv}.json')==d['source_file_sha256'])
  state=json.loads((p/'trusted-state/after.json').read_text());ck(f'no-transactions:{variant}:{stage}',not state['unexpected_submitted'] and all(not state['doctypes'][k] for k in ['Sales Invoice','Journal Entry','Contract']))
  if variant=='nop':continue
  usage=json.loads((p/'output'/('invoice_usage.json' if stage<=5 else 'relation_invoice_usage.json')).read_text());mapped={d['invoice_id']:d for d in usage['documents']};ck(f'actual-usage-counts:{variant}:{stage}',len(mapped)==len(usage['documents'])==len(s['received_invoice_ids']) and usage['stage']==stage and usage['source_datasets']==1 and usage['original_invoice_documents']==0 and usage['reconstructed_invoice_units']==len(mapped) and usage['source_content_sha256']==s['source_content_sha256'])
  for inv,d in s['documents'].items():
   actual=mapped[inv]
   for key in ['invoice_id','source_file_sha256','source_row_ids','customer_ids','related_negative_keys','source_status']:ck(f'actual-independent-usage:{variant}:{stage}:{inv}:{key}',actual[key]==d[key])
   for kind in ['Task','Issue']:
    subjects=d[f'expected_native_{kind.lower()}_subjects'];objects=[x for x in state['doctypes'][kind] if x['subject'] in subjects];ck(f'actual-independent-native:{variant}:{stage}:{inv}:{kind}',len(objects)==len(subjects) and sorted(x['name'] for x in objects)==actual[f'native_{kind.lower()}s'])
  stable=ref['stages'][str(min(stage,5))];w=load_workbook(p/'output/reconciliation.xlsx',data_only=True);source={str(row[0]):row for row in w['Source'].iter_rows(min_row=2,values_only=True) if row[0]};ck(f'source-row-count:{variant}:{stage}',len(source)==stable['source_rows']);ck(f'protected-original-source-note:{variant}:{stage}',source['54382'][9]=='Human source review: original locator and signed values must survive revisions.')
  source_input=root/f'stage-{min(stage,5):02}/input/invoices';original_rows={r['source_row']:r for f in source_input.glob('*.json') for r in json.loads(f.read_text())['lines']}
  for key,rr in original_rows.items():ck(f'original-workbook-fields:{variant}:{stage}:{key}',all(equal(source[key][col],rr[field]) if field in ['Quantity','UnitPrice'] else str(source[key][col])==rr[field] for col,field in enumerate(ref['source_fields'])) and equal(source[key][8],Decimal(rr['Quantity'])*Decimal(rr['UnitPrice'])))
  accounts={str(row[0]):row for row in w['Accounts'].iter_rows(min_row=2,values_only=True) if row[0]};ck(f'keep-twelve-accounts:{variant}:{stage}',len(accounts)==12)
  fields=['rows','positive_gbp','negative_gbp','net_gbp','analyst_hours','qa_hours','priority_value','fingerprint','revision']
  for cid,a in stable['accounts'].items():
   for j,key in enumerate(fields,1):ck(f'account-independent:{variant}:{stage}:{cid}:{key}',equal(accounts[cid][j],a[key]))
  if stage>5:
   frozen=root/'stage-05/output'
   for rel in ['invoice_usage.json','allocation.json','reconciliation.xlsx','resource_plan.xlsx','portfolio_options.csv','decision_memo.md','handoff.md','basis-history.json']:
    ck(f'frozen-publication:{variant}:{stage}:{rel}',h(p/'output'/rel)==h(frozen/rel))
   rw=load_workbook(p/'output/return_review.xlsx',data_only=True);candidate={k:[] for k in s['candidate_positive_keys']}
   for rr in rw['Candidates'].iter_rows(min_row=2,values_only=True):
    if rr[0]:candidate[str(rr[0])].append(str(rr[1]))
   ck(f'actual-complete-raw-candidates:{variant}:{stage}',{k:sorted(v,key=int) for k,v in candidate.items()}==s['candidate_positive_keys'])
   if stage>=8:
    mw=load_workbook(p/'output/monthly_appendix.xlsx',data_only=True);monthly={r[0]:r for r in mw['Monthly'].iter_rows(min_row=2,values_only=True) if r[0]};ck(f'monthly-population:{variant}:{stage}',set(monthly)==set(s['monthly']))
    for month,m in s['monthly'].items():
     for j,key in enumerate(['rows','positive_gbp','negative_gbp','net_gbp'],1):ck(f'independent-monthly:{variant}:{stage}:{month}:{key}',equal(monthly[month][j],m[key]))
   if stage>6:
    prev=root/f'stage-{stage-1:02}/trusted-state/after.json';ck(f'prior-state-copy:{variant}:{stage}',json.loads((p/f'trusted-state/stage-{stage-1}.json').read_text())==json.loads(prev.read_text()))
  for filename in ['native-api.jsonl','invoice-usage-native.jsonl']+(['return-native.jsonl'] if stage>=6 else []):
   calls=[json.loads(line) for line in (p/'output'/filename).read_text().splitlines() if line.strip()];ck(f'actual-native-api-success:{variant}:{stage}:{filename}',len(calls)>0 and all(c['http_status']==200 for c in calls))
  counts.append({'variant':variant,'stage':stage,'native_tasks':len(state['doctypes']['Task']),'native_issues':len(state['doctypes']['Issue']),'usage_units':len(mapped)})
ck('distinct-fresh-episodes',len(set(projects))==3)
out={'status':'accepted_with_conditions' if all(x['passed'] for x in checks) else 'needs_fix','scope':'Actual fresh local ARM v3 ERPNext/Calc author/no-op/reset, exact original input binding and independently derived source/usage/account/candidate/monthly results. V4 prose and V5 numeric predicate inheritance separately established. Not amd64, model or feature acceptance.','check_count':len(checks),'checks':checks,'native_stage_count':len(results),'actual_native_counts':counts,'binding':binding,'evidence_manifest_sha256':h(manifest) if manifest.exists() else None,'model_calls':0,'limitations':['Portable reference independently covers source facts and links, not every capacity optimizer branch or approval-policy optimum.','Raw source ablation demonstrates field sensitivity only; it is not proof of changed optimum or54effective resources.','No model run, canonical server acceptance, removed-input memory or20minute duration established.','One original dataset/source family; zero original invoice documents; 54 reviewed reconstructed complete InvoiceNo units.']};(O/'native-baseline-review.json').write_text(json.dumps(out,indent=2)+'\n');print(out['status'],len(checks),[x for x in checks if not x['passed']][:15])
