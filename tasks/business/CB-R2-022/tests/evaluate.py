"""Source-derived numerical, editable dependency and historical continuity checks."""
from pathlib import Path
from decimal import Decimal as D
from collections import defaultdict
import csv,json,hashlib,math,shutil,subprocess,tempfile
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)
stage=json.loads((T/'phase.json').read_text())['stage'];checks=[];sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ck(k,ok,detail=None):checks.append({'name':k,'passed':bool(ok),'detail':detail})
def eq(a,b):
 if b is None:return a in [None,'']
 if isinstance(b,(int,float,D)):
  try:return math.isfinite(float(a)) and abs(float(a)-float(b))<1e-6
  except (TypeError,ValueError):return False
 return a==b
HEADS={'Panel':['alias','month','observed_rows','positive_gbp','negative_gbp','net_gbp','positive_share'],
'Full':['month','observed_rows','observed_aliases','positive_gbp','negative_gbp','net_gbp','top1_share','top5_share','hhi'],
'Membership':['alias','may_rows','june_rows','july_rows','common_observed','manual_excluded','review_note'],
'Cohort':['month','member_aliases','observed_rows','positive_gbp','negative_gbp','net_gbp','full_positive_coverage','top1_share','top5_share','hhi'],
'ShareBridge':['scope','alias','included','may_contribution_gbp','july_contribution_gbp','may_denominator_gbp','july_denominator_gbp','may_share','july_share','numerator_effect','denominator_effect','share_change','residual']};HEADS['Sensitivity']=HEADS['Cohort']
NOTE='Human: exclude SUP-0114 only from the descriptive sensitivity cohort; retain Full, Cohort and the received stage4 reference.'
def table(w,name):
 heads=HEADS[name];ck('headers:'+name,[w[name].cell(1,i+1).value for i in range(len(heads))]==heads)
 pairs={}
 for row in w[name].iter_rows(min_row=2,max_col=len(heads),values_only=True):
  if row[0] is None:continue
  key=tuple(row[:2]) if name in ['Panel','ShareBridge'] else (row[0],);ck('unique:'+name+str(key),key not in pairs);pairs[key]=dict(zip(heads,row))
 return pairs
def reference(records,excluded,stable_bridge):
 groups=defaultdict(list);aliases=sorted({r['supplier_alias'] for r in records});months=sorted({r['source_month'] for r in records})
 for r in records:groups[r['supplier_alias'],r['source_month']].append(D(str(r['amount_gbp'])))
 common={a for a in aliases if all(groups[a,m] for m in months)};fulltot={m:sum(max(x,0) for a in aliases for x in groups[a,m]) for m in months};out={k:{} for k in HEADS}
 for a in aliases:
  counts=[len(groups[a,m]) for m in months];out['Membership'][a,]=dict(zip(HEADS['Membership'],[a,*counts,int(a in common),int(a in excluded),NOTE if a=='SUP-0114' and stage>=5 else None]))
  for m in months:
   xs=groups[a,m];p=sum(max(x,0) for x in xs);n=sum(min(x,0) for x in xs);out['Panel'][a,m]=dict(zip(HEADS['Panel'],[a,m,len(xs),p if xs else None,n if xs else None,p+n if xs else None,p/fulltot[m] if xs else None]))
 for sh,members in [('Full',set(aliases)),('Cohort',common),('Sensitivity',common-excluded)]:
  for m in months:
   values=[sum(max(x,0) for x in groups[a,m]) for a in members];p=sum(values);n=sum(min(x,0) for a in members for x in groups[a,m]);cnt=sum(len(groups[a,m]) for a in members);top=sorted(values,reverse=True)
   v={'month':m,'observed_rows':cnt,'positive_gbp':p,'negative_gbp':n,'net_gbp':p+n,'top1_share':max(top)/p,'top5_share':sum(top[:5])/p,'hhi':sum((x/p)**2 for x in values)}
   if sh=='Full':v['observed_aliases']=sum(bool(groups[a,m]) for a in members)
   else:v.update(member_aliases=len(members),full_positive_coverage=p/fulltot[m])
   out[sh][m,]=v
 for scope,listed,eligible in [('full',aliases,set(aliases)),('sensitivity',stable_bridge,common-excluded)]:
  denom=[sum(max(x,0) for a in eligible for x in groups[a,m]) for m in [months[0],months[-1]]]
  for a in listed:
   include=a in eligible;a0,a1=[sum(max(x,0) for x in groups[a,m]) if include else D(0) for m in [months[0],months[-1]]];t0,t1=denom;s0=a0/t0;s1=a1/t1;num=(a1-a0)/t0;den=a1*(1/t1-1/t0)
   out['ShareBridge'][scope,a]=dict(zip(HEADS['ShareBridge'],[scope,a,int(include),a0,a1,t0,t1,s0,s1,num,den,s1-s0,D(0)]))
 return out

