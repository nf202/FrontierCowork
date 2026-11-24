"""Non-author raw-source/Decimal/native-output audit. No author/scorer imports."""
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
from collections import defaultdict
import csv,io,json,hashlib,math
from openpyxl import load_workbook
R=Path('/Users/xfz/enisia/CoworkAgent');W=Path(__file__).resolve().parent;H=W.parent;T=R/'bench/business-real50-v2/construction/candidates/root022-concentration-ready-v1/CB-R2-022';S=R/'docs/materials/20261008-office-workflow-sources';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rep={'checks':0,'issues':[],'source_sha256':{},'stages':[]}
def ck(x,n):
 rep['checks']+=1
 if not x:rep['issues'].append(n)
def eq(a,b):
 if isinstance(b,(int,float,D)):
  try:return math.isfinite(float(a)) and abs(float(a)-float(b))<.000001
  except (TypeError,ValueError):return False
 return a==b
def fields(g,e,n):
 for k,v in e.items():ck(eq(g.get(k),v),n+':'+k)
def sheet(b,n,keys):
 s=b[n];head=[c.value for c in s[1]];rows=[dict(zip(head,r)) for r in s.iter_rows(min_row=2,values_only=True) if r[0] is not None];out={tuple(str(r[k]) for k in keys):r for r in rows};ck(len(rows)==len(out),'unique:'+n);return out
manifest=json.loads((S/'derived/rushmoor-v1/transform-manifest.json').read_text());raw={};supplier={};allids=set()
for ix,month in enumerate(['05','06','07'],1):
 p=S/f'raw/rushmoor-250-spend/RushmoorSpend250_2026-{month}.csv';rel=str(p.relative_to(S));ck(sha(p)==manifest['input_bindings'][rel],'raw_sha:'+month);rep['source_sha256'][rel]=sha(p)
 try:text=p.read_bytes().decode('utf-8-sig')
 except UnicodeDecodeError:text=p.read_bytes().decode('cp1252')
 rd=csv.DictReader(io.StringIO(text));rd.fieldnames;prev=rd.line_num
 for record,row in enumerate(rd,2):
  start,end=prev+1,rd.line_num;prev=end
  if not any((v or '').strip() for v in row.values()):continue
  row={k:v.strip() for k,v in row.items()};k=f'SRC-{ix:02}:{record}';raw[k]=(row,start,end,month);supplier[k]=row['Supplier ID'];allids.add(row['Supplier ID'])
alias={v:f'SUP-{i:04}' for i,v in enumerate(sorted(allids),1)}
p=T/'steps/stage-03/tests/spend.csv';ck(sha(p)==manifest['output_bindings']['spend_rows.csv'],'task_source_sha');rows=list(csv.DictReader(p.open()));data={r['source_id']+':'+r['source_record']:r for r in rows};ck(len(data)==len(rows)==len(raw)==1221,'source_count1221')
for k,r in data.items():
 q,start,end,month=raw[k];expected={'service_area':q['Service Area'],'cost_centre':q['Cost Centre'],'expense_type':q['Expense Type'],'payment_date_as_published':q['Payment Date'],'transaction_no_as_published':q['Transaction No.'],'amount_gbp':format(D(q['Amount'].removeprefix('£').replace(',','')),'.2f'),'capital_revenue_as_published':q['Capital\n\nRevenue'],'supplier_alias':alias[supplier[k]],'source_month':'2026-'+month,'source_line_start':str(start),'source_line_end':str(end),'publisher_supplier_name_status':'publisher_redacted' if q['Supplier Name'].casefold().startswith('redacted') else 'name_omitted_in_derivative'};fields(r,expected,'raw_projection:'+k)
