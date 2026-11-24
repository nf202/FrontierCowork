from source_equivalence import load_registry
SOURCE=load_registry()
import json
def verify(spec,check,output):
 try:
  rows=json.loads((output/'source_coverage.json').read_text())['publications'];by={r['source_id']:r for r in rows};expected=spec['coverage']
  check('source_coverage',len(rows)==len(by) and set(by)=={r['source_id'] for r in expected}
   and all(all(SOURCE.field(k,by[r['source_id']].get(k),v) for k,v in r.items()) for r in expected)
   and all(all(type(r[k]) in (int,float) for k in ['selected_rows','population_rows']) for r in rows))
 except Exception as error:check('coverage_readable',False,str(error))
