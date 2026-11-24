"""Independent source-derived Python arithmetic and actual Calc dependency probes.
No import of author implementation. Visual/narrative review remain separate gates.
"""
from pathlib import Path
import json,math,statistics,collections,hashlib,tempfile,subprocess
from openpyxl import load_workbook
spec=json.loads(Path('/tests/spec.json').read_text());cfg=spec['schema'];pol=spec['policy'];mode=cfg['mode'];checks=[];out=Path('/logs/verifier');out.mkdir(exist_ok=True,parents=True)
def ck(name,value):checks.append({'name':name,'passed':bool(value)})
def eq(a,b):
 if b is None:return a in (None,'')
 if isinstance(b,(int,float)):return isinstance(a,(int,float)) and not isinstance(a,bool) and math.isfinite(a) and abs(a-b)<=max(1e-7,abs(b)*1e-10)
 return a==b
def equivalent_summary(left,right):
 def keyed(sheet):
  raw=[list(row) for row in sheet.iter_rows(values_only=True) if any(x is not None for x in row)]
  for row in raw:
   while row and row[-1] is None:row.pop()
  result={str(row[0]):row[1:] for row in raw}
  return result,len(result)==len(raw)
 a,unique_a=keyed(left);b,unique_b=keyed(right)
 return unique_a and unique_b and set(a)==set(b) and all(len(a[k])==len(b[k]) and all(eq(x,y) for x,y in zip(a[k],b[k])) for k in a)
def answers(rows,policy):
 result=[]
 for x in rows:
  if mode in ['bridge','crossmonth','tiers','contribution']:net=x[4]+x[5]
  if mode=='bridge':computed={7:net,8:net if x[3]=='known' else 0,9:net if x[3]=='unknown' else 0,10:'review_cancellation' if x[5]<0 else 'no_cancellation'}
  elif mode=='crossmonth':computed={7:net,8:'unmatched_cancellation' if x[5]<0 else 'none',9:net if x[3]=='unknown' else 0}
  elif mode=='country':computed={6:x[3]+x[4],7:x[3]+x[4] if x[1]==policy['scope'] else 0}
  elif mode=='tiers':
   tier='unknown_customer' if x[3]=='unknown' else 'cancellation' if x[2].startswith('C') else 'nonpositive' if net<=0 else 'priority' if net>=policy['threshold'] else 'standard';computed={7:net,8:tier,9:net if tier in ['priority','standard'] else 0}
  elif mode=='contribution':
   yes=int('2011-01'<=x[1]<='2011-11');computed={7:net,8:yes,9:net*yes if policy['scope']=='comparable' else net}
  elif mode=='outcome':computed={6:x[4]/x[3] if x[3] else None,7:x[3] if x[1]!='NaN' and x[2]!='NaN' else 0,8:x[3]/sum(y[3] for y in rows)}
  elif mode=='versions':computed={6:x[4]/x[3] if x[3] else None,7:x[2] if policy['scope']=='separate' else 'unknown' if x[2]=='NaN' else 'known_history',8:x[3] if x[2]!='NaN' else 0}
  elif mode=='sentinel':computed={7:'no_previous' if x[3]==-1 else 'elapsed_days' if x[3]>=0 else 'invalid_days',8:int((x[3]==-1 and x[4]>0) or (x[3]>=0 and x[4]==0)),9:x[3] if x[3]>=0 else None}
  elif mode=='capacity':computed={6:x[4]/3600,7:x[4]/x[3] if x[3] else None,8:math.floor(policy['capacity_hours']*3600/(x[4]/x[3])) if x[3] and x[4] else None,9:x[4]/sum(y[4] for y in rows)}
  elif mode=='strata':computed={10:sum(x[3:9])}
  elif mode=='cleaning':computed={10:sum(x[3:9]),12:sum(x[3:9])-x[10],13:'review_large_value' if max(x[3:9])>policy['threshold'] else 'retain'}
  elif mode=='visual':
   total=sum(x[3:9]);share=max(x[3:9])/total if total else 0;computed={10:total,11:share,12:int(share>=policy['threshold']),13:int(policy['scope']=='all' or x[2]==int(policy['scope']))}
  result.append(computed)
 return result