ck(not {'Supplier Name','Supplier ID'}&set(rows[0]),'names_ids_omitted')
metadata=json.loads((S/'spending-over-250.raw.json').read_text());pkg=next(x for x in metadata['result']['results'] if x['name']=='rushmoor-250-spend');ck(pkg['license_id']=='uk-ogl','catalog_ogl');ck('Rushmoor Borough Council' in (T/'rights.md').read_text(),'task_attribution')
# Compute exact per-alias observations without using author/scorer modules.
from fractions import Fraction as F
aliases=sorted({r['supplier_alias'] for r in data.values()});months=sorted({r['source_month'] for r in data.values()});group=defaultdict(list)
for k,r in data.items():group[r['supplier_alias'],r['source_month']].append((k,F(r['amount_gbp'])))
common=[a for a in aliases if all(group[a,m] for m in months)];ck(len(aliases)==385 and len(common)==50,'385aliases50common')
positive=lambda a,m:sum(max(v,0) for k,v in group[a,m]);negative=lambda a,m:sum(min(v,0) for k,v in group[a,m]);full={m:sum(positive(a,m) for a in aliases) for m in months}
heads={'Panel':['alias','month','observed_rows','positive_gbp','negative_gbp','net_gbp','positive_share'],'Full':['month','observed_rows','observed_aliases','positive_gbp','negative_gbp','net_gbp','top1_share','top5_share','hhi'],'Membership':['alias','may_rows','june_rows','july_rows','common_observed','manual_excluded','review_note'],'Cohort':['month','member_aliases','observed_rows','positive_gbp','negative_gbp','net_gbp','full_positive_coverage','top1_share','top5_share','hhi'],'ShareBridge':['scope','alias','included','may_contribution_gbp','july_contribution_gbp','may_denominator_gbp','july_denominator_gbp','may_share','july_share','numerator_effect','denominator_effect','share_change','residual']};heads['Sensitivity']=heads['Cohort'];note='Human: exclude SUP-0114 only from the descriptive sensitivity cohort; retain Full, Cohort and the received stage4 reference.'
# Extend numeric comparison for exact rational reference.
old_eq=eq
def eq(a,b):return old_eq(a,float(b)) if isinstance(b,F) else old_eq(a,b)
rep['source_reference']={'rows':len(data),'aliases':len(aliases),'common_aliases':len(common),'monthly_positive':{m:float(v) for m,v in full.items()}}
col=json.loads((H/'native-v1/collection.json').read_text())
for rel,h in col['sha256'].items():ck(sha(H/'native-v1'/rel)==h,'download:'+rel)
rep['counterexamples']=[]
for a in aliases:
 a0,a1=positive(a,months[0]),positive(a,months[-1]);s0,s1=a0/full[months[0]],a1/full[months[-1]]
 if a1>a0 and s1<s0:rep['counterexamples'].append({'alias':a,'may_gbp':float(a0),'july_gbp':float(a1),'may_share':float(s0),'july_share':float(s1),'numerator_effect':float((a1-a0)/full[months[0]]),'denominator_effect':float(a1*(1/full[months[-1]]-1/full[months[0]])),'locators':[k for m in [months[0],months[-1]] for k,v in group[a,m]]})
