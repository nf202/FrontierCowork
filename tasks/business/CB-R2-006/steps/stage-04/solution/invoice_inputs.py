"""Author-side received invoice loader and explicit native-use ledger."""
from pathlib import Path
import datetime as dt
from decimal import Decimal
import hashlib
import json
from urllib.parse import quote

FIELDS=['source_row','InvoiceNo','StockCode','Quantity','InvoiceDate','UnitPrice','CustomerID','Country']


def load(folder):
    records={};files={}
    for path in sorted(Path(folder).glob('*.json')):
        envelope=json.loads(path.read_text());identity=envelope['invoice_id']
        if identity in files:raise ValueError('Repeated invoice identity')
        files[identity]={'path':path,'envelope':envelope}
        assert envelope['complete_in_published_table'] is True and envelope['line_count']==len(envelope['lines'])
        for row in envelope['lines']:
            assert row['InvoiceNo']==identity and row['source_row'] not in records
            records[row['source_row']]=row
    return sorted(records.values(),key=lambda r:int(r['source_row'])),files


def content_sha(rows):
    values=[[r[key] for key in FIELDS] for r in sorted(rows,key=lambda r:int(r['source_row']))]
    return hashlib.sha256(json.dumps(values,ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest()


def write_usage(workspace,client,stage):
    w=Path(workspace);o=w/'output';rows,files=load(w/'input/invoices')
    tasks=client.request('GET','/api/resource/Task?fields='+quote('["*"]')+'&limit_page_length=1000')['data']
    issues=client.request('GET','/api/resource/Issue?fields='+quote('["*"]')+'&limit_page_length=1000')['data']
    revisions=json.loads((o/'allocation.json').read_text())['revisions'] if stage<=5 else None
    negatives=[r for r in rows if Decimal(r['Quantity'])<0]
    def earlier(a,b):return dt.datetime.strptime(a['InvoiceDate'],'%m/%d/%Y %H:%M')<=dt.datetime.strptime(b['InvoiceDate'],'%m/%d/%Y %H:%M')
    output=[]
    for identity,info in files.items():
        lines=info['envelope']['lines'];rowkeys={r['source_row'] for r in lines};customers=sorted({r['CustomerID'] for r in lines})
        names=[];related=[]
        if stage<=5:
            subjects={'CB-R2-006 review '+cid+'/'+revisions[cid]+'/'+kind for cid in customers for kind in ['analysis','qa']}
            names=sorted(t['name'] for t in tasks if t['subject'] in subjects)
        else:
            for negative in negatives:
                used=negative['source_row'] in rowkeys or any(Decimal(r['Quantity'])>0 and
                    r['CustomerID']==negative['CustomerID'] and r['StockCode']==negative['StockCode'] and
                    Decimal(r['UnitPrice'])==Decimal(negative['UnitPrice']) and earlier(r,negative) for r in lines)
                if used:related.append(negative['source_row'])
            wanted={'C006 Return Evidence / '+key for key in related}
            names=sorted(i['name'] for i in issues if i['subject'] in wanted)
        output.append({'invoice_id':identity,'source_file_sha256':hashlib.sha256(info['path'].read_bytes()).hexdigest(),
            'source_row_ids':sorted(rowkeys,key=int),'customer_ids':customers,
            'native_tasks':names if stage<=5 else [],'native_issues':names if stage>5 else [],
            'related_negative_keys':sorted(related,key=int),'source_status':'observations_only'})
    result={'stage':stage,'source_datasets':1,'original_invoice_documents':0,
            'reconstructed_invoice_units':len(files),'source_content_sha256':content_sha(rows),'documents':output}
    (o/('invoice_usage.json' if stage<=5 else 'relation_invoice_usage.json')).write_text(json.dumps(result,indent=2)+'\n')


if __name__=='__main__':
    import sys
    w=Path('/workspace');sys.path.insert(0,str(w));from client import NativeClient
    stage=int(sys.argv[1]);write_usage(w,NativeClient(w/'auth.json',w/'output/invoice-usage-native.jsonl'),stage)