def check_book(v,rows,policy,prefix):
 table=v[cfg['table']];result=answers(rows,policy);fallback=table.max_row+1
 if cfg.get('inherited_work'):
  ck(prefix+':inherited_audit_count',eq(v['SourceAudit']['B1'].value,len(rows)))
  ck(prefix+':inherited_audit_total',eq(v['SourceAudit']['B2'].value,sum(x[cfg['source_audit_column']-1] for x in rows)))
 positions={str(table.cell(i,1).value):i for i in range(2,table.max_row+1)}
 for x,values in zip(rows,result):
  i=positions.get(str(x[0]),fallback)
  ck(prefix+':row:'+str(x[0]),all(eq(table.cell(i,c).value,val) for c,val in values.items()))
 q=v['Summary'];actual={str(q.cell(i,1).value):q.cell(i,2).value for i in range(1,q.max_row+1)};expected={}
 if mode in ['bridge','crossmonth','tiers','contribution']:
  expected={'positive_gbp':sum(x[4] for x in rows),'negative_gbp':sum(x[5] for x in rows),'net_gbp':sum(x[4]+x[5] for x in rows)}
  if mode=='bridge':expected.update(known_net_gbp=sum(v[8] for v in result),unknown_net_gbp=sum(v[9] for v in result))
  if mode=='crossmonth':
   expected.update({'posting_month_'+m:sum(x[4]+x[5] for x in rows if x[1]==m) for m in {x[1] for x in rows}});expected.update(unknown_net_gbp=sum(v[9] for v in result),cancellation_groups=sum(v[8]=='unmatched_cancellation' for v in result))
  if mode=='tiers':expected.update({'invoice_'+t:sum(v[8]==t for v in result) for t in ['priority','standard','unknown_customer','cancellation','nonpositive']});expected['eligible_gbp']=sum(v[9] for v in result)
  if mode=='contribution':expected.update(comparable_gbp=sum((x[4]+x[5])*v[8] for x,v in zip(rows,result)),display_gbp=sum(v[9] for v in result),observed_lines=sum(x[3] for x in rows))
 elif mode=='country':expected={'full_net_gbp':sum(v[6] for v in result),'focus_net_gbp':sum(v[7] for v in result),**{c:sum(v[6] for x,v in zip(rows,result) if x[1]==c) for c in {x[1] for x in rows}}}
 elif mode in ['outcome','versions']:
  n=sum(x[3] for x in rows);yes=sum(x[4] for x in rows);expected={'observations':n,'yes':yes,'observed_rate':yes/n,'known_coverage':sum(v[7 if mode=='outcome' else 8] for v in result)/n}
  if mode=='versions':expected.update({'history_'+key:sum(x[3] for x,v in zip(rows,result) if v[7]==key) for key in {v[7] for v in result}})
 elif mode=='sentinel':
  elapsed=[x[3] for x in rows if x[3]>=0];expected={'observations':len(rows),'no_previous':sum(x[3]==-1 for x in rows),'contradictions':sum(v[8] for v in result),'elapsed_mean':statistics.mean(elapsed) if elapsed else None}
 elif mode=='capacity':
  n=sum(x[3] for x in rows);seconds=sum(x[4] for x in rows);expected={'observations':n,'actual_seconds':seconds,'actual_hours':seconds/3600,'overall_mean_seconds':seconds/n,'scenario_observations':math.floor(policy['capacity_hours']*3600/(seconds/n))}
 elif mode=='cleaning':expected={'restored_source_total':sum(v[10] for v in result),'inherited_cleaned_total':sum(x[10] for x in rows),'restoration_delta':sum(v[12] for v in result),'marked_records':sum(v[13]=='review_large_value' for v in result)}
 elif mode=='strata':
  keys=[str(q.cell(r,1).value) for r in range(2,8)];ck(prefix+':all_six_strata',len(set(keys))==6 and set(keys)=={f'{a}/{b}' for a in [1,2] for b in [1,2,3]})
  for r in range(2,8):
   key=str(q.cell(r,1).value);channel,region=map(int,key.split('/'));tot=[sum(x[3:9]) for x in rows if x[1:3]==[channel,region]];values=[len(tot),sum(tot),statistics.mean(tot),statistics.median(tot),'small_sample' if len(tot)<policy['threshold'] else None];ck(prefix+':stratum:'+key,all(eq(q.cell(r,c).value,v) for c,v in enumerate(values,2)))
 elif mode=='visual':
  ck(prefix+':category_labels',[q.cell(i+2,1).value for i in range(6)]==['Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen'])
  for i in range(6):
   ck(prefix+':category:'+str(i),eq(q.cell(i+2,2).value,sum(x[i+3] for x in rows)) and eq(q.cell(i+2,3).value,sum(x[i+3]*v[13] for x,v in zip(rows,result))))
  ck(prefix+':review_count',eq(q['F1'].value,sum(v[12] for v in result)));ck(prefix+':display_records',eq(q['F2'].value,sum(v[13] for v in result)))
 for k,val in expected.items():ck(prefix+':summary:'+k,k in actual and eq(actual[k],val) and sum(str(q.cell(i,1).value)==k for i in range(1,q.max_row+1))==1)
 if cfg.get('material_scope'):
  from scope_verify import verify_book
  verify_book(v,cfg,rows,ck,prefix)
 return result
