"""Keep explicit child names for surviving edges; omit unchanged dependency PUTs."""
def reconcile(old,targets):
 if len(targets)!=len(set(targets)):raise ValueError('duplicate target edge')
 before={r['task']:r for r in (old or {}).get('depends_on',[])}
 return [({'name':before[t]['name'],'task':t} if t in before else {'task':t}) for t in targets]
def changes(old,fields):
 result=dict(fields)
 if 'depends_on' in result:
  targets=[r['task'] for r in result['depends_on']];prior=[r['task'] for r in (old or {}).get('depends_on',[])]
  if set(targets)==set(prior) and len(prior)==len(set(prior)):result.pop('depends_on')
  else:result['depends_on']=reconcile(old,targets)
 if old:
  result={k:v for k,v in result.items() if k=='depends_on' or old.get(k)!=v}
 return result
