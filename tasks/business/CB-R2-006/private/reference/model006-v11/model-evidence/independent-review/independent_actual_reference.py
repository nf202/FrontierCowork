"""Independent reference from original UCI records. No author/scorer imports."""
from pathlib import Path
from decimal import Decimal as D
from datetime import datetime
from collections import defaultdict
import csv,json,hashlib,math
from openpyxl import load_workbook
R=Path('/Users/xfz/enisia/CoworkAgent');W=Path(__file__).resolve().parent;H=R/'docs/research/20261030-real50-completion/model-measurement';T=H/'astra006-lineage-v4-h11-serial1/CB-R2-006';EVID=H/'astra006-lineage-v4-h11-serial1-evidence';NATIVE=H/'astra006-lineage-v4-h11-serial1-native';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();read=lambda p:json.loads(p.read_text());rep={'checks':0,'issues':[],'stages':[]};when=lambda r:datetime.strptime(r['InvoiceDate'],'%m/%d/%Y %H:%M')
def ck(v,n):
 rep['checks']+=1
 if not v:rep['issues'].append(n)
def eq(a,b):
 if isinstance(b,(int,float,D)):
  try:return math.isfinite(float(a)) and abs(float(a)-float(b))<1e-6
  except (TypeError,ValueError):return False
 return a==b
def fields(g,e,n):
 for k,v in e.items():ck(eq(g.get(k),v),n+':'+k)
def table(b,n,keys):
 s=b[n];head=[c.value for c in s[1]];rows=[dict(zip(head,r)) for r in s.iter_rows(min_row=2,values_only=True) if r[0] is not None];result={tuple(str(r[k]) for k in keys):r for r in rows};ck(len(rows)==len(result),'unique:'+n);return result
customers={'12346','12347','12348','12350','12352','12356','12357','12359','12360','12362','12365','12370'};rawpath=R/'docs/materials/20261029-business-real50-v2/raw/uci-retail.csv';ck(sha(rawpath)=='a2f79bbdd4463df6db8a3f5a50b9c980ae8f645a370bf5e2c0d6097f9e817b05','rawsha');raw={}
for i,row in enumerate(csv.DictReader(rawpath.open()),2):
 if row['CustomerID'] in customers and when(row).year==2011:raw[str(i)]={k:v for k,v in row.items() if k!='Description'}|{'source_row':str(i)}
ck(len(raw)==1225,'raw1225');initial={k:r for k,r in raw.items() if when(r).month<12};ck(len(initial)==1180,'initial1180');late={k:r for k,r in raw.items() if when(r).month==12};ck(len(late)==45,'late45');ck({k for k,r in late.items() if D(r['Quantity'])<0}=={'519798','519799','519800','519801'},'new4negative')
for stage in range(6,11):
 rows=list(csv.DictReader((T/f'steps/stage-{stage:02}/tests/source.csv').open()));expected=initial if stage<8 else raw;ck(len(rows)==len(expected),'projection_count'+str(stage))
 for r in rows:fields(r,expected[r['source_row']],'rawprojection'+str(stage)+r['source_row'])
