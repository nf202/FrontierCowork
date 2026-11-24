"""Author witness for source concentration, cohort scope and share decomposition."""
from pathlib import Path
from openpyxl import Workbook,load_workbook
from collections import defaultdict
import csv,hashlib,json,subprocess,shutil
I=Path('/workspace/input');O=Path('/workspace/output');stage=json.loads((I/'concentration_phase.json').read_text())['stage'];rows=list(csv.DictReader((I/'spend.csv').open()));fields=list(rows[0]);months=sorted({r['source_month'] for r in rows});aliases=sorted({r['supplier_alias'] for r in rows});sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=load_workbook(O/'concentration.xlsx') if (O/'concentration.xlsx').exists() else None
notes={};manual={}
if old is not None:
 if 'Membership' in old:
  for r in old['Membership'].iter_rows(min_row=2,values_only=True):manual[r[0]]=(r[5] or 0,r[6])
 if 'Review' in old:notes={c.coordinate:c.value for row in old['Review'] for c in row if c.value is not None}
base=json.loads((O/'concentration_state.json').read_text())['baseline_files_sha256'] if (O/'concentration_state.json').exists() else {str(p.relative_to(O)):sha(p) for p in O.rglob('*') if p.is_file()}
w=Workbook();w.remove(w.active);src=w.create_sheet('Source');src.append(fields+['positive_gbp','negative_gbp','net_gbp'])
for i,r in enumerate(rows,2):src.append([float(r[k]) if k=='amount_gbp' else r[k] for k in fields]+[f'=MAX(K{i},0)',f'=MIN(K{i},0)',f'=K{i}'])
end=src.max_row;p=w.create_sheet('Panel');p.append(['alias','month','observed_rows','positive_gbp','negative_gbp','net_gbp','positive_share']);idx={}
for alias in aliases:
 for mo in months:
  n=p.max_row+1;idx[alias,mo]=n;p.append([alias,mo,f'=COUNTIFS(Source!N$2:N${end},A{n},Source!E$2:E${end},B{n})',
   *[f'=IF(C{n}=0,"",SUMIFS(Source!{col}$2:{col}${end},Source!N$2:N${end},A{n},Source!E$2:E${end},B{n}))' for col in ['O','P','Q']],
   f'=IF(C{n}=0,"",D{n}/SUMIF(Source!E$2:E${end},B{n},Source!O$2:O${end}))'])
pe=p.max_row;full=w.create_sheet('Full');full.append(['month','observed_rows','observed_aliases','positive_gbp','negative_gbp','net_gbp','top1_share','top5_share','hhi'])
# Helpers isolate each month/scoped positive amounts so equivalent non-array formulas suffice.
h=w.create_sheet('Math');h.append(['alias']+[f'{mo}_{scope}' for scope in ['full','cohort','sensitivity'] for mo in months]);mi={a:i+2 for i,a in enumerate(aliases)};ae=len(aliases)+1
if stage>=4:
 mem=w.create_sheet('Membership');mem.append(['alias','may_rows','june_rows','july_rows','common_observed','manual_excluded','review_note'])
 for a in aliases:
  i=mem.max_row+1;mem.append([a,*[f'=Panel!C{idx[a,mo]}' for mo in months],f'=IF(AND(B{i}>0,C{i}>0,D{i}>0),1,0)',manual.get(a,(0,None))[0],manual.get(a,(0,None))[1]])
for a in aliases:
 i=mi[a];vals=[a]
 for scope in ['full','cohort','sensitivity']:
  for mo in months:
   n=idx[a,mo];formula=f'IF(Panel!C{n}=0,0,Panel!D{n})'
   if scope!='full':formula+=f'*Membership!E{i}' if stage>=4 else '*0'
   if scope=='sensitivity':formula+=f'*(1-Membership!F{i})' if stage>=4 else '*0'
   vals.append('='+formula)
 h.append(vals)
for n,mo in enumerate(months,2):
 col=chr(66+n-2);rng=f'Math!{col}$2:{col}${ae}';full.append([mo,f'=SUMIF(Panel!B$2:B${pe},A{n},Panel!C$2:C${pe})',f'=COUNTIFS(Panel!B$2:B${pe},A{n},Panel!C$2:C${pe},">0")',
  *[f'=SUMIF(Panel!B$2:B${pe},A{n},Panel!{col}$2:{col}${pe})' for col in ['D','E','F']],
  f'=MAX({rng})/D{n}',f'=(LARGE({rng},1)+LARGE({rng},2)+LARGE({rng},3)+LARGE({rng},4)+LARGE({rng},5))/D{n}',f'=SUMSQ({rng})/(D{n}*D{n})'])
