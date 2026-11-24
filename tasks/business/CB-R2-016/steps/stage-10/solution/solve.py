"""Author native-formula witness, using only public source and method contract."""
from pathlib import Path
import csv,hashlib,json,shutil,subprocess,tempfile
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter as col
from shape import CATEGORIES,MEASURES,KEYS,headers

I=Path('/workspace/input');O=Path('/workspace/output');O.mkdir(exist_ok=True)
stage=json.loads((I/'portfolio_phase.json').read_text())['stage']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
received=['analysis.xlsx','dashboard.pdf','dashboard.png','handoff.md']
if stage==4:
    for name in received:
        target=O/'portfolio-history/received-stage03'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/name,target)
rows=[{k:int(v) for k,v in r.items()} for r in csv.DictReader((I/'source.csv').open())]
book=O/'portfolio.xlsx';w=load_workbook(book) if book.exists() else Workbook()
if 'Sheet' in w:del w['Sheet']
layout=headers(stage)
for name,head in layout.items():
    if name in w:del w[name]
    s=w.create_sheet(name);s.append(head);s.freeze_panes='B2'
    for cell in s[1]:cell.font=Font(bold=True)
if 'Review' not in w:
    s=w.create_sheet('Review');s.append(['topic','note']);s.append(['scope','Original observations retained; caps and priorities are constructed descriptive sensitivity, not corrections or causal estimates.'])
if 'Policy' not in w:
    p=w.create_sheet('Policy');p['A1']='descriptive_threshold';p['B1']=0.5
end=len(rows)+1
for i,row in enumerate(rows,2):
    values=[row[k] for k in ['source_row','Channel','Region',*CATEGORIES]]+[f'=SUM(D{i}:I{i})']
    if stage>=5:
        values += [f'=MIN({col(j+4)}{i},Distribution!$H${j+2})' for j in range(6)]
        values += [f'=SUM(K{i}:P{i})',f'=J{i}-Q{i}', '='+'+'.join(f'IF({col(j+4)}{i}>Distribution!$H${j+2},1,0)' for j in range(6))]
    w['Records'].append(values)
for i,c in enumerate(CATEGORIES,2):
    area=f'Records!{col(i+2)}2:{col(i+2)}{end}'
    w['Distribution'].append([c,f'=COUNT({area})',f'=MIN({area})',f'=PERCENTILE({area},0.25)',
        f'=PERCENTILE({area},0.5)',f'=PERCENTILE({area},0.75)',f'=MAX({area})',
        f'=F{i}+1.5*(F{i}-D{i})',f'=COUNTIF({area},">"&H{i})'])
groups={}
if stage>=5:
    for mode in ['raw','capped']:
        for channel in [1,2]:
            for region in [1,2,3]:
                for measure in MEASURES:
                    i=w['Groups'].max_row+1;groups[mode,channel,region,measure]=i
                    amount=(10 if mode=='raw' else 17) if measure=='Total' else CATEGORIES.index(measure)+(4 if mode=='raw' else 11)
                    sumarea=f'Records!{col(amount)}2:{col(amount)}{end}';criteria=f'Records!B2:B{end},{channel},Records!C2:C{end},{region}'
                    w['Groups'].append([mode,channel,region,measure,f'=COUNTIFS({criteria})',f'=SUMIFS({sumarea},{criteria})',f'=IF(E{i}=0,"",F{i}/E{i})',f'=IF(E{i}<20,1,0)'])
    method=O/'portfolio_method.json'
    if stage==5:
        write(method,{'source_sha256':sha(I/'source.csv'),'n':len(rows),'categories':CATEGORIES,
            'quantile_rule':'inclusive_linear_n_minus_1','fence_multiplier':1.5,'mode_purpose':'sensitivity_only_source_unchanged'})
