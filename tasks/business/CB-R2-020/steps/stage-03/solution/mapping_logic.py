"""Author derivation from authentic populations and disclosed internal authority."""
import collections,csv,hashlib,json
from decimal import Decimal
from pathlib import Path

def key(*values):return json.dumps(values,ensure_ascii=False,separators=(',',':'))

def select(folder):
    folder=Path(folder)
    policy=json.loads((folder/'review_scope.json').read_text())
    selected={r['source_id']+':'+r['source_record']:r for r in csv.DictReader((folder/'spend.csv').open())}
    coverage=[]
    for path in sorted((folder/'months').glob('*.csv')):
        population=list(csv.DictReader(path.open()))
        chosen=[r for r in population if r['cost_centre'].split()[0] in policy['leading_tokens']]
        for row in chosen:
            k=row['source_id']+':'+row['source_record']
            if k in selected:assert row==selected[k]
            selected[k]=row
        coverage.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'source_id':population[0]['source_id'],'source_month':population[0]['source_month'],
                         'population_rows':len(population),'selected_rows':len(chosen)})
    return sorted(selected.values(),key=lambda r:(r['source_id'],int(r['source_record']))),coverage

def authority_audit(folder):
    folder=Path(folder);request=json.loads((folder/'scope_request.json').read_text())
    governance=json.loads((folder/'governance.json').read_text());records=json.loads((folder/'decision_register.json').read_text())['records']
    roles={r['id']:r for r in governance['delegations']};audit=[]
    for record in records:
        role=roles.get(record['delegation']);authorized=bool(role and role['signer']==record['signer'] and role['from']<=record['signed_on']<=role['until']
            and record['action'] in role['actions'] and ('*' in role.get('cost_centres',['*']) or record.get('cost_centre') in role['cost_centres']))
        effective=record['effective_from']<=request['as_of']<=record['effective_until']
        eligible=record['status']=='approved' and record['purpose']==request['purpose'] and authorized and effective
        audit.append({'record_id':record['id'],'authorization_valid':authorized,'effective_at_as_of':effective,'eligible':eligible,
                      'withdrawn':False,'applicable_confirmation':False})
    by={r['record_id']:r for r in audit}
    withdrawn={r['target'] for r in records if r['action']=='withdraw' and by[r['id']]['eligible']}
    for record in records:
        row=by[record['id']];row['withdrawn']=record['id'] in withdrawn
        row['applicable_confirmation']=row['eligible'] and not row['withdrawn'] and record['action']=='confirm_relation'
    return audit

VERSION_HEADERS=['version_key','source_id','source_month','cost_centre','service_area','source_rows','published_gbp','confirmation','confirmed_gbp','unresolved_gbp','native_journal','review_note']

def version_tables(rows,confirmed,changed=None):
    groups=collections.defaultdict(list)
    for row in rows:groups[key(row['source_id'],row['cost_centre'],row['service_area'])].append(row)
    result={}
    for k,rr in groups.items():
        first=rr[0];amount=sum((changed or {}).get(r['source_id']+':'+r['source_record'],Decimal(r['amount_gbp'])) for r in rr)
        active=key(first['cost_centre'],first['service_area']) in confirmed
        result[k]=[k,first['source_id'],first['source_month'],first['cost_centre'],first['service_area'],len(rr),float(amount),
                   'confirmed' if active else 'unresolved',float(amount if active else 0),float(0 if active else amount),'','']
    return result
