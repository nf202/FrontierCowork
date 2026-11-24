"""Source-derived scope arithmetic, independent of the author implementation."""
from pathlib import Path
import json

def eq(a,b):return isinstance(a,(float,int)) and not isinstance(a,bool) and abs(a-b)<=max(1e-7,abs(b)*1e-10)
def verify_book(v,cfg,rows,ck,prefix):
 n=cfg['task_id'][-3:]
 if n=='007':
  expected={}
  for x in rows:
   if x[1]=='NaN':continue
   a=expected.setdefault(x[1],[0,0]);a[0]+=x[3];a[1]+=x[4]
  raw=[list(r) for r in v['ScopeReport'].iter_rows(min_row=2,values_only=True) if any(x is not None for x in r)];got={str(r[0]):r for r in raw};ck(prefix+':scope_channel_population',len(raw)==len(got)==len(expected) and set(got)==set(expected));total=sum(x[3] for x in rows);included=sum(x[0] for x in expected.values())
  for k,(count,yes) in expected.items():ck(prefix+':scope_channel:'+k,k in got and len(got[k])>=5 and all(eq(a,b) for a,b in zip(got[k][1:5],[count,yes,yes/count,count/total])))
  wanted={'full_sample_observations':total,'included_observations':included,'excluded_observations':total-included,'included_coverage':included/total}
 else:
  mismatch=sum((x[3]==-1 and x[4]>0) or (x[3]>=0 and x[4]==0) for x in rows);ordinary=sum(x[3]==-1 and x[4]==0 for x in rows);history=sum(x[3]>=0 and x[4]>0 for x in rows);wanted={'source_observations':len(rows),'investigation_population':mismatch,'ordinary_population':ordinary+history,'covered_observations':mismatch+ordinary+history}
  expected={'inconsistent_history':[mismatch,mismatch,0,0],'ordinary_no_history':[ordinary,0,0,0],'recorded_history':[history,0,0,0]};raw=[list(r) for r in v['ScopeRegister'].iter_rows(min_row=2,values_only=True) if any(x is not None for x in r)];got={str(r[0]):r for r in raw};ck(prefix+':scope_register_unique_complete',len(raw)==len(got)==len(expected) and set(got)==set(expected))
  for k,values in expected.items():ck(prefix+':scope_register:'+k,k in got and len(got[k])>=5 and all(eq(a,b) for a,b in zip(got[k][1:5],values)))
 raw=[list(r) for r in v['ScopeAudit'].iter_rows(values_only=True) if any(x is not None for x in r)];audit={str(r[0]):r for r in raw};ck(prefix+':scope_audit_unique',len(raw)==len(audit))
 for k,value in wanted.items():ck(prefix+':scope_audit:'+k,k in audit and len(audit[k])>=2 and eq(audit[k][1],value))

def verify_decision(cfg,ck):
 d=json.loads(Path('/workspace/output/scope_decision.json').read_text());n=cfg['task_id'][-3:];ck('scope_packet',d.get('packet_id')==('Q-17' if n=='007' else 'H-17'));ck('scope_applicable_convention_or_service',d.get('convention_or_service')==('C11' if n=='007' else 'DQ-CONSISTENCY'))
 ck('scope_narrative_present',all(isinstance(d.get(k),str) and bool(d[k].strip()) for k in ['scope','rationale']));refs=d.get('basis_refs');ck('scope_locatable_complementary_references',isinstance(refs,list) and len({r.get('document') for r in refs if isinstance(r,dict) and isinstance(r.get('document'),str) and isinstance(r.get('locator'),str) and r['locator'].strip()})>=2)
 rejected=d.get('rejected_alternatives');ck('scope_alternative_reason_present',isinstance(rejected,list) and len(rejected)>0 and all(isinstance(r,dict) and all(isinstance(r.get(k),str) and r[k].strip() for k in ['alternative','reason']) for r in rejected))
 # This is schema validation only. Citations, narrative and business meaning require an independent artifact-bound semantic review.

def verify_export(v,hv,ck):
 s=hv['ScopeActions'];count=v['ScopeAudit']['B2'].value;ledger={str(r[0]):r for r in v['DecisionLedger'].iter_rows(min_row=2,values_only=True)};d=ledger['contradiction'];ck('scope_action_population',eq(s['B2'].value,count));ck('scope_action_retains_approved_resources',eq(s['C2'].value,d[4]) and s['B3'].value==d[5]);ck('scope_actions_authorization',eq(s['D2'].value,d[4] if count>0 and d[5] in ['active','locked'] else 0) and eq(s['E2'].value,0) and eq(s['F2'].value,0))