for role in ['author','nop','reset']:
 root=next((H/'native-v1').glob(f'episodes/CB-R2-022-{role}/jobs/*/*/steps'))
 for stage in range(1,7):
  E=root/f'stage-{stage:02}';ck(int((E/'verifier/reward.txt').read_text())==(0 if role=='nop' else 1),'reward:'+role+str(stage))
  if stage<3 or role=='nop':continue
  O=E/'artifacts/workspace/output';V=E/'artifacts/trusted-state';base=json.loads((V/'stage-2.json').read_text())['output_sha256'];after=json.loads((V/'after.json').read_text());b=load_workbook(O/'concentration.xlsx',data_only=True);state=json.loads((O/'concentration_state.json').read_text());excluded={'SUP-0114'} if stage>=5 else set()
  src=sheet(b,'Source',['source_id','source_record']);ck(len(src)==1221,'source_population')
  for k,r in data.items():
   v=F(r['amount_gbp']);fields(src[r['source_id'],r['source_record']],r|{'amount_gbp':v,'positive_gbp':max(v,0),'negative_gbp':min(v,0),'net_gbp':v},'source:'+role+str(stage)+k)
  panel=sheet(b,'Panel',['alias','month']);ck(set(panel)=={(a,m) for a in aliases for m in months},'panel_population')
  for a in aliases:
   for m in months:
    values=group[a,m];p=positive(a,m);n=negative(a,m);fields(panel[a,m],{'observed_rows':len(values),'positive_gbp':p if values else None,'negative_gbp':n if values else None,'net_gbp':p+n if values else None,'positive_share':p/full[m] if values else None},'panel:'+a+m)
  scopes={'Full':aliases}
  if stage>=4:scopes['Cohort']=common
  if stage>=5:scopes['Sensitivity']=[a for a in common if a not in excluded]
  for sh,members in scopes.items():
   rows=sheet(b,sh,['month']);ck(set(rows)=={(m,) for m in months},'summarymonths:'+sh)
   for m in months:
    amounts=sorted([positive(a,m) for a in members],reverse=True);total=sum(amounts);neg=sum(negative(a,m) for a in members);reference={'observed_rows':sum(len(group[a,m]) for a in members),'positive_gbp':total,'negative_gbp':neg,'net_gbp':total+neg,'top1_share':amounts[0]/total,'top5_share':sum(amounts[:5])/total,'hhi':sum(v*v for v in amounts)/(total*total)}
    reference.update({'observed_aliases':sum(bool(group[a,m]) for a in members)} if sh=='Full' else {'member_aliases':len(members),'full_positive_coverage':total/full[m]});fields(rows[m,],reference,'summary:'+role+str(stage)+sh+m)
  if stage>=4:
   membership=sheet(b,'Membership',['alias']);ck(set(membership)=={(a,) for a in aliases},'membership_population')
   for a in aliases:fields(membership[a,],{'may_rows':len(group[a,months[0]]),'june_rows':len(group[a,months[1]]),'july_rows':len(group[a,months[2]]),'common_observed':int(a in common),'manual_excluded':int(a in excluded),'review_note':note if a in excluded else None},'membership:'+a)
  if stage>=5:ck(b['Review']['B2'].value==note,'human_note')
  if stage==6:
   bridge=sheet(b,'ShareBridge',['scope','alias']);ck(set(bridge)=={('full',a) for a in aliases}|{('sensitivity',a) for a in common},'bridge_population')
   for scope,members in [('full',aliases),('sensitivity',[a for a in common if a not in excluded])]:
    t0,t1=[sum(positive(a,m) for a in members) for m in [months[0],months[-1]]]
    for a in aliases if scope=='full' else common:
     a0,a1=[positive(a,m) if a in members else F(0) for m in [months[0],months[-1]]];reference={'included':int(a in members),'may_contribution_gbp':a0,'july_contribution_gbp':a1,'may_denominator_gbp':t0,'july_denominator_gbp':t1,'may_share':a0/t0,'july_share':a1/t1,'numerator_effect':(a1-a0)/t0,'denominator_effect':a1*(t0-t1)/(t0*t1),'share_change':a1/t1-a0/t0,'residual':0};fields(bridge[scope,a],reference,'bridge:'+scope+a)
   handoff=(O/'concentration_handoff.md').read_text();example=next(x for x in rep['counterexamples'] if x['alias']=='SUP-0004');ck('Counterexample SUP-0004' in handoff and all(k in handoff for k in example['locators']),'handoff_source_locators');ck(all(str(example[k]) in handoff for k in ['may_gbp','july_gbp']),'handoff_actual_amounts')
  fields(state,{'stage':stage,'source_rows':1221,'source_sha256':sha(T/f'steps/stage-{stage:02}/tests/spend.csv'),'aliases':aliases,'months':months,'baseline_files_sha256':base,'current_workbook_sha256':sha(O/'concentration.xlsx')},'state')
  if stage>=4:ck(state['common_aliases']==common,'state_common')
  if stage>=5:ck(state['manual_excluded']==sorted(excluded),'state_excluded')
  for rel,h in base.items():ck(sha(O/rel)==h,'base_immutable:'+role+str(stage)+rel)
  for st in range(3,stage+1):
   snap=after if st==stage else json.loads((V/f'stage-{st}.json').read_text())
   for n in ['concentration.xlsx','concentration.csv','concentration_state.json','concentration_handoff.md']:ck(sha(O/'concentration_archive'/f'stage-{st:02}'/n)==snap['output_sha256'][n],'archive:'+str(st)+n)
  # Export remains an exact keyed projection of native-recalculated values.
  export=list(csv.DictReader((O/'concentration.csv').open()));emap={(r['sheet'],r['key'],int(r['column'])):r['value'] for r in export};want={};ck(len(emap)==len(export),'export_unique')
  active=['Panel','Full']+(['Membership','Cohort'] if stage>=4 else [])+(['Sensitivity'] if stage>=5 else [])+(['ShareBridge'] if stage==6 else [])
  for sh in active:
   for row in b[sh].iter_rows(min_row=2,max_col=len(heads[sh]),values_only=True):
    key='|'.join(map(str,row[:2])) if sh in ['Panel','ShareBridge'] else str(row[0])
    for i,v in enumerate(row,1):
     if v is not None and v!='':want[sh,key,i]=v
  ck(set(emap)==set(want),'export_population')
  for k,v in want.items():ck(eq(emap.get(k),v),'export:'+str(k))
  rep['stages'].append({'role':role,'stage':stage,'handoff':(O/'concentration_handoff.md').read_text(),'preview_sha256':sha(O/'preview.png')})
rep.update(status='pass' if not rep['issues'] else 'needs_fix',scope='Original publisher projection, exact independent Fraction reference, native cached output, human flags/notes, original dashboard byte identity, CSV and archive continuity. Formula reactivity independently tested separately.');(W/'independent-source-native.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k not in ['stages','counterexamples','source_sha256']},indent=2))