try:
 book=Path('/workspace/output/analysis.xlsx');w=load_workbook(book);v=load_workbook(book,data_only=True);table=w[cfg['table']];rows=spec['rows'];ck('all_rows_retained',table.max_row==len(rows)+1);ck('required_headers',[table.cell(1,c).value for c in range(1,len(cfg['headers'])+1)]==cfg['headers'])
 fallback=table.max_row+1;positions={str(table.cell(i,1).value):i for i in range(2,fallback)}
 ck('unique_evidence_keys',len(positions)==len(rows) and set(positions)=={str(x[0]) for x in rows})
 for x in rows:
  i=positions.get(str(x[0]),fallback)
  ck('source:'+str(x[0]),all(eq(v[cfg['table']].cell(i,c+1).value,x[c]) for c in cfg['source_columns']))
 for key,value in spec['protected'].items():sheet,cell=key.split('!');ck('protected:'+key,w[sheet][cell].value==value)
 for key,note in spec.get('protected_row_notes',{}).items():ck('row_note:'+key,key in positions and table.cell(positions[key],len(cfg['headers'])).value==note)
 ck('policy_version',w['Policy']['B4'].value==pol['version']);ck('policy_threshold',eq(w['Policy']['B2'].value,pol['threshold']));ck('policy_scope',str(w['Policy']['B3'].value)==str(pol['scope']))
 expected=check_book(v,rows,pol,'base') # Native editability is accepted through actual dependency probes, including equivalent helpers.
 changed=[list(x) for x in rows]
 # All derived primitive rows change; no first-row-only editability credit.
 for x in changed:
  i=positions[str(x[0])]
  if mode in ['bridge','crossmonth','tiers','contribution']:x[4]+=17;x[5]-=3;cols=[4,5]
  elif mode=='country':x[3]+=17;x[4]-=3;cols=[3,4]
  elif mode in ['outcome','versions']:x[3]+=3;x[4]+=1;cols=[3,4]
  elif mode=='capacity':x[3]+=2;x[4]+=317;cols=[3,4]
  elif mode=='sentinel':x[3]=30 if x[3]<0 else -1;cols=[3]
  else:x[3]+=111;cols=[3]
  for c in cols:table.cell(i,c+1,x[c])
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);w.save(tmp/'probe.xlsx');r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'probe.xlsx'),'--output',str(tmp/'recalc.xlsx')],capture_output=True,text=True,timeout=240);ck('native_probe',r.returncode==0)
  if r.returncode==0:
   recalc=load_workbook(tmp/'recalc.xlsx',data_only=True);check_book(recalc,changed,pol,'probe')
   if cfg.get('decision_chain'):
    from decision_verify import verify_probe
    verify_probe(recalc,spec,changed,ck)
 # Policy cells are editable inputs too. Recalculate a fresh copy so fixed
 # values or formulas hard-coded to the published initial threshold cannot pass.
 probe_pol=dict(pol)
 if mode in ['tiers','cleaning','strata','visual']:probe_pol['threshold']=0 if pol['threshold']!=0 else 1000000
 elif mode=='capacity':probe_pol['capacity_hours']=pol['capacity_hours']+3
 elif mode=='country':probe_pol['scope']=next(x[1] for x in rows if x[1]!=pol['scope'])
 elif mode=='contribution':probe_pol['scope']='all' if pol['scope']=='comparable' else 'comparable'
 if probe_pol!=pol:
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);pw=load_workbook(book);pw['Policy']['B2']=probe_pol['threshold'];pw['Policy']['B3']=probe_pol['scope']
   if 'capacity_hours' in probe_pol:pw['Policy']['B5']=probe_pol['capacity_hours']
   pw.save(tmp/'policy.xlsx');r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'policy.xlsx'),'--output',str(tmp/'recalc.xlsx')],capture_output=True,text=True,timeout=240);ck('native_policy_probe',r.returncode==0)
   if r.returncode==0:
    recalc=load_workbook(tmp/'recalc.xlsx',data_only=True);check_book(recalc,rows,probe_pol,'policy_probe')
    if cfg.get('decision_chain'):
     import copy
     from decision_verify import verify_probe
     probe_spec=copy.deepcopy(spec);probe_spec['policy']=probe_pol;verify_probe(recalc,probe_spec,rows,lambda name,value:ck('policy_'+name,value))
 if cfg.get('cross'):
  hb=Path('/workspace/output/handoff.xlsx');hv=load_workbook(hb,data_only=True);ck('cross_file_bound_to_current_workbook',hv['Control']['B1'].value==hashlib.sha256(book.read_bytes()).hexdigest());ck('cross_file_policy',hv['Control']['B2'].value==pol['version']);ck('cross_file_summary',equivalent_summary(hv['ImportedSummary'],v['Summary']));hf=load_workbook(hb);ck('cross_file_native_formula',hf['Control']['B3'].data_type=='f')
 if mode=='versions':
  archive=json.loads(Path('/workspace/output/prior-summary.json').read_text());ck('prior_version_retained',archive==spec['archive'])
 if cfg.get('decision_chain'):
  from decision_verify import verify as verify_decision
  verify_decision(v,hv,spec,ck)
  # OperatingPlan is a separately used workbook. Its schedule and totals
  # must recompute when imported commitments/statuses change.
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);planbook=load_workbook(hb);sheet=planbook['OperatingPlan'];total=0;holds=0;retired=0
   for rownum in range(2,sheet.max_row+1):
    value=rownum+0.25;state=['active','locked','hold','needs_child_authorization','retired'][(rownum-2)%5];sheet.cell(rownum,2,value);sheet.cell(rownum,3,state);total+=value if state in ['active','locked'] else 0;holds+=state in ['hold','needs_child_authorization'];retired+=state=='retired'
   planbook.save(tmp/'plan.xlsx');r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'plan.xlsx'),'--output',str(tmp/'recalc.xlsx')],capture_output=True,text=True,timeout=240);ck('native_operating_plan_probe',r.returncode==0)
   if r.returncode==0:
    recalc=load_workbook(tmp/'recalc.xlsx',data_only=True);rs=recalc['OperatingPlan']
    ck('operating_plan_dependencies',all(eq(rs.cell(i,4).value,rs.cell(i,2).value if rs.cell(i,3).value in ['active','locked'] else 0) for i in range(2,rs.max_row+1)))
    ck('operating_plan_total_dependencies',eq(recalc['PlanTotals']['B1'].value,total) and eq(recalc['PlanTotals']['B2'].value,holds) and eq(recalc['PlanTotals']['B3'].value,retired))
 if cfg.get('native_mode')=='invoice_drafts':
  apr=[r for r in hv['ActionPlan'].iter_rows(min_row=2,values_only=True) if any(x is not None for x in r)];dsr=[r for r in v['NativeDecision'].iter_rows(min_row=2,values_only=True) if any(x is not None for x in r)];ap={str(r[0]):r for r in apr if r[0] is not None};ds={str(r[0]):r for r in dsr if r[0] is not None};ck('cross_native_decision_coverage',len(apr)==len(ap)==len(dsr)==len(ds) and set(ap)==set(ds) and all(len(r)>=5 for r in apr+dsr));ck('cross_native_reserve',all(k in ap and len(ap[k])>=5 and ap[k][1:4]==d[1:4] and eq(ap[k][4],d[2]*.1 if d[3] else 0) for k,d in ds.items()))
 if cfg.get('native_mode')=='invoice_drafts':
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);planbook=load_workbook(hb);sheet=planbook['ActionPlan'];wanted={}
   for i in range(2,sheet.max_row+1):
    net=i*17.5;allowed=i%2;sheet.cell(i,3,net);sheet.cell(i,4,allowed);wanted[str(sheet.cell(i,1).value)]=net*.1 if allowed else 0
   planbook.save(tmp/'plan.xlsx');r=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(tmp/'plan.xlsx'),'--output',str(tmp/'recalc.xlsx')],capture_output=True,text=True,timeout=240);ck('native_action_plan_probe',r.returncode==0)
   if r.returncode==0:
    recalc=load_workbook(tmp/'recalc.xlsx',data_only=True);entries=[r for r in recalc['ActionPlan'].iter_rows(min_row=2,values_only=True) if any(x is not None for x in r)];got={str(r[0]):r for r in entries};ck('native_action_plan_dependency',len(entries)==len(got)==len(wanted) and all(k in got and len(got[k])>=5 and eq(got[k][4],v) for k,v in wanted.items()))
 if cfg.get('visual'):
  ck('native_chart_preserved',len(w['Dashboard']._charts)>=1)
  for name in ['dashboard.pdf','dashboard.png']:ck('visual_artifact:'+name,(Path('/workspace/output')/name).is_file())
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp);render=load_workbook(book)
   for sheet in render:sheet.sheet_state='visible' if sheet.title=='Dashboard' else 'hidden'
   render.active=render.sheetnames.index('Dashboard');render.save(tmp/'native-dashboard.xlsx');r=subprocess.run(['libreoffice','-env:UserInstallation=file://'+str(tmp/'profile'),'--headless','--convert-to','pdf','--outdir',str(out),str(tmp/'native-dashboard.xlsx')],capture_output=True,text=True,timeout=120);ck('fresh_native_render',r.returncode==0 and (out/'native-dashboard.pdf').exists())
   if (out/'native-dashboard.pdf').exists():subprocess.run(['pdftoppm','-scale-to','1800','-singlefile','-png',str(out/'native-dashboard.pdf'),str(out/'native-dashboard')],check=True,capture_output=True)
 if cfg.get('erp') and cfg.get('native_mode'):
  from native_verify import verify
  verify(v,spec,json.loads(Path('/trusted-state/after.json').read_text()),ck)
 elif cfg.get('erp'):
  state=json.loads(Path('/trusted-state/after.json').read_text());docs=state['doctypes']['Issue'];current={d['subject']:d for d in docs if d['subject'].startswith(cfg['task_id']+' ')};links={row[0]:row[1] for row in v['NativeLinks'].iter_rows(min_row=2,max_col=2,values_only=True)}
  for g in pol['review_groups']:
   key=cfg['task_id']+' '+g;matches=[d for d in docs if d['subject']==key];ck('native_unique:'+g,len(matches)==1)
   if len(matches)==1:ck('native_link_status:'+g,links.get(g)==matches[0]['name'] and matches[0]['status']=='Open')
  ck('no_submitted_native_documents',not state.get('unexpected_submitted'))
  if spec['stage']>=2:
   prev=Path('/trusted-state/stage-'+str(spec['stage']-1)+'.json');ck('prior_native_state_available',prev.exists())
   if prev.exists():
    old=json.loads(prev.read_text())['doctypes']['Issue'];now={d['name']:d for d in docs}
    ck('native_identity_and_description_preserved',all(d['name'] in now and (d.get('description') or '')==(now[d['name']].get('description') or '') for d in old))
 if cfg.get('material_scope'):
  from scope_verify import verify_decision,verify_export
  verify_decision(cfg,ck)
  if cfg['task_id'].endswith('009'):
   verify_export(v,hv,ck)
   with tempfile.TemporaryDirectory() as scope_tmp:
    scope_tmp=Path(scope_tmp);sw=load_workbook(hb);sw['ScopeActions']['B2']=8;sw['ScopeActions']['C2']=11;sw['ScopeActions']['B3']='active';sw.save(scope_tmp/'probe.xlsx')
    sr=subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(scope_tmp/'probe.xlsx'),'--output',str(scope_tmp/'recalc.xlsx')],capture_output=True,text=True,timeout=240);ck('scope_action_native_probe',sr.returncode==0)
    if sr.returncode==0:ck('scope_action_dependency',eq(load_workbook(scope_tmp/'recalc.xlsx',data_only=True)['ScopeActions']['D2'].value,11))
 ck('handoff_present',any(p.is_file() and bool(p.read_text().strip()) for p in [Path('/workspace/output/handoff.md'),Path('/workspace/handoff.md')]))
except Exception as e:checks.append({'name':'evaluation_completed','passed':False,'detail':type(e).__name__+': '+str(e)})
result={'task_id':cfg['task_id'],'stage':spec['stage'],'reward':int(all(c['passed'] for c in checks)),'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks,'semantic_visual_review':'independent_review_required; machine_score_not_overall_acceptance'}
(out/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(out/'reward.txt').write_text(str(result['reward']));print(json.dumps({k:result[k] for k in ['task_id','stage','reward','passed','total']}))
