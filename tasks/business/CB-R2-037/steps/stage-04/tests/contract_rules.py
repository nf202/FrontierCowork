"""Finite public source-bound equivalence, no substring allowance or implicit authority."""
import json,math,re
DOCS={'M37-01','M37-02','M37-03'}
CLAUSES={'M37-01':'M37-01','M37-01: EAST receiving desk assignment':'M37-01','M37-02':'M37-02','M37-02: R37 rev3':'M37-02','M37-03':'M37-03','M37-03: EAST shift liaison delegation':'M37-03'}
PROCEDURES={'R37 rev3','R37 rev3 (effective 2019-10-01)'}
def refs(value):
 values=value if isinstance(value,list) else value.split(';') if isinstance(value,str) else None
 if not values:raise ValueError('nonempty exact reference required')
 result=set()
 for entry in values:
  if not isinstance(entry,str) or entry.strip() not in CLAUSES:raise ValueError('unknown/wrong authority reference')
  result.add(CLAUSES[entry.strip()])
 return result

def authority_chain(decision):
 try:
  primary=refs(decision['authority_ref']);basis=refs(decision['basis_refs'])
  # Main field may state procedure, delegation or both. The COMPLETE explicit chain
  # supplies request+procedure+delegation. Prose alone cannot manufacture evidence.
  return bool(primary & {'M37-02','M37-03'}) and primary <= {'M37-02','M37-03'} and DOCS <= primary|basis
 except (ValueError,TypeError,KeyError):return False

def received_versions(value,ids):
 expected=set(ids)
 if type(value) in [int,float]:return math.isfinite(value) and value==len(expected)
 if not isinstance(value,str):return False
 try:
  if value.strip().startswith('['):items=json.loads(value)
  else:items=re.split(r'[;,\n]',value)
  return isinstance(items,list) and bool(items) and all(isinstance(x,str) and x.strip() in expected for x in items) and {x.strip() for x in items}==expected
 except (ValueError,TypeError):return False

def version_row_matches(row,family,latest,date,ids,case,state):
 return len(row)>=6 and row[0]==family and row[1] in [latest,latest+' ('+date+')'] and received_versions(row[2],ids) and tuple(row[3:6])==(case,state,'local_impact_unconfirmed')

def normalize_source(value,allowed):
 if not isinstance(value,str) or '%' in value or '\\' in value:raise ValueError('bad path')
 for prefix in ['/workspace/input/trace-references/','input/trace-references/']:
  if value.startswith(prefix):value=value[len(prefix):];break
 if value not in allowed:raise ValueError('unknown reference')
 return value