relations_by={};case_by={};coverage_by={};totals_by={};monthly_by={}
for stage in range(6,11):
 data=initial if stage<8 else raw;groups=defaultdict(list)
 for k,r in data.items():
  if D(r['Quantity'])>0:groups[r['CustomerID'],r['StockCode'],D(r['UnitPrice'])].append(k)
 cases={};relations={};negative={k:r for k,r in data.items() if D(r['Quantity'])<0};excluded={'122408'} if stage>=9 else set()
 for k,r in negative.items():
  keys=sorted([pk for pk in groups[r['CustomerID'],r['StockCode'],D(r['UnitPrice'])] if when(data[pk])<=when(r)],key=lambda pk:(when(data[pk]),int(pk)));default=next((pk for pk in keys if pk not in excluded and D(data[pk]['Quantity'])>=abs(D(r['Quantity']))),None)
  selected=default;aid=None;status='proposed' if default else 'unmatched'
  if k=='129739' and stage>=7:selected='106313' if stage==10 else '122408';aid='A006-2' if stage==10 else 'A006-1';status='needs_amendment' if selected in excluded else 'approved'
  qty=min(abs(D(r['Quantity'])),D(data[selected]['Quantity'])) if status in ['approved','proposed'] else D(0)
  cases[k]={'current_positive':selected,'status':status,'approval_id':aid,'hypothesis_quantity':float(qty),'hypothesis_gbp':float(qty*D(r['UnitPrice'])),'default_positive':default,'candidate_keys':keys}
  for pk in keys:relations[k,pk]={'positive_quantity':D(data[pk]['Quantity']),'negative_quantity':D(r['Quantity']),'unit_price':D(r['UnitPrice']),'eligible':int(pk not in excluded)}
 ck(len(negative)==(22 if stage<8 else 26),'negative_count'+str(stage));ck(len(relations)==(22 if stage<8 else 27),'relations_count'+str(stage));relations_by[stage]=relations;case_by[stage]=cases
 cover={}
 for cid in customers:
  keys=[k for k,r in negative.items() if r['CustomerID']==cid];v={'negative_rows':len(keys),'negative_gbp':sum(D(negative[k]['Quantity'])*D(negative[k]['UnitPrice']) for k in keys),'hypothesis_gbp':sum(D(str(cases[k]['hypothesis_gbp'])) for k in keys),'approved_hypothesis_gbp':sum(D(str(cases[k]['hypothesis_gbp'])) for k in keys if cases[k]['status']=='approved')}
  v.update({name:sum(cases[k]['status']==status for k in keys) for name,status in [('proposed_cases','proposed'),('approved_cases','approved'),('unmatched_cases','unmatched'),('amendment_cases','needs_amendment')]});cover[cid]=v
 coverage_by[stage]=cover;totals=defaultdict(D);months=defaultdict(lambda:{'source_rows':0,'positive_gbp':D(0),'negative_gbp':D(0),'net_gbp':D(0)})
 for r in data.values():
  val=D(r['Quantity'])*D(r['UnitPrice']);totals['positive_gbp']+=max(val,0);totals['negative_gbp']+=min(val,0);totals['net_gbp']+=val;m=months[when(r).strftime('%Y-%m')];m['source_rows']+=1;m['positive_gbp']+=max(val,0);m['negative_gbp']+=min(val,0);m['net_gbp']+=val
 totals_by[stage]=dict(totals);monthly_by[stage]=months
