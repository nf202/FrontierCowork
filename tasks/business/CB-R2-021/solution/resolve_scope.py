"""Author material interpreter. Reads only public request/governance/decision records."""
import json,csv,datetime as dt
from pathlib import Path

def resolve(folder, rows_override=None):
 request=json.loads((folder/'scope_request.json').read_text());gov=json.loads((folder/'governance.json').read_text());events=json.loads((folder/'decision_register.json').read_text())['records'];today=request['as_of'];kind=request['kind'];rows=rows_override if rows_override is not None else list(csv.DictReader((folder/'spend.csv').open()));records={x['id']:x for x in events};assert len(records)==len(events)
 def authority(e):
  role=next((x for x in gov['delegations'] if x['id']==e['delegation']),None)
  return role and role['signer']==e['signer'] and role['from']<=e['signed_on']<=role['until'] and e['action'] in role['actions'] and ('*' in role.get('cost_centres',['*']) or e.get('cost_centre') in role['cost_centres'])
 def valid(e):return e['status']=='approved' and authority(e) and e['effective_from']<=today<=e['effective_until'] and e['purpose']==request['purpose']
 active={e['id']:e for e in events if valid(e)}
 withdrawn={e['target'] for e in active.values() if e['action']=='withdraw'}
 applicable={i:e for i,e in active.items() if i not in withdrawn and e['action']!='withdraw'}
 evidence=['request:'+request['id'],'governance:'+gov['id']]
 if kind=='mapping':
  keys=sorted({json.dumps([r['cost_centre'],r['service_area']],ensure_ascii=False,separators=(',',':')) for r in rows});decisions=[]
  for key in keys:
   cc,service=json.loads(key);related=[e for e in events if e.get('cost_centre')==cc and e.get('service_area') in [service,'*']];chosen=[e for e in applicable.values() if e['action']=='confirm_relation' and e.get('cost_centre')==cc and e.get('service_area')==service]
   citations=evidence+['record:'+e['id'] for e in related]+['record:'+e['id'] for e in events if e.get('target') in {x['id'] for x in related}]
   decisions.append({'key':key,'action':'analysis_draft' if chosen else 'retain_unresolved','basis':citations,'explanation':'Exact observed relation; use signed delegation and effective business date. Expired, unauthorized, withdrawn and wildcard records do not confirm a relation.'})
 else:
  families=gov['expense_families'];decisions=[]
  for r in rows:
   key=r['source_id']+':'+r['source_record'];family=families.get(r['expense_type'],'other')
   def match(e):return ('*' in e['services'] or r['service_area'] in e['services']) and ('*' in e['families'] or family in e['families']) and ('*' in e['aliases'] or r['supplier_alias'] in e['aliases']) and (not e.get('expense') or r['expense_type']==e['expense'])
   include=any(e['action']=='include' and match(e) for e in applicable.values());exclusions=[e for e in applicable.values() if e['action']=='exclude' and match(e)];selected=include and not exclusions
   citations=evidence+['record:'+e['id'] for e in events if e['action']=='include' or e['action']=='withdraw' or match(e)]
   decisions.append({'key':key,'action':'include' if selected else 'exclude','basis':citations,'explanation':'Current-purpose inclusion needs valid delegation; active exception overrides inclusion. Withdrawn, expired or different-purpose records do not control this committee packet.'})
 return {'request_id':request['id'],'as_of':today,'kind':kind,'origin':'Agent-derived decision from disclosed constructed internal materials','decisions':decisions}
if __name__=='__main__':
 inp=Path('/workspace/input');out=Path('/workspace/output');out.mkdir(exist_ok=True);
 from supplier_logic import select
 rows,_=select(inp)
 (out/'scope_decision.json').write_text(json.dumps(resolve(inp,rows),indent=2)+'\n')
