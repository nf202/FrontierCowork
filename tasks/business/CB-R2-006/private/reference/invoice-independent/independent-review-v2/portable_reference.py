"""Independent invoice input reference; only standard library and retained inputs.
--task TASK --output OUT [--raw RAW_CSV]
With --raw, scans the entire original table to check complete transaction units.
Without --raw, checks envelope source identity and derives current-stage quantities, content hashes and native-link obligations.
No author, grader, fixture expectations or earlier result imports.
"""
from pathlib import Path
from collections import defaultdict
from decimal import Decimal,ROUND_HALF_UP,ROUND_FLOOR
import argparse,csv,datetime as dt,hashlib,json,math
FIELDS=['source_row','InvoiceNo','StockCode','Quantity','InvoiceDate','UnitPrice','CustomerID','Country']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def content(rows):return hashlib.sha256(json.dumps([[r[k] for k in FIELDS] for r in sorted(rows,key=lambda r:int(r['source_row']))],ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest()
def amount(r):return Decimal(r['Quantity'])*Decimal(r['UnitPrice'])
def date(r):return dt.datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M')
def load(task,raw):
 stages={};received={};input_paths={};first_fingerprints={};all_sources={};raw_sha=None
 source_review=json.loads((task/'provenance/invoice-source-review/source-checks.json').read_text());known_raw=source_review['source_hashes']['raw'];commission=json.loads((task/'public/input/commission.json').read_text());assert commission['source_columns']==FIELDS
 for stage in range(1,11):
  incoming={};folder=task/f'steps/stage-{stage:02}/workdir/invoices'
  for p in sorted(folder.glob('*.json')):
   d=json.loads(p.read_text());key=d['invoice_id'];assert key==p.stem and d['source_raw_sha256']==known_raw;assert d['complete_in_published_table'] is True and d['line_count']==len(d['lines'])
   for row in d['lines']:assert row['InvoiceNo']==key and list(row)==FIELDS and all(type(v) is str for v in row.values())
   if key in received:assert received[key]['document']==d
   entry={'document':d,'file_sha256':sha(p)};received[key]=entry;incoming[key]=sha(p);input_paths[str(p.relative_to(task))]=sha(p);all_sources[key]=d['lines']
  rows=[row for key,e in received.items() for row in e['document']['lines']];bykey={r['source_row']:r for r in rows};assert len(bykey)==len(rows);rows=sorted(rows,key=lambda r:int(r['source_row']));groups=defaultdict(list)
  for row in rows:groups[row['CustomerID']].append(row)
  accounts={}
  for cid,lines in sorted(groups.items()):
   positive=sum((amount(r) for r in lines if amount(r)>=0),Decimal(0));negative=sum((amount(r) for r in lines if amount(r)<0),Decimal(0));net=positive+negative;fp=content(lines)
   if stage==1:first_fingerprints[cid]=fp
   revision='r1' if fp==first_fingerprints.get(cid,content([])) else 'r2';accounts[cid]={'rows':len(lines),'positive_gbp':str(positive),'negative_gbp':str(negative),'net_gbp':str(net),'fingerprint':fp,'revision':revision,'analyst_hours':1+math.ceil(len(lines)/40),'qa_hours':1+int(negative<0),'priority_value':int((abs(negative)*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP)+(max(net,Decimal(0))*10).to_integral_value(rounding=ROUND_FLOOR))}
  negative=[r for r in rows if Decimal(r['Quantity'])<0];positive=[r for r in rows if Decimal(r['Quantity'])>0];candidates={}
  if stage>=6:
   for neg in negative:
    possible=[r for r in positive if r['CustomerID']==neg['CustomerID'] and r['StockCode']==neg['StockCode'] and Decimal(r['UnitPrice'])==Decimal(neg['UnitPrice']) and date(r)<=date(neg)]
    candidates[neg['source_row']]=[r['source_row'] for r in sorted(possible,key=lambda r:(date(r),int(r['source_row'])))]
  docs={}
  for key,e in sorted(received.items()):
   lines=e['document']['lines'];ids={r['source_row'] for r in lines};cids=sorted({r['CustomerID'] for r in lines});related=sorted([neg['source_row'] for neg in negative if neg['source_row'] in ids or ids.intersection(candidates.get(neg['source_row'],[]))],key=int) if stage>=6 else []
   tasks=sorted('CB-R2-006 review '+cid+'/'+accounts[cid]['revision']+'/'+kind for cid in cids for kind in ['analysis','qa']) if stage<=5 else []
   docs[key]={'invoice_id':key,'source_file_sha256':e['file_sha256'],'source_row_ids':sorted(ids,key=int),'customer_ids':cids,'expected_native_task_subjects':tasks,'expected_native_issue_subjects':sorted('C006 Return Evidence / '+k for k in related),'related_negative_keys':related,'source_status':'observations_only'}
  monthly={}
  for row in rows:
   month=date(row).strftime('%Y-%m');v=monthly.setdefault(month,{'rows':0,'positive_gbp':Decimal(0),'negative_gbp':Decimal(0)});v['rows']+=1;v['positive_gbp' if amount(row)>=0 else 'negative_gbp']+=amount(row)
  for v in monthly.values():v['net_gbp']=str(v['positive_gbp']+v['negative_gbp']);v['positive_gbp']=str(v['positive_gbp']);v['negative_gbp']=str(v['negative_gbp'])
  stages[str(stage)]={'new_invoice_ids':sorted(incoming),'received_invoice_ids':sorted(received),'source_rows':len(rows),'source_content_sha256':content(rows),'accounts':accounts,'candidate_positive_keys':candidates,'documents':docs,'monthly':monthly,'relationless_units':[key for key,d in docs.items() if stage>=6 and not d['related_negative_keys']]}
 if raw:
  assert sha(raw)==known_raw;original=defaultdict(list);total=0
  with raw.open(newline='') as f:
   for rowno,row in enumerate(csv.DictReader(f),2):
    total+=1
    if row['InvoiceNo'] in all_sources:original[row['InvoiceNo']].append({'source_row':str(rowno),**{k:row[k] for k in FIELDS if k!='source_row'}})
  assert total==541909 and dict(original)==all_sources
 return {'schema':'retail006-independent-input-reference-v1','source_raw_sha256':known_raw,'source_fields':FIELDS,'source_datasets':1,'original_invoice_documents':0,'source_families':1,'input_files':input_paths,'method':'Original records grouped by published identity; independent Decimal arithmetic, canonical original-string content digest and candidate-rule enumeration. Native names resolved only against actual state later.','stages':stages}
def main():
 p=argparse.ArgumentParser();p.add_argument('--task',type=Path,required=True);p.add_argument('--raw',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();result=load(a.task,a.raw);a.output.write_text(json.dumps(result,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
