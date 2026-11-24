"""Verify the five selected notices against raw FSA CSV and prior reviewed fields."""
from pathlib import Path
import csv, hashlib, json, re
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'bench/business-real50-v2/construction/catalog.json').is_file())
OUT=Path(__file__).resolve().parent
RAW=ROOT/'docs/materials/20261029-business-real50-v2/raw'
CLEAN=ROOT/'docs/materials/20261029-business-real50-v2/cleaned/fsa-recalls.csv'
OLD=ROOT/'docs/research/20261029-real50-v2/source-review/replacements'
FIELDS=['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
review=json.loads((OLD/'fsa-recalls-reviewed-sample.json').read_text())
clean={(r['source_file'],int(r['source_row'])):r for r in rows(CLEAN)}
selected=[];errors=[];sources=[]
for filename,indexes in [('fsa-recalls-2019-q1.response',[20,21]),('fsa-recalls-2019-q2.response',[1,2,3])]:
 raw=RAW/filename; prior=next(s for s in review['sources'] if s['file']==filename)
 receipt=json.loads((OLD/filename.replace('.response','.receipt.json')).read_text())
 assert sha(raw)==prior['sha256']==receipt['sha256']==sha(OLD/filename)
 sources.append({'file':str(raw.relative_to(ROOT)),'url':receipt['url'],'download_receipt':str((OLD/filename.replace('.response','.receipt.json')).relative_to(ROOT)),'sha256':sha(raw),'rows':len(rows(raw))})
 for n in indexes:
  value=rows(raw)[n-1];previous=next(r for r in prior['rows'] if r['source_row']==n);cl=clean[filename,n]
  checks=[]
  for field in FIELDS:
   check={'field':field,'raw_value':value[field],'cleaned_value':cl[field],'prior_review_value':previous['fields'][field],'cleaned_exact_match':value[field]==cl[field],'prior_review_exact_match':value[field]==previous['fields'][field]}
   checks.append(check)
   if not check['cleaned_exact_match'] or not check['prior_review_exact_match']:errors.append([filename,n,field])
  notice=value['LinkToNotice'].rstrip('/').split('/')[-1];family=re.sub(r'-update-\d+$','',notice)
  assert cl['notice_id']==notice and cl['notice_family']==family
  selected.append({'source_file':filename,'source_row':n,'row_number_semantics':'1-based data record excluding header; not physical text line','fields':value,'notice_id':notice,'notice_family_derived_from_url':family,'field_checks':checks})
relations=[]
by={r['notice_id']:r for r in selected}
for stem in ['fsa-prin-30-2019','fsa-prin-31-2019']:
 a,b=by[stem],by[stem+'-update-1']
 relations.append({'from':b['notice_id'],'to':a['notice_id'],'relation':'same_notice_url_family_update','url_suffix_evidence':True,'published_later':b['fields']['IssuedDate']>a['fields']['IssuedDate'],'title_explicit_extension':'extends' in b['fields']['DescriptionOfIncident'],'same_description':a['fields']['DescriptionOfIncident']==b['fields']['DescriptionOfIncident'],'does_not_prove':['exact changed lots','quantity expansion','affected inventory','legal or operational closure']})
report={'task_id':'CB-R2-038','scope':'independent source and public-contract pre-review; not runnable task acceptance','decision':'PASS_WITH_CONDITIONS_five_source_fields_and_notice_url_relationships_only','source_files':sources,'cleaned_file':str(CLEAN.relative_to(ROOT)),'cleaned_sha256':sha(CLEAN),'prior_review_sha256':sha(OLD/'fsa-recalls-reviewed-sample.json'),'selected_records':5,'source_fields_checked':25,'field_equality_comparisons':50,'mismatches':errors,'notice_families':3,'records':selected,'relations':relations,'distinct_notice':'fsa-prin-34-2019','limit':'Three derived notice families, not proof of three independent epidemiological incidents. Staff messages, native Issue objects and business directives must be labeled constructed.'}
assert not errors
(OUT/'source-field-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
with (OUT/'selected-source-records.csv').open('w',encoding='utf-8',newline='') as f:
 w=csv.DictWriter(f,fieldnames=['source_file','source_row']+FIELDS+['notice_id','notice_family']);w.writeheader()
 for r in selected:w.writerow({'source_file':r['source_file'],'source_row':r['source_row'],**r['fields'],'notice_id':r['notice_id'],'notice_family':r['notice_family_derived_from_url']})
print(json.dumps({k:report[k] for k in ['selected_records','source_fields_checked','field_equality_comparisons','mismatches','notice_families']}))
