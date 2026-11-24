"""Author reference: resolve complementary commission, routing and signed-policy records."""
import json
from pathlib import Path

def resolve(root):
    root = Path(root)
    request = json.loads((root/'commission.json').read_text())
    routes = json.loads((root/'finance_routes.json').read_text())
    purpose = routes['routes'][request['work_product']]
    approvals = json.loads((root/'approval_register.json').read_text())
    candidates = []
    for name in json.loads((root/'policy_index.json').read_text())['documents']:
        doc = json.loads((root/name).read_text())
        authorization = approvals['documents'].get(doc['id'], {})
        if (doc['purpose'] == purpose and authorization.get('status') == 'approved'
                and authorization.get('role') == 'finance_reporting_owner'
                and authorization.get('approved_on', '9999') <= request['as_of']
                and doc['effective_from'] <= request['as_of']
                and (not doc.get('effective_until') or request['as_of'] < doc['effective_until'])):
            candidates.append((doc['effective_from'], name, doc))
    if not candidates:
        raise ValueError('No applicable approved reporting policy; keep prior work and ask owner.')
    candidates.sort(key=lambda x:x[0])
    if len(candidates)>1 and candidates[-1][0] == candidates[-2][0]:
        raise ValueError('Conflicting effective policy; owner decision required.')
    _, name, policy = candidates[-1]
    return policy, {'as_of':request['as_of'],'work_product':request['work_product'],
        'purpose':purpose,'governing_policy':policy['id'],'policy_file':name,
        'evidence_files':['commission.json','finance_routes.json','approval_register.json','policy_index.json',name],
        'source_scope':'published_daily_flows','unresolved_action':'retain_unclassified',
        'explanation':'The commission identifies a cash-review work product. Finance routing determines its purpose; the signed approval register and effective interval determine the applicable policy. Receipt order and obsolete draft workbook values do not establish authority. Official fields remain unchanged.'}

if __name__ == '__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,default=Path('/workspace/input'));p.add_argument('--output',type=Path,default=Path('/workspace/output'));a=p.parse_args()
    policy,resolution=resolve(a.input);a.output.mkdir(parents=True,exist_ok=True)
    (a.input/'classification.json').write_text(json.dumps({'mapping':policy['mapping'],'origin':'derived_from_constructed_approved_policy'},indent=2))
    (a.output/'material_resolution.json').write_text(json.dumps(resolution,indent=2))