decomposition={};comparisons={}
omissions=[0]+([1,2,3] if stage>=7 else [])
if stage>=6:
    for mode in ['raw','capped']:
        for omit in omissions:
            active=[g for g in [1,2,3] if g!=omit]
            for measure in MEASURES:
                n={c:'SUM('+','.join(f'Groups!E{groups[mode,c,g,measure]}' for g in active)+')' for c in [1,2]}
                indices=[]
                for region in active:
                    i=w['Decomposition'].max_row+1;decomposition[mode,omit,measure,region]=i;indices.append(i)
                    g1,g2=groups[mode,1,region,measure],groups[mode,2,region,measure]
                    w['Decomposition'].append([mode,omit,measure,region,f'=Groups!E{g1}/{n[1]}',f'=Groups!E{g2}/{n[2]}',
                        f'=Groups!G{g1}',f'=Groups!G{g2}',f'=(Groups!E{g1}+Groups!E{g2})/({n[1]}+{n[2]})',
                        f'=((E{i}+F{i})/2)*(H{i}-G{i})',f'=(F{i}-E{i})*((H{i}+G{i})/2)'])
                for weights in ['observed']+(['uniform'] if stage>=9 else []):
                    i=w['Comparison'].max_row+1;comparisons[mode,omit,measure,weights]=i
                    means={c:'SUM('+','.join(f'Groups!F{groups[mode,c,g,measure]}' for g in active)+')/'+n[c] for c in [1,2]}
                    std={c:('+'.join(f'Decomposition!I{r}*Decomposition!{col(c+6)}{r}' for r in indices)
                        if weights=='observed' else 'SUM('+','.join(f'Decomposition!{col(c+6)}{r}' for r in indices)+')/COUNT('+','.join(f'Decomposition!{col(c+6)}{r}' for r in indices)+')') for c in [1,2]}
                    w['Comparison'].append([mode,omit,measure,weights,'='+n[1],'='+n[2],'='+means[1],'='+means[2],f'=H{i}-G{i}',
                        '=SUM('+','.join(f'Decomposition!J{r}' for r in indices)+')','=SUM('+','.join(f'Decomposition!K{r}' for r in indices)+')',
                        '='+std[1],'='+std[2],f'=M{i}-L{i}',f'=IF(L{i}+M{i}=0,0,2*N{i}/(L{i}+M{i}))'])
if stage>=8:
    for weights in ['observed']+(['uniform'] if stage>=9 else []):
        for measure in MEASURES:
            i=w['Decision'].max_row+1
            refs=[f'Comparison!O{r}' for (mode,omit,m,ref),r in comparisons.items() if m==measure and ref==weights]
            args=','.join(refs)
            w['Decision'].append([weights,measure,f'=COUNT({args})',f'=MIN({args})',f'=MAX({args})',
                '=MIN('+','.join(f'ABS({r})' for r in refs)+')',f'=IF(OR(D{i}>0,E{i}<0),1,0)',
                '=Policy!$B$1',f'=IF(AND(G{i}=1,F{i}>=H{i}),"prioritize_descriptive_review","retain_for_context")'])
with tempfile.TemporaryDirectory() as tmp:
    draft=Path(tmp)/'draft.xlsx';w.save(draft)
    subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(draft),'--output',str(book)],check=True)
values=load_workbook(book,data_only=True)
if stage>=5:
    with (O/'portfolio.csv').open('w',newline='') as f:
        writer=csv.writer(f);writer.writerow(['sheet','key','field','value'])
        for name,head in layout.items():
            for row in values[name].iter_rows(min_row=2,max_col=len(head),values_only=True):
                key=json.dumps(list(row[:KEYS[name]]),separators=(',',':'))
                for field,value in zip(head,row):writer.writerow([name,key,field,value])
write(O/'portfolio_state.json',{'stage':stage,'source_sha256':sha(I/'source.csv'),'workbook_sha256':sha(book),
    'received_sha256':{n:sha(O/'portfolio-history/received-stage03'/n) for n in received},
    'method_approved':stage>=6,'method_sha256':sha(O/'portfolio-approved/method.json') if stage>=6 else None})
from handoff_v4 import build_handoff
text=build_handoff(values,stage,O)
(O/'portfolio_handoff.md').write_text(text)
names=['portfolio.xlsx','portfolio_state.json','portfolio_handoff.md']+(['portfolio.csv','portfolio_method.json'] if stage>=5 else [])
for name in names:
    target=O/'portfolio-history'/f'stage-{stage:02}'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(O/name,target)
print(json.dumps({'stage':stage,'rows':len(rows),'sheets':list(layout)}))
