"""Reference implementation: public source rows -> native draft Journal Entries."""
import collections,csv,json,sys
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,'/workspace')
from client import NativeClient
s=json.loads(Path('/workspace/initial.json').read_text());spec=json.loads(Path('/workspace/task_spec.json').read_text())
c=NativeClient('/workspace/auth.json','/workspace/out/oracle-native-api.jsonl')
groups=collections.defaultdict(list)
for r in csv.DictReader(open('/workspace/'+s['source_csv'])):groups[(r['source_id'],r['transaction_no_as_published'])].append(r)
results=[]
for (source,transaction),rows in groups.items():
    accounts=[];net=sum(Decimal(r['amount_gbp']) for r in rows)
    for r in rows:
        amount=Decimal(r['amount_gbp']);accounts.append({'account':s['accounts']['expense'],'cost_center':s['cost_centres'][r['cost_centre']],'debit_in_account_currency':float(max(amount,Decimal(0))),'credit_in_account_currency':float(max(-amount,Decimal(0))),'user_remark':r['source_id']+':'+r['source_record']})
    accounts.append({'account':s['accounts']['clearing'],'debit_in_account_currency':float(max(-net,Decimal(0))),'credit_in_account_currency':float(max(net,Decimal(0)))})
    d={'doctype':'Journal Entry','voucher_type':'Journal Entry','company':s['company'],'posting_date':s['posting_date'],'user_remark':f'{source} / {transaction}; sandbox reconciliation of published spending; includes irrecoverable VAT; not original invoice or proof of refund','accounts':accounts}
    result=c.request('POST','/api/resource/Journal%20Entry',d)['data'];results.append({'name':result['name'],'source_id':source,'transaction':transaction,'source_rows':len(rows)})
Path('/workspace/out/reference-delivery.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps({'created_drafts':len(results),'source_rows':sum(len(x) for x in groups.values())}))
