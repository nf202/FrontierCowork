from source_equivalence import load_registry
SOURCE=load_registry()
"""Exact evidence coverage, authority decisions and source-period native links."""
import collections,json
from pathlib import Path

def relation_keys(values):
    if not isinstance(values,list):raise ValueError('Relation keys must be a list')
    parsed=[]
    for value in values:
        if not isinstance(value,str):raise ValueError('Relation key must be JSON text')
        pair=json.loads(value)
        if not isinstance(pair,list) or len(pair)!=2 or not all(isinstance(x,str) for x in pair):
            raise ValueError('Relation key must encode exactly two literal strings')
        parsed.append(tuple(pair))
    if len(set(parsed))!=len(parsed):raise ValueError('Duplicate relation identity')
    return set(parsed)

def verify(spec,check,w,output):
    expected=spec['mapping_extension']
    try:
        records=json.loads((output/'source_coverage.json').read_text())['publications'];by={r['source_id']:r for r in records}
        check('monthly_publication_coverage',len(by)==len(records) and set(by)=={r['source_id'] for r in expected['coverage']}
            and all(all(SOURCE.field(k,by[r['source_id']].get(k),v) for k,v in r.items()) for r in expected['coverage'])
            and all(all(isinstance(r[k],(int,float)) and not isinstance(r[k],bool) for k in ['population_rows','selected_rows']) for r in records))
    except Exception as error:check('monthly_publication_coverage_readable',False,str(error))
    try:
        audit=json.loads((output/'decision_audit.json').read_text());records=audit['records'];by={r['record_id']:r for r in records}
        check('authority_audit_identity',audit.get('request_id')==expected['request_id'] and audit.get('as_of')==expected['as_of'])
        check('authority_audit_complete',len(by)==len(records) and set(by)=={r['record_id'] for r in expected['audit']}
            and all(all(by[r['record_id']].get(k)==v and (type(by[r['record_id']].get(k)) is bool if isinstance(v,bool) else True) for k,v in r.items()) for r in expected['audit']))
    except Exception as error:check('authority_audit_readable',False,str(error))
    mappings={r[0]:r for r in w['Mappings'].iter_rows(min_row=2,values_only=True) if r[0] is not None}
    for row in w['ObservedVersions'].iter_rows(min_row=2,values_only=True):
        if row[0] is None:continue
        group=json.dumps([row[3],row[4]],ensure_ascii=False,separators=(',',':'))
        check('period_native_link:'+row[0],group in mappings and row[10]==mappings[group][8])
    if spec['stage']>=5:
        try:
            item=json.loads((output/'clarification.json').read_text())
            check('precise_clarification_without_normalizing',item.get('proposal_id')=='NORMALIZE-05'
                and item.get('normalization_authorized') is False
                and relation_keys(item.get('unresolved_exact_relations',[]))==relation_keys(expected['unresolved_composites'])
                and item.get('requested_authority')=='controller' and isinstance(item.get('request'),str) and bool(item['request'].strip()))
        except Exception as error:check('clarification_readable',False,str(error))
