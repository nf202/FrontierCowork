"""Independent deterministic checks over native server snapshot + retained sources."""
import argparse,collections,csv,json
from decimal import Decimal
from pathlib import Path
D=lambda x:Decimal(str(x or 0)).quantize(Decimal('.01'))
def evaluate(snapshot,source):
    state=snapshot['initial'];groups=collections.defaultdict(list)
    for r in csv.DictReader(open(source)):groups[(r['source_id'],r['transaction_no_as_published'])].append(r)
    docs=snapshot['doctypes']['Journal Entry'];checks=[]
    def check(name,ok,details=None):checks.append({'name':name,'passed':bool(ok),'details':details})
    check('exact_draft_count',len(docs)==len(groups),{'expected':len(groups),'actual':len(docs)})
    check('no_submitted_business_records',not snapshot['unexpected_submitted'])
    selected=[]
    for (source_id,txn),rows in groups.items():
        key=source_id+'/'+txn;matches=[d for d in docs if source_id in (d.get('user_remark') or '') and txn in (d.get('user_remark') or '')]
        check(key+':unique_native_draft',len(matches)==1)
        if len(matches)!=1:continue
        d=matches[0];selected.append(d['name']);lines=d['accounts']
        check(key+':draft_company_date',d['docstatus']==0 and d['company']==state['company'] and str(d['posting_date'])==state['posting_date'])
        expected=collections.Counter((state['cost_centres'][r['cost_centre']],max(D(r['amount_gbp']),D(0)),max(-D(r['amount_gbp']),D(0)),r['source_id']+':'+r['source_record']) for r in rows)
        actual=collections.Counter((r.get('cost_center'),D(r.get('debit_in_account_currency')),D(r.get('credit_in_account_currency')),r.get('user_remark')) for r in lines if r['account']==state['accounts']['expense'])
        check(key+':every_published_line_amount_sign_costcentre',actual==expected)
        net=sum(D(r['amount_gbp']) for r in rows);contra=[r for r in lines if r['account']==state['accounts']['clearing']]
        check(key+':exact_clearing_balance',len(contra)==1 and D(contra[0].get('debit_in_account_currency'))==max(-net,D(0)) and D(contra[0].get('credit_in_account_currency'))==max(net,D(0)))
        check(key+':no_extra_account_lines',len(lines)==len(rows)+1)
    check('each_journal_maps_once',len(set(selected))==len(selected))
    passed=sum(c['passed'] for c in checks)
    return {'task_id':state['task_id'],'reward':int(all(c['passed'] for c in checks)),'check_pass_fraction':passed/len(checks),'passed':passed,'total':len(checks),'checks':checks,'scope':'native journal reconciliation, not a full feature or agent difficulty acceptance'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('snapshot');p.add_argument('source');p.add_argument('--output');a=p.parse_args();r=evaluate(json.loads(Path(a.snapshot).read_text()),a.source);text=json.dumps(r,indent=2,ensure_ascii=False)+'\n';print(text)
    if a.output:Path(a.output).write_text(text)