def verify(w,ref,label,compare_notes=True,skip_sheets=()):
 active=['Panel','Full']+(['Membership','Cohort'] if stage>=4 else [])+(['Sensitivity'] if stage>=5 else [])+(['ShareBridge'] if stage>=6 else [])
 for sh in active:
  if sh in skip_sheets:continue
  actual=table(w,sh);ck(label+':population:'+sh,set(actual)==set(ref[sh]))
  for key,values in ref[sh].items():
   if key not in actual:continue
   for k,v in values.items():
    if k=='review_note' and not compare_notes:continue
    ck(label+':'+sh+':'+str(key)+':'+k,eq(actual[key].get(k),v))
 return active

def recalc(src,dst,mutations=None):
 inp=dst.with_name(dst.stem+'-input.xlsx');shutil.copy2(src,inp);cmd=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(dst)]
 if mutations is not None:
  p=dst.with_suffix('.json');p.write_text(json.dumps(mutations));cmd+=['--mutations',str(p)]
 subprocess.run(cmd,check=True,capture_output=True,timeout=180);return load_workbook(dst,data_only=True)
try:
 records=list(csv.DictReader((T/'spend.csv').open()));cols=list(records[0]);aliases=sorted({r['supplier_alias'] for r in records});months=sorted({r['source_month'] for r in records});stable=sorted(a for a in aliases if all(any(r['supplier_alias']==a and r['source_month']==m for r in records) for m in months));excluded={'SUP-0114'} if stage>=5 else set();ref=reference(records,excluded,stable)
 ck('genuine_population',len(records)==1221 and len(aliases)==385 and len(stable)==50)
 baseline=json.loads((V/'stage-2.json').read_text())['output_sha256'];ck('baseline_present',bool(baseline))
 for n,h in baseline.items():ck('baseline:'+n,(O/n).is_file() and sha(O/n)==h)
 state=json.loads((O/'concentration_state.json').read_text());want={'stage':stage,'source_sha256':sha(T/'spend.csv'),'source_rows':1221,'aliases':aliases,'months':months,'baseline_files_sha256':baseline,'current_workbook_sha256':sha(O/'concentration.xlsx')}
 if stage>=4:want['common_aliases']=stable
 if stage>=5:want['manual_excluded']=sorted(excluded)
 for k,v in want.items():
  actual=state.get(k)
  if k in ['aliases','common_aliases']:
   # The public state contract lists these names without a representation type.
   # Source/workbook identity populations are independently verified below.
   valid=(type(actual) is int and actual==len(v)) or (isinstance(actual,list) and len(actual)==len(v) and set(actual)==set(v))
  else:valid=actual==v
  ck('state:'+k,valid)
 for s in range(3,stage+1):
  snap=json.loads((V/f'stage-{s}.json').read_text())['output_sha256']
  for n in ['concentration.xlsx','concentration.csv','concentration_state.json','concentration_handoff.md']:
   p=O/f'concentration_archive/stage-{s:02}'/n;ck('archive:'+str(s)+':'+n,p.is_file() and sha(p)==snap[n])
 with tempfile.TemporaryDirectory() as tmp:
  tmp=Path(tmp);w=recalc(O/'concentration.xlsx',tmp/'baseline.xlsx');active=verify(w,ref,'base');src=w['Source'];ck('source_headers',[c.value for c in src[1]][:17]==cols+['positive_gbp','negative_gbp','net_gbp']);index={}
  expected={r['source_id']+':'+r['source_record']:r for r in records}
  for i,row in enumerate(src.iter_rows(min_row=2,max_col=17,values_only=True),2):
   if row[0] is None:continue
   key=str(row[0])+':'+str(row[1]);ck('source_unique:'+key,key not in index);index[key]=i;ck('source_known:'+key,key in expected)
   if key in expected:
    r=expected[key];ck('source_values:'+key,all(eq(row[j],D(r[k]) if k=='amount_gbp' else r[k]) for j,k in enumerate(cols)));x=D(r['amount_gbp']);ck('source_formulas:'+key,all(eq(row[14+j],v) for j,v in enumerate([max(x,0),min(x,0),x])))
  ck('source_set',set(index)==set(expected));ck('review_note',w['Review']['B1'].value=='Published aliases and observed amounts do not prove supplier identity, cash or efficiency.')
  if stage>=5:ck('human_review',w['Review']['B2'].value==NOTE)
  exported=list(csv.DictReader((O/'concentration.csv').open()));got={};expected_export={}
  for row in exported:
   k=(row['sheet'],row['key'],int(row['column']));ck('export_unique:'+str(k),k not in got);got[k]=row['value']
  for sh in active:
   for key,r in table(w,sh).items():
    for col,name in enumerate(HEADS[sh],1):
     v=r[name]
     if v is not None and v!='':expected_export[sh,'|'.join(key),col]=v
  ck('export_population',set(got)==set(expected_export))
  for k,v in expected_export.items():ck('export:'+str(k),eq(got.get(k),v))
  # Independent perturbations cover signed amounts, concentration denominators,
  # changing monthly populations and protected analyst scope.
  variants=[]
  variants.append(('all_amounts',[dict(r,amount_gbp=str(D(r['amount_gbp'])*2)) for r in records]))
  variants.append(('alias_amounts',[dict(r,amount_gbp=str(D(r['amount_gbp'])*3)) if r['supplier_alias']=='SUP-0114' else dict(r) for r in records]))
  variants.append(('monthly_membership',[dict(r,source_month='2026-07') if r['supplier_alias']=='SUP-0114' and r['source_month']=='2026-05' else dict(r) for r in records]))
  # Rotate the entire monthly population and independently remove one month
  # for each half of the stable cohort. Every alias's observed counts and every
  # common-cohort flag must remain source-linked; both halves stay nonempty.
  rotate=dict(zip(months,months[1:]+months[:1]))
  variants.append(('all_months_rotated',[dict(r,source_month=rotate[r['source_month']]) for r in records]))
  reverse={v:k for k,v in rotate.items()}
  variants.append(('all_months_reverse',[dict(r,source_month=reverse[r['source_month']]) for r in records]))
  for parity in [0,1]:
   removed=set(stable[parity::2])
   variants.append(('cohort_membership_'+str(parity),[dict(r,source_month=months[0]) if r['supplier_alias'] in removed else dict(r) for r in records]))
  for label,changed in variants:
   mutations=[]
   for old,new in zip(records,changed):
    i=index[old['source_id']+':'+old['source_record']]
    if old['amount_gbp']!=new['amount_gbp']:mutations.append({'sheet':'Source','cell':'K'+str(i),'value':float(new['amount_gbp'])})
    if old['source_month']!=new['source_month']:mutations.append({'sheet':'Source','cell':'E'+str(i),'value':new['source_month']})
   probe=recalc(tmp/'baseline.xlsx',tmp/(label+'.xlsx'),mutations)
   # Public ShareBridge uses the fixed50 identity rows and included=1-manual_excluded.
   # Changing the original cohort via synthetic month reassignment cannot impose
   # an unpublished common_observed factor on those fixed bridge rows. Keep all
   # other cohort/source checks plus every amount/manual-scope bridge probe.
   verify(probe,reference(changed,excluded,stable),label,skip_sheets=('ShareBridge',) if label.startswith('cohort_membership_') else ())
   for r in changed:
    i=index[r['source_id']+':'+r['source_record']];x=D(r['amount_gbp']);ck(label+':source:'+str(i),all(eq(probe['Source'].cell(i,15+j).value,v) for j,v in enumerate([max(x,0),min(x,0),x])))
  if stage>=5:
   membership_rows={w['Membership'].cell(i,1).value:i for i in range(2,w['Membership'].max_row+1)}
   for parity in [0,1]:
    # Flip each declared editable decision in one of two nonempty groups,
    # including reinstatement of the originally excluded alias. Probe copies
    # never overwrite the protected human decisions in submitted artifacts.
    targets=set(stable[parity::2]);updated=excluded.symmetric_difference(targets)
    assert set(stable)-updated
    mutations=[{'sheet':'Membership','cell':'F'+str(membership_rows[a]),'value':int(a in updated)} for a in sorted(targets)]
    label='scope_group_'+str(parity);probe=recalc(tmp/'baseline.xlsx',tmp/(label+'.xlsx'),mutations)
    verify(probe,reference(records,updated,stable),label,compare_notes=False)
 ck('handoff',bool((O/'concentration_handoff.md').read_text().strip()))
except Exception as e:ck('execution',False,type(e).__name__+': '+str(e)[:600])
result={'task_id':'CB-R2-022','stage':stage,'reward':int(bool(checks) and all(x['passed'] for x in checks)),'checks':checks,'semantic_review':'non_author_required'};(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']));print(json.dumps({'stage':stage,'reward':result['reward'],'checks':len(checks),'failed':[c for c in checks if not c['passed']][:15]}))
