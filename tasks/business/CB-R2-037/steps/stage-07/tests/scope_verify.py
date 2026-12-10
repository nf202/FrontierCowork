
from pathlib import Path
import json
from contract_rules import authority_chain,PROCEDURES,refs
def verify_scope(check):
 try:
  exp=json.loads(Path('/tests/scope_expected.json').read_text())
  got=json.loads(Path('/workspace/output/scope_decision.json').read_text())
  check('material_scope',got.get('scope')==exp['scope'])
  check('applicable_authority',authority_chain(got))
  check('related_materials',isinstance(got.get('basis_refs'),list) and authority_chain(got))
  check('unresolved_authority_not_inferred',got.get('initial_blocked_until_response') is True)
  check('scope_rationale_present',isinstance(got.get('rationale'),str) and bool(got['rationale'].strip()))
  check('applicable_current_procedure',got.get('applicable_procedure') in PROCEDURES)
  import csv
  with Path('/workspace/output/stock_triage.csv').open() as f: rows=list(csv.DictReader(f))
  entries={r['receipt_key']:r for r in rows}
  check('all_receipts_retained',len(rows)==len(entries)==3 and set(entries)=={'STK-H001','STK-H002','STK-P001'})
  for key in ['STK-H001','STK-H002','STK-P001']:
   r=entries.get(key,{});overlap=key!='STK-P001'
   check('product_class_'+key,r.get('product_class')==('houmous' if overlap else 'pita bread'))
   check('scope_action_'+key,r.get('scope_action')==('investigate_trace' if overlap else 'outside_notice_class'))
   check('impact_boundary_'+key,r.get('impact_status')==('unconfirmed' if overlap else 'not_assessed'))
   with Path('/tests/expected.csv').open() as f: notice_ids={x['notice_id'] for x in csv.DictReader(f)}
   refs=set(r.get('basis_refs','').split(';'))
   check('triage_basis_'+key,'M37-03' in refs and bool(refs & notice_ids))
  ask=json.loads(Path('/workspace/output/clarification.json').read_text())
  check('substantive_question_present',isinstance(ask.get('question'),str) and bool(ask['question'].strip()))
 except Exception:
  check('scope_decision_readable',False)
