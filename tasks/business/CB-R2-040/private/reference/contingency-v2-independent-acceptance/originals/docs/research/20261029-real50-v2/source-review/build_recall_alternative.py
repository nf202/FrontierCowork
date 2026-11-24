"""Exact FSA CSV excerpts; source facts only, no constructed orders or answers."""
from pathlib import Path
import csv,io,json,re,hashlib,datetime
P=Path(__file__).parent/'replacements'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
result={'schema_version':'1.0','review_decision':'PASS_WITH_CONDITIONS','publisher':'Food Standards Agency','catalog_url':'https://www.data.gov.uk/dataset/dd196518-9447-40ad-a097-f0a055b07af1/product-recalls-and-withdrawals','catalog_evidence_file':'product-recalls-data.response','catalog_evidence_sha256':H(P/'product-recalls-data.response'),'license':'Open Government Licence','license_scope_quote':'Licence UK Open Government Licence (OGL)','attribution':'Contains public sector information licensed under the Open Government Licence v3.0. Source: Food Standards Agency, Product Recalls and Withdrawals.','conditions':['Only reviewed five CSV fields are covered; no linked attachments, images or logos.','Notice URLs are provenance, not evidence that linked content has been downloaded or licensed.','Company/product names are factual identifiers; do not imply endorsement.','Preserve source question marks and punctuation corruption; do not silently repair names.','No stock, order, lot code, distribution, receipt, refund or closure evidence is present in CSV; any constructed completion must be marked.','Updates are notice history; do not infer precise changed lot scope without underlying notice detail.','No claim of licensing third-party material elsewhere on linked pages; no claim that OGL expressly mentions AI training.'],'sources':[]}
for f in sorted(P.glob('fsa-recalls-2019-q*.response')):
 receipt=json.loads(f.with_suffix('.receipt.json').read_text());assert H(f)==receipt['sha256'];rows=list(csv.DictReader(io.StringIO(f.read_text(encoding='utf-8-sig'))));out=[]
 for i,r in enumerate(rows,1):
  assert list(r)==['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate']
  datetime.date.fromisoformat(r['IssuedDate'])
  assert r['LinkToNotice'].startswith('https://www.food.gov.uk/news-alerts/alert/')
  key=r['LinkToNotice'].rsplit('/',1)[1];family=re.sub(r'-update-\d+$','',key)
  out.append({'source_row':i,'notice_id':key,'notice_family_derived_from_url':family,'fields':r,'source_encoding_warning':any('?' in v for k,v in r.items() if k!='LinkToNotice')})
 result['sources'].append({'file':f.name,'url':receipt['url'],'sha256':H(f),'rows':out})
result['row_count']=sum(len(s['rows']) for s in result['sources']);result['notice_family_count']=len({r['notice_family_derived_from_url'] for s in result['sources'] for r in s['rows']});result['source_encoding_warning_count']=sum(r['source_encoding_warning'] for s in result['sources'] for r in s['rows'])
(P/'fsa-recalls-reviewed-sample.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print({k:v for k,v in result.items() if k.endswith('count')})
