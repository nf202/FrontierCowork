"""Independent FSA16quarter projection/lineage audit; no cleaner imports or edits."""
import collections,csv,datetime,hashlib,io,json,re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
R=Path.cwd();O=Path(__file__).resolve().parent;S=R/'docs/materials/20261101-business-real50-v2/fsa-quarter-source-v1';D=S/'derived-v1';CAT=R/'docs/research/20261029-real50-v2/source-review/replacements/product-recalls-data.response';F=['DescriptionOfIncident','ActionTaken','RiskToConsumers','LinkToNotice','IssuedDate'];checks=[]
def ck(n,v):checks.append(dict(name=n,passed=bool(v)))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Catalog(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.meta={}
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='a' and 'href' in a:self.links.append(a['href'])
  if tag=='meta' and 'name' in a:self.meta[a['name']]=a.get('content')
cat=Catalog();cat.feed(CAT.read_text());ck('dataset_specific_publisher',cat.meta['dc:publisher']=='Food Standards Agency');ck('dataset_specific_licence',cat.meta['dc:rights']=='UK Open Government Licence (OGL)')
m=json.loads((S/'manifest.json').read_text());report=json.loads((D/'cleaning-report.json').read_text());allrows=json.loads((D/'rows.json').read_text());byfile=collections.defaultdict(list)
for row in allrows:byfile[row['source_file']].append(row)
sources=[];qmarks=[];extras=[];fields=collections.Counter();coordinates=[];observations=[];warnings=[]
for entry in m['files']:
 p=R/entry['file'];raw=p.read_bytes();ck('raw_sha256:'+entry['path'],hashlib.sha256(raw).hexdigest()==entry['sha256']);ck('raw_blob_sha:'+entry['path'],hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['github_blob_sha']);ck('raw_size_status:'+entry['path'],len(raw)==entry['bytes'] and entry['status']==200)
 if not entry['path'].endswith('.csv'):continue
 direct='https://fsadata.github.io/product-recalls-and-withdrawals/'+entry['path'];ck('exact_catalog_resource:'+p.name,direct in cat.links);ck('pinned_raw_resource:'+p.name,entry['url']=='https://raw.githubusercontent.com/fsadata/product-recalls-and-withdrawals/'+m['commit_tree_sha']+'/'+entry['path'])
 try:text=raw.decode('utf-8-sig');encoding='utf-8-sig'
 except UnicodeDecodeError:text=raw.decode('cp1252');encoding='cp1252'
 reader=csv.reader(io.StringIO(text,newline=''));header=next(reader);lastline=reader.line_num;original=[];derived=list(csv.DictReader((D/p.name).open(newline='')));positions=[]
 for i,vals in enumerate(reader,1):
  ck(f'field_count:{p.name}:{i}',len(vals)==len(header));row=dict(zip(header,vals));original.append(row);positions.append((i,lastline+1,reader.line_num));lastline=reader.line_num
 ck('same_record_count:'+p.name,len(original)==len(derived)==len(byfile[p.name]));ck('csv_json_consistent:'+p.name,derived==byfile[p.name]);extra=set(header)-set(F);extras.extend(extra);fields.update(header)
 monthnames={name.lower():i for i,name in enumerate(['January','February','March','April','May','June','July','August','September','October','November','December'],1)};match=re.fullmatch(r'product-recalls-and-withdrawals-(\w+)-(\d+)-to-(\w+)-(\d+)-quarter-(\d).csv',p.name);sm,sy,em,ey,q=match.groups();lo=datetime.date(int(sy),monthnames[sm],1);hi=(int(ey),monthnames[em])
 for (i,start,end),rawrow,row in zip(positions,original,derived):
  ident=p.name+':'+str(i)
  for field in F:ck('exact_original_field:'+ident+':'+field,row[field]==rawrow[field])
  ck('record_locator:'+ident,row['source_file']==p.name and row['source_row']==str(i));ck('publisher_RowNumber:'+ident,row['publisher_row_number']==rawrow.get('RowNumber',''))
  date=datetime.date.fromisoformat(row['IssuedDate']);ck('source_date_in_calendar_period:'+ident,(lo.year,lo.month)<=(date.year,date.month)<=hi)
  ck('calendar_fiscal_labels:'+ident,row['filename_period_start']==lo.isoformat() and row['filename_period_end_month']==f'{hi[0]}-{hi[1]:02}' and row['publisher_fiscal_quarter_label']==q)
  url=urlparse(rawrow['LinkToNotice']);slug=url.path.rstrip('/').split('/')[-1];family=re.fullmatch(r'(fsa-prin-\d+-\d{4})(?:-update-(\d+))?',slug.lower());ck('notice_url_official:'+ident,url.netloc=='www.food.gov.uk' and url.scheme in ['http','https']);ck('exact_url_derivation:'+ident,row['notice_id']==slug and row['notice_family']==(family[1] if family else ''))
  suspected=any('?' in rawrow[f] for f in F[:3]);ck('no_corruption_repair:'+ident,row['source_encoding_warning']==('publisher_question_marks_preserved' if suspected else ''))
  if suspected:qmarks.append(dict(source_key=ident,fields=[f for f in F[:3] if '?' in rawrow[f]]))
  if any(re.search(r'\[\d+\]',rawrow[f]) for f in F[:3]):warnings.append(dict(source_key=ident,type='source_footnote_reference_without_note',fields=[f for f in F[:3] if re.search(r'\[\d+\]',rawrow[f])]))
  coordinates.append(dict(source_file=p.name,source_record=i,physical_line_start=start,physical_line_end=end));observations.append(row)
 source_report=next(x for x in report['source_files'] if x['file']==p.name);ck('cleaning_summary:'+p.name,source_report['rows']==len(original) and source_report['encoding']==encoding and source_report['source_sha256']==sha(p) and source_report['derived_sha256']==sha(D/p.name) and source_report['original_extra_fields']==sorted(extra));sources.append(dict(file=p.name,rows=len(original),catalog_url=direct,pinned_url=entry['url'],sha256=sha(p),encoding=encoding,original_extra_fields=sorted(extra)))
old=list(csv.DictReader((R/'docs/materials/20261029-business-real50-v2/cleaned/fsa-recalls.csv').open(newline='')));mapping=[]
for row in old:
 matches=[r for r in allrows if all(r[f]==row[f] for f in F)];ck('old47_exact:'+row['source_file']+':'+row['source_row'],len(matches)==1)
 if len(matches)==1:mapping.append(dict(old_source_file=row['source_file'],old_source_row=row['source_row'],file=matches[0]['source_file'],source_row=matches[0]['source_row']))
ck('old_mapping_exact',len(old)==47 and mapping==report['prior47_exact_matches']);ck('whole272_count',len(observations)==len(allrows)==272);ck('sixteen_quarters',len(sources)==report['publications']==16);ck('all_json_observations',observations==allrows);ck('forty_questionmark_rows',len(qmarks)==report['question_mark_records']==40);ck('only_RowNumber_new_original_field',set(extras)=={'RowNumber'});ck('catalog_evidence_hash',report['catalog_evidence']['sha256']==sha(CAT));urlcounts=collections.Counter(r['LinkToNotice'] for r in observations);dups={k:n for k,n in urlcounts.items() if n>1};ck('duplicates_retained',dups==report['duplicate_urls'])
families=collections.defaultdict(list)
for row in allrows:
 if row['notice_family']:families[row['notice_family']].append(dict(source_file=row['source_file'],source_row=row['source_row'],notice_id=row['notice_id'],issued=row['IssuedDate']))
multifamily={k:v for k,v in families.items() if len(v)>1};unknown=sum(not r['notice_family'] for r in allrows)
result=dict(status='passed' if all(c['passed'] for c in checks) else 'needs_fix',check_count=len(checks),checks=checks,publications=16,records=272,source_families=1,source_formats=['CSV'],sources=sources,inherited_rows=47,new_rows=225,question_mark_rows=qmarks,source_footnote_warnings=warnings,duplicate_urls=dups,unknown_notice_family_rows=unknown,standardized_notice_families=len(families),multiple_record_standardized_families=multifamily,action_values=dict(collections.Counter(r['ActionTaken'] for r in allrows)),original_field_population=dict(fields),scope='Independent raw-byte, field/locator projection and official catalogue binding; no cleaner import, source modification or new download.',evidence_sha256={str(p.relative_to(R)):sha(p) for p in [S/'manifest.json',D/'cleaning-report.json',D/'rows.json',CAT,R/'docs/research/20261101-real50-standard-v2/clean_fsa_quarters.py']},new_downloads=0,model_calls=0)
(O/'source-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(O/'physical-source-coordinates.json').write_text(json.dumps(coordinates,indent=2)+'\n');print(result['status'],len(checks),'family_unknown',unknown,'multi_families',len(multifamily),'footnote_rows',len(warnings));print([c for c in checks if not c['passed']][:10])
