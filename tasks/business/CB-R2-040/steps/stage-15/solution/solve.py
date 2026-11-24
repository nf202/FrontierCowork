"""Author reference: source-driven historical stress costing, no new native writes."""
from pathlib import Path
import csv, hashlib, json, math, shutil, subprocess
from openpyxl import Workbook, load_workbook

I=Path('/workspace/input');O=Path('/workspace/output')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text())
def dump(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
finance=read(I/'history_finance.json');stage=finance['stage']
baseline=O/'history_budget_baseline.json'
if stage==15:
 assert not baseline.exists()
 dump(baseline,{str(p.relative_to(O)):sha(p) for p in sorted(O.rglob('*')) if p.is_file()})
rates_book=load_workbook(I/'history_rates.xlsx',data_only=True)
rates={r[0]:r[1] for r in rates_book['Rates'].iter_rows(min_row=2,values_only=True)}
rates.update(shortfall_penalty=finance['shortfall_penalty'],budget_cap=finance['budget_cap'])
files=sorted((I/'history-quarters').glob('*.csv'));rows=[]
for p in files:rows.extend(csv.DictReader(p.open()))
headers=list(rows[0]);assert len(headers)==14
old=load_workbook(O/'history_budget.xlsx') if (O/'history_budget.xlsx').exists() else None
w=Workbook();w.remove(w.active)
for name,head in {
 'Observations':headers+['salmonella_flag'],
 'Quarters':['source_file','period_start','observations','salmonella_mentions','screening_hours','planning_units'],
 'Rates':['setting','value'],
 'Packages':['package','fee','cover_units','renewal_feasible'],
 'Stress':['source_file','package','planning_units','uncovered_units','scenario_fee'],
 'Summary':['package','mean_fee','tail_mean_fee','within_budget','renewal_feasible','eligible']}.items():w.create_sheet(name).append(head)
for n,row in enumerate(rows,2):w['Observations'].append(list(row.values())+[f'=IF(ISNUMBER(SEARCH("salmonella",E{n})),1,0)'])
for key in ['base_hours','extra_hours','unit_hours','shortfall_penalty','budget_cap']:w['Rates'].append([key,rates[key]])
for n,p in enumerate(files,2):
 rr=[r for r in rows if r['source_file']==p.name]
 w['Quarters'].append([p.name,rr[0]['filename_period_start'],f'=COUNTIF(Observations!A$2:A$1000,A{n})',f'=SUMIF(Observations!A$2:A$1000,A{n},Observations!O$2:O$1000)',f'=C{n}*Rates!B$2+D{n}*Rates!B$3',f'=ROUNDUP(E{n}/Rates!B$4,0)'])
spec=read(I/'contingency.json');renewal=read(O/'contingency.json')['renewal'];packages=sorted(spec['packages'])
for name in packages:
 item=spec['packages'][name];w['Packages'].append([name,item['price'],len(set(item['extra_w_slots'])),int(renewal[name]['feasible'])])
for p in files:
 for package in packages:
  n=w['Stress'].max_row+1
  w['Stress'].append([p.name,package,f'=INDEX(Quarters!F$2:F$100,MATCH(A{n},Quarters!A$2:A$100,0))',f'=MAX(0,C{n}-INDEX(Packages!C$2:C$4,MATCH(B{n},Packages!A$2:A$4,0)))',f'=INDEX(Packages!B$2:B$4,MATCH(B{n},Packages!A$2:A$4,0))+D{n}*Rates!B$5'])
for n,name in enumerate(packages,2):
 stress_rows=[i for i in range(2,w['Stress'].max_row+1) if w['Stress'].cell(i,2).value==name]
 helper=w.create_sheet('Tail_'+str(n));helper.append(['scenario_fee'])
 for index in stress_rows:helper.append([f'=Stress!E{index}'])
 tail='+'.join(f'LARGE(\'Tail_{n}\'!A$2:A$17,{i})' for i in range(1,5))
 w['Summary'].append([name,f'=AVERAGEIF(Stress!B$2:B$49,A{n},Stress!E$2:E$49)',f'=({tail})/4',f'=IF(C{n}<=Rates!B$6,1,0)',f'=INDEX(Packages!D$2:D$4,MATCH(A{n},Packages!A$2:A$4,0))',f'=IF(AND(D{n}=1,E{n}=1),1,0)'])
review=w.create_sheet('Review');review['B1']=rates_book['Review']['B1'].value
if old and old['Review']['B2'].value is not None:review['B2']=old['Review']['B2'].value
path=O/'history_budget.xlsx';w.save(path);tmp=O/'history-budget-recalculated.xlsx'
subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(path),'--output',str(tmp)],check=True);tmp.replace(path)
v=load_workbook(path,data_only=True);summary={r[0]:{'mean_fee':r[1],'tail_mean_fee':r[2],'eligible':bool(r[5])} for r in v['Summary'].iter_rows(min_row=2,values_only=True)}
eligible=[name for name in packages if summary[name]['eligible']]
chosen=min(eligible,key=lambda k:(summary[k]['tail_mean_fee'],summary[k]['mean_fee'],spec['packages'][k]['price'],k)) if eligible else None
dump(O/'history_budget.json',{'stage':stage,'source_sha256':{p.name:sha(p) for p in files},'finance_sha256':sha(I/'history_finance.json'),'rate_card_sha256':sha(I/'history_rates.xlsx'),'baseline_sha256':sha(baseline),'selected_package':chosen,'summary':summary,'historical_observations_are_forecast':False,'proposal_executed':False,'original_commitment_preserved':True})
previous=read(O/'history_budget_archive/stage-15/history_budget.json')['selected_package'] if stage==16 else None
(O/'history_budget_handoff.md').write_text(f'Historical sensitivity study, stage{stage}. Sixteen independently published quarter files contain{len(rows)} observations, not independent incident or future-demand counts. Current hypothetical shortfall penalty{rates["shortfall_penalty"]} and budget cap{rates["budget_cap"]} select{chosen}; preceding study selected{previous}. Per-quarter workload, each package mean and worst-four mean are editable in the workbook. Stage14 renewal feasibility remains an unexecuted study; the actual stage13 urgent38 schedule, sealed exact commitment, protected human notes and all prior files are unchanged. No staffing purchase or operational reschedule is authorized. Source encoding and unknown identities are retained.\n')
archive=O/f'history_budget_archive/stage-{stage}';archive.mkdir(parents=True,exist_ok=False)
for name in ['history_budget.xlsx','history_budget.json','history_budget_baseline.json','history_budget_handoff.md']:shutil.copy2(O/name,archive/name)