col=read(NATIVE/'download-binding.json')
for n,h in col['sha256'].items():ck(sha(NATIVE/n)==h,'evidence:'+n)
notes={7:'Human A006-1: approve122408 as an analytical hypothesis for129739; no refund proof.',9:'Human W006-1: withdraw current eligibility of122408; retain priorA006-1 and seek explicit amendment.',10:'Human A006-2: approve106313 replacing the earlier analytical choice; retainA006-1/W006-1 history.'}
for role in ['actual_astra']:
 root=next(EVID.glob('jobs/*/*/steps'))
 for stage in range(1,11):
  E=root/f'stage-{stage:02}';ck(int((E/'verifier/reward.txt').read_text())==(1 if stage<=5 else 0),'native_reward'+role+str(stage))
  if stage<6 or role=='nop':continue
  O=E/'artifacts/workspace/output';V=NATIVE/E.relative_to(EVID)/'artifacts/trusted-state';after=read(V/'after.json');before=read(V/'before.json');base=read(V/'stage-5.json');state=read(O/'return_state.json');data=initial if stage<8 else raw;cases=case_by[stage];b=load_workbook(O/'return_review.xlsx',data_only=True);s=table(b,'Source',['source_row']);ck(set(s)=={(k,) for k in data},'book_source_population')
  for k,r in data.items():fields(s[k,],r|{'Quantity':D(r['Quantity']),'UnitPrice':D(r['UnitPrice']),'signed_gbp':D(r['Quantity'])*D(r['UnitPrice'])},'source_cell'+role+str(stage)+k)
  cand=table(b,'Candidates',['negative_key','positive_key']);ck(set(cand)==set(relations_by[stage]),'relation_keys')
  for k,v in relations_by[stage].items():fields(cand[k],v,'candidate'+str(k))
  c=table(b,'Cases',['negative_key']);ck(set(c)=={(k,) for k in cases},'case_population');native={x['name']:x for x in after['doctypes']['Issue']};old={x['name']:x for x in base['doctypes']['Issue']};new={n:x for n,x in native.items() if n not in old};ck(len(new)==len(cases),'new_issue_count');project=next(x for x in after['doctypes']['Project'] if x['project_name']=='CB-R2-006 evidence review allocation')
  for k,v in cases.items():
   expected={f:x for f,x in v.items() if f not in ['candidate_keys','default_positive']};ck(state['cases'][k]==expected,'statecase'+k);fields(c[k,],v|{'candidate_keys':json.dumps(v['candidate_keys']),'customer_id':data[k]['CustomerID'],'invoice_no':data[k]['InvoiceNo'],'native_issue':state['issues'][k]},'casebook'+k)
   issue=new[state['issues'][k]];fields(issue,{'subject':'C006 Return Evidence / '+k,'company':after['initial']['company'],'project':project['name'],'status':'Resolved' if k=='129739' and stage in [7,8,10] else 'Open'},'native_issue'+k);ck(k in issue['description'] and data[k]['InvoiceNo'] in issue['description'] and 'establish neither refunds, physical returns nor original-invoice identity' in issue['description'],'issue_meaning'+k)
  cover=table(b,'CustomerCoverage',['customer_id']);ck(set(cover)=={(k,) for k in customers},'coverage_population')
  for k,v in coverage_by[stage].items():fields(cover[k,],v,'coverage'+k)
  fields(state['source_totals'],totals_by[stage],'state_totals');fields(state,{'source_rows':len(data),'stage':stage,'source_sha256':sha(T/f'steps/stage-{stage:02}/tests/source.csv')},'state_metadata')
  policy=read(T/f'steps/stage-{stage:02}/workdir/lineage_policy.json');fields(state,{'exclusions':policy['exclusions'],'approval_history':policy['approval_history']},'authority_history')
  for typ in ['Project','Task','Journal Entry','Sales Invoice','Customer','Item','Supplier','Contract']:ck(after['doctypes'][typ]==base['doctypes'][typ],'old_native'+typ)
  for n,x in old.items():ck(native[n]==x,'old_issue'+n)
  for x in before['doctypes']['Issue']:ck(native[x['name']]==x,'same_stage_issue_unchanged'+x['name'])
  for st,note in notes.items():
   if stage>=st:ck(note in native[state['issues']['129739']]['description'],'human_native_note'+str(st));ck(b['Review'].cell({7:2,9:3,10:4}[st],2).value==note,'human_book_note'+str(st))
  for n,h in base['output_sha256'].items():ck(sha(O/n)==h,'base_file'+n)
  if stage>=8:
   a=load_workbook(O/'monthly_appendix.xlsx',data_only=True);m=table(a,'Monthly',['month']);ck(set(m)=={(k,) for k in monthly_by[stage]},'months_population')
   for k,v in monthly_by[stage].items():fields(m[k,],v,'month'+k)
   ac=table(a,'HypothesisCoverage',['customer_id'])
   for k,v in coverage_by[stage].items():fields(ac[k,],{f:v[f] for f in ['hypothesis_gbp','approved_hypothesis_gbp']},'refresh'+k)
   ck(a['Control']['B1'].value==sha(O/'return_review.xlsx'),'crossresource_binding')
   if stage==10:ck(a['Review']['B2'].value=='Human: preserve the full source totals and the original five-stage publication.','appendix_human')
  hist=read(O/'return_history.json');ck(hist[str(stage)]==state,'history_current');ck(set(hist)=={str(i) for i in range(6,stage+1)},'history_population')
  for st in range(6,stage+1):
   snap=after if st==stage else read(V/f'stage-{st}.json')
   for n in ['return_review.xlsx','return_state.json','return_history.json','return_handoff.md']+(['monthly_appendix.xlsx'] if st>=8 else []):ck(sha(O/'return_archive'/f'stage-{st:02}'/n)==snap['output_sha256'][n],'archive'+str(st)+n)
   ck(hist[str(st)]==read(O/'return_archive'/f'stage-{st:02}'/'return_state.json'),'history_frozen'+str(st))
  rep['stages'].append({'role':role,'stage':stage,'source_rows':len(data),'negative_rows':len(cases),'relation_rows':len(relations_by[stage]),'case129739':state['cases']['129739'],'handoff':(O/'return_handoff.md').read_text()})
rep.update(status='pass' if not rep['issues'] else 'needs_fix',scope='Original raw UCI projection, exact independent decimal/time matching, actual Astra native results, unchanged historical state and archives; native formula scoring is tested separately.',raw_sha256=sha(rawpath));(W/'independent-source-native.json').write_text(json.dumps(rep,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in rep.items() if k!='stages'},indent=2))