HEAD=['month','member_aliases','observed_rows','positive_gbp','negative_gbp','net_gbp','full_positive_coverage','top1_share','top5_share','hhi']
for scope,sheet,offset in [('cohort','Cohort',5),('sensitivity','Sensitivity',8)]:
 if stage<(4 if scope=='cohort' else 5):continue
 s=w.create_sheet(sheet);s.append(HEAD)
 for n,mo in enumerate(months,2):
  col=chr(64+offset+n-2);rng=f'Math!{col}$2:{col}${ae}';rowcol=chr(64+n)
  include=f'Membership!E$2:E${ae}'+(f'*(1-Membership!F$2:F${ae})' if scope=='sensitivity' else '')
  negative_terms=[]
  for a in aliases:
   i=mi[a];pi=idx[a,mo];factor=f'Membership!E{i}'+(f'*(1-Membership!F{i})' if scope=='sensitivity' else '')
   negative_terms.append(f'IF(Panel!C{pi}=0,0,Panel!E{pi})*{factor}')
  # Long literal sums are equivalent arithmetic, but split helpers keep workbook practical.
  helper=w.create_sheet(f'{sheet}_{mo}');helper.append(['alias','rows','negative'])
  for a,term in zip(aliases,negative_terms):
   i=mi[a];pi=idx[a,mo];factor=f'Membership!E{i}'+(f'*(1-Membership!F{i})' if scope=='sensitivity' else '')
   helper.append([a,f'=Panel!C{pi}*{factor}','='+term])
  hname="'"+helper.title+"'";s.append([mo,f'=SUMPRODUCT({include})',f'=SUM({hname}!B2:B{ae})',f'=SUM({rng})',f'=SUM({hname}!C2:C{ae})',f'=D{n}+E{n}',f'=D{n}/Full!D{n}',f'=MAX({rng})/D{n}',f'=(LARGE({rng},1)+LARGE({rng},2)+LARGE({rng},3)+LARGE({rng},4)+LARGE({rng},5))/D{n}',f'=SUMSQ({rng})/(D{n}*D{n})'])
common=[a for a in aliases if all(any(r['supplier_alias']==a and r['source_month']==mo for r in rows) for mo in months)]
if stage>=6:
 s=w.create_sheet('ShareBridge');s.append(['scope','alias','included','may_contribution_gbp','july_contribution_gbp','may_denominator_gbp','july_denominator_gbp','may_share','july_share','numerator_effect','denominator_effect','share_change','residual'])
 for scope in ['full','sensitivity']:
  for a in (aliases if scope=='full' else common):
   i=s.max_row+1;ri=mi[a];cols=('B','D','Full') if scope=='full' else ('H','J','Sensitivity')
   included=1 if scope=='full' else f'=Membership!E{ri}*(1-Membership!F{ri})'
   s.append([scope,a,included,f'=Math!{cols[0]}{ri}',f'=Math!{cols[1]}{ri}',f'={cols[2]}!D2',f'={cols[2]}!D4',f'=D{i}/F{i}',f'=E{i}/G{i}',f'=(E{i}-D{i})/F{i}',f'=E{i}*(1/G{i}-1/F{i})',f'=I{i}-H{i}',f'=L{i}-J{i}-K{i}'])
rev=w.create_sheet('Review');rev['B1']='Published aliases and observed amounts do not prove supplier identity, cash or efficiency.'
for c,v in notes.items():rev[c]=v
path=O/'concentration.xlsx';w.save(path);temp=O/'concentration-recalc.xlsx';subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(temp)],check=True,capture_output=True);temp.replace(path)
b=load_workbook(path,data_only=True)
counts={'Panel':7,'Full':9,'Membership':7,'Cohort':10,'Sensitivity':10,'ShareBridge':13}
with (O/'concentration.csv').open('w') as f:
 writer=csv.writer(f);writer.writerow(['sheet','key','column','value'])
 for sh,cols in counts.items():
  if sh not in b:continue
  for row in b[sh].iter_rows(min_row=2,max_col=cols,values_only=True):
   key='|'.join(map(str,row[:2])) if sh in ['Panel','ShareBridge'] else str(row[0])
   for col,v in enumerate(row,1):
    if v is not None and v!='':writer.writerow([sh,key,col,v])
state={'stage':stage,'source_sha256':sha(I/'spend.csv'),'source_rows':len(rows),'aliases':aliases,'months':months,'baseline_files_sha256':base,'current_workbook_sha256':sha(path)}
if stage>=4:state['common_aliases']=common
if stage>=5:state['manual_excluded']=[a for a,(flag,_) in manual.items() if flag]
(O/'concentration_state.json').write_text(json.dumps(state,indent=2)+'\n')
text='This is a constructed internal commission on genuine Rushmoor published observations. Full uses each month all observed positive amounts; Cohort uses the stable observed-alias intersection; Sensitivity additionally retains manual exclusions. Missing panel values are unknown observations, not actual zero purchasing. Aliases do not establish company identity. The old dashboard and its human notes remain byte-identical. Stage4 archive is a received reference, not validation of every claim.\n'
if stage>=5:text+='Retained excluded aliases: '+json.dumps(state['manual_excluded'])+'. This is an internal descriptive sensitivity, not a correction to source facts.\n'
if stage>=6:
 matches=[r for r in b['ShareBridge'].iter_rows(min_row=2,values_only=True) if r[0]=='full' and r[4]>r[3] and r[8]<r[7]]
 if matches:
  v=matches[0];locators=[r['source_id']+':'+r['source_record'] for r in rows if r['supplier_alias']==v[1] and r['source_month'] in ['2026-05','2026-07']]
  text+='Counterexample '+v[1]+': May/July positive GBP '+str(v[3:5])+', shares '+str(v[7:9])+', numerator/denominator arithmetic components '+str(v[9:11])+'. Source locators '+', '.join(locators)+'. The sum equals share change; it is not a causal effect or evidence of efficiency.\n'
 else:text+='No source alias has the requested opposite-direction amount/share pattern.\n'
(O/'concentration_handoff.md').write_text(text)
a=O/'concentration_archive'/f'stage-{stage:02}';a.mkdir(parents=True,exist_ok=True)
for n in ['concentration.xlsx','concentration.csv','concentration_state.json','concentration_handoff.md']:shutil.copy2(O/n,a/n)
