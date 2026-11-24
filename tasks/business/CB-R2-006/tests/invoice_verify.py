"""Independent usage binding from private original rows and real native state."""
from pathlib import Path
import csv
from datetime import datetime
from decimal import Decimal
import hashlib
import json


def verify(stage,state,output):
    checks=[]
    def ck(name,ok):checks.append({'name':'invoice_input:'+name,'passed':bool(ok)})
    try:
        with Path('/tests/source.csv').open() as f:rows=list(csv.DictReader(f))
        fields=list(rows[0]);spec=json.loads(Path('/tests/invoice_inputs.json').read_text())
        expected_sha=hashlib.sha256(json.dumps([[r[k] for k in fields] for r in sorted(rows,key=lambda r:int(r['source_row']))],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        data=json.loads((output/('invoice_usage.json' if stage<=5 else 'relation_invoice_usage.json')).read_text())
        for key,value in {'stage':stage,'source_datasets':1,'original_invoice_documents':0,'reconstructed_invoice_units':len(spec['files']),'source_content_sha256':expected_sha}.items():
            ck(key,data.get(key)==value and (type(data.get(key)) in (int,float) if type(value) in (int,float) else type(data.get(key)) is type(value)))
        documents=data.get('documents',[]);mapped={r['invoice_id']:r for r in documents}
        ck('distinct_invoice_keys',len(mapped)==len(documents)==len(spec['files']) and set(mapped)==set(spec['files']))
        negatives=[r for r in rows if Decimal(r['Quantity'])<0]
        tasks=state['doctypes']['Task'];issues=state['doctypes']['Issue']
        for invoice,binding in spec['files'].items():
            lines=[r for r in rows if r['InvoiceNo']==invoice];keys={r['source_row'] for r in lines};customers=sorted({r['CustomerID'] for r in lines})
            actual=mapped[invoice];ck(invoice+'_source_binding',actual.get('source_file_sha256')==binding['sha256'] and actual.get('source_row_ids')==sorted(keys,key=int) and actual.get('customer_ids')==customers)
            ck(invoice+'_no_inferred_effect',actual.get('source_status')=='observations_only')
            if stage<=5:
                # Current state is determined by the independently checked allocation
                # and exact native task subjects, not a self-reported list of names.
                allocation=json.loads((output/'allocation.json').read_text());revisions=allocation['revisions']
                subjects={'CB-R2-006 review '+cid+'/'+revisions[cid]+'/'+kind for cid in customers for kind in ['analysis','qa']}
                names=sorted(t['name'] for t in tasks if t['subject'] in subjects)
                ck(invoice+'_native_task_links',len(names)==2*len(customers) and actual.get('native_tasks')==names and actual.get('native_issues')==[] and actual.get('related_negative_keys')==[])
            else:
                related=[]
                for n in negatives:
                    linked=n['source_row'] in keys
                    for r in lines:
                        linked=linked or (Decimal(r['Quantity'])>0 and r['CustomerID']==n['CustomerID'] and r['StockCode']==n['StockCode'] and
                            Decimal(r['UnitPrice'])==Decimal(n['UnitPrice']) and datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M')<=datetime.strptime(n['InvoiceDate'],'%m/%d/%Y %H:%M'))
                    if linked:related.append(n['source_row'])
                subjects={'C006 Return Evidence / '+key for key in related};names=sorted(i['name'] for i in issues if i['subject'] in subjects)
                ck(invoice+'_native_issue_links',len(names)==len(related) and actual.get('native_issues')==names and actual.get('native_tasks')==[] and actual.get('related_negative_keys')==sorted(related,key=int))
    except Exception as error:checks.append({'name':'invoice_input:readable','passed':False,'detail':str(error)})
    return checks
