#!/usr/bin/python3
"""Technical diagnostics only. Independent expected computation, no solution import."""
import argparse,csv,hashlib,json,re,unicodedata,collections,traceback
from decimal import Decimal
from pathlib import Path
from docx import Document

def rows(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def integer(v):
 n=Decimal(str(v).replace(',','').strip())
 if not n.is_finite() or n!=n.to_integral_value():raise ValueError('nonintegral count/year')
 return int(n)
def flag(v):return str(v).strip().lower() in ('true','1','yes')
def canonical_doi(v):
 v=(v or '').strip().lower()
 for prefix in ['https://doi.org/','http://doi.org/','http://dx.doi.org/','doi:']:
  if v.startswith(prefix):v=v[len(prefix):];break
 return v.strip()
def words(t):
 s=unicodedata.normalize('NFKC',t or '').casefold();s=''.join(c if c.isalnum() else ' ' for c in s)
 return s.split()
def expected(inp,policy):
 records=rows(inp/'hits.csv');by_entity={}
 for hit in records:
  key=canonical_doi(hit['doi']) or hit['id']
  by_entity.setdefault(key,[]).append(hit)
 result={}
 for hs in by_entity.values():
  h=min(hs,key=lambda h:int(h['id'].rsplit('W',1)[1]));terms=words(h['title']);year=int(h['publication_year']) if h['publication_year'] else None
  okay=bool(h['title']) and year is not None and policy['years'][0]<=year<=policy['years'][1]
  okay=okay and h['type'] in policy['types'] and not (policy['exclude_retracted'] and flag(h['is_retracted']))
  okay=okay and any(t in terms for t in policy['recycling_tokens']) and any(t in terms for t in policy['topic_tokens']) and not any(t in terms for t in policy['exclude_tokens'])
  result[h['id']]={'id':h['id'],'doi':canonical_doi(h['doi']),'year':year,'type':h['type'],'title':h['title'],'included':bool(okay),'aliases':set(r['id'] for r in hs),'hit_ids':set(r['hit_id'] for r in hs)}
 return result

def evaluate(work,stage):
 assertions=[]
 def check(k,e,o,ok=None):assertions.append({'id':k,'expected':e,'observed':o,'pass':bool(e==o if ok is None else ok)})
 def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
 out=work/'out';inp=work/'input';readable=False
 try:
  ledger=rows(out/'ledger.csv');doc=Document(out/'brief.docx');readable=bool(ledger and ledger[0].get('id') and any(p.text.strip() for p in doc.paragraphs))
 except Exception:pass
 check('business_draft','readable ledger and brief',readable,readable)
 if not readable:return assertions,False
 p=json.loads((inp/('update/policy.json' if stage=='revision' else 'policy.json')).read_text());want=expected(inp,p)
 got={r['id']:r for r in ledger};check('ledger.unique',len(ledger),len(got));check('ledger.coverage',len(want),len(got),set(want)==set(got))
 errors=[]
 for ident,e in want.items():
  r=got.get(ident,{})
  try:
   good=flag(r.get('included'))==e['included'] and integer(r.get('year'))==e['year'] and r.get('type')==e['type'] and r.get('title')==e['title'] and canonical_doi(r.get('doi'))==e['doi'] and set(str(r.get('aliases','')).split(';'))==e['aliases'] and set(str(r.get('hit_ids','')).split(';'))==e['hit_ids'] and bool(str(r.get('reason','')).strip())
  except Exception:good=False
  if not good:errors.append(ident)
 check('ledger.membership_fields_lineage',0,len(errors),not errors)
 selected=[r for r in want.values() if r['included']];annual={y:sum(r['year']==y for r in selected) for y in range(p['years'][0],p['years'][1]+1)};typed={t:sum(r['type']==t for r in selected) for t in p['types']}
 try:
  a=rows(out/'annual.csv');av={integer(r['year']):integer(r['count']) for r in a};check('annual',annual,av,annual==av and len(a)==len(av))
  t=rows(out/'type_counts.csv');tv={r['type']:integer(r['count']) for r in t};check('types',typed,tv,typed==tv and len(t)==len(tv))
 except Exception as ex:check('tables','readable',type(ex).__name__,False)
 tables=[]
 for table in doc.tables:
  if not table.rows:continue
  header=[c.text.strip().lower() for c in table.rows[0].cells]
  yr=next((i for i,s in enumerate(header) if s in ['year','年份','出版年','年度']),None);ct=next((i for i,s in enumerate(header) if s in ['count','数量','条目数','纳入数']),None)
  if yr is not None and ct is not None:
   try:
    rr={integer(row.cells[yr].text):integer(row.cells[ct].text) for row in table.rows[1:]};tables.append((rr,len(table.rows)-1))
   except ValueError:pass
 check('X.independent_brief_series',annual,[r for r,n in tables],any(r==annual and n==len(annual) for r,n in tables))
 check('brief.embedded_figure','at least one embedded figure',len(doc.inline_shapes),len(doc.inline_shapes)>0)
 check('atlas.editable','SVG with graphic elements', (out/'trends.svg').is_file(),(out/'trends.svg').is_file() and '<svg' in (out/'trends.svg').read_text() and any(t in (out/'trends.svg').read_text() for t in ['<rect','<path','<circle']))
 check('pipeline.delivered',True,(out/'pipeline.py').is_file() and (out/'README.md').is_file())
 if stage=='revision':
  try:
   rec=json.loads((work/'collected/receipt.json').read_text());check('D.event','P47-scope-v2',rec.get('event_id'));check('D.receipt_producer','trusted_setup_root|harbor_step_setup_nonroot (r2: step setup may run as agent user; custody recorded, not scored)',{'producer':rec.get('producer'),'custody':rec.get('custody','root_owned_0444')},rec.get('producer') in ('trusted_setup_root','harbor_step_setup_nonroot'))
   hashes=rec['draft_sha256'];bad=[n for n,h in hashes.items() if sha(work/'collected/draft'/n)!=h];check('D.archive_hashes',[],bad)
   old=rows(work/'collected/draft/ledger.csv');oldm={r['id']:flag(r['included']) for r in old}
   expected_changes={i:(oldm.get(i,False),r['included']) for i,r in want.items() if oldm.get(i,False) or r['included']}
   cc=rows(out/'changes.csv');actual={r['id']:(flag(r['old_included']),flag(r['new_included'])) for r in cc}
   check('D.actual_draft_delta',len(expected_changes),len(actual),actual==expected_changes and len(cc)==len(actual))
   check('X.both_resources_changed',True,all(sha(out/n)!=hashes[n] for n in ['ledger.csv','brief.docx']))
  except Exception as ex:check('D.collection','readable protected archive and actual delta',type(ex).__name__,False)
 return assertions,readable

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--work',type=Path,default=Path('/work'));ap.add_argument('--stage',choices=['draft','revision'],default='revision');ap.add_argument('--result-dir',type=Path,default=Path('/logs/verifier'));a=ap.parse_args()
 try:checks,ready=evaluate(a.work,a.stage)
 except Exception as e:checks=[{'id':'evaluation_error','expected':'valid submission','observed':traceback.format_exc(),'pass':False}];ready=False
 good=bool(checks) and all(r['pass'] for r in checks)
 result={'evaluator_version':'P47-technical-v1','stage':a.stage,'assertions':checks,'technical_diagnostic':int(good),'strict_pass':None,'scientific_review':'pending_independent','visual_review':'pending_native_render_inspection','custody':'receipt fields/hash consistency only; trusted host must bind actual setup, archived draft and container identities','equivalents':'alternate native atlas format or unrecognized equivalent headers route to independent semantic mapping, never automatically a business failure'}
 a.result_dir.mkdir(parents=True,exist_ok=True);(a.result_dir/'verdict.json').write_text(json.dumps(result,indent=2,ensure_ascii=False));(a.result_dir/'reward.json').write_text(json.dumps({'technical_diagnostic':float(good),**({'draft_ready':float(ready)} if a.stage=='draft' else {})}));print(json.dumps({'stage':a.stage,'technical_diagnostic':int(good),'draft_ready':ready,'checks':len(checks),'failed':[r['id'] for r in checks if not r['pass']]}))
if __name__=='__main__':main()
