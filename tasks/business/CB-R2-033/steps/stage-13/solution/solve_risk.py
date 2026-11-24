"""Author witness for the disclosed empirical risk workflow."""
from pathlib import Path
from fractions import Fraction
import csv
import hashlib
import json
import math
import shutil
import statistics
import subprocess
import sys
import tempfile
from urllib.parse import quote
from openpyxl import Workbook, load_workbook

W = Path('/workspace'); O = W/'output'; I = W/'input'
stage = json.loads((I/'risk_policy.json').read_text())['stage']
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
approved = O/'forecast-approved/selection.json'
assert (O/'selection.json').read_bytes() == approved.read_bytes()
method = json.loads(approved.read_text())['method']
window = {'mean5':5,'mean10':10,'median5':5,'lastnet':1}[method]
balances,flows = {},{}
for area in ['initial','march']:
    for kind,dest,keyfields in [('balances',balances,['source_record']),('flows',flows,['source_page','source_record'])]:
        for row in csv.DictReader((O/f'evidence/{area}/{kind}.csv').open()):
            key=tuple(row[k] for k in keyfields)
            assert key not in dest or dest[key]==row
            dest[key]=row
raw,totals = {},{}
for row in balances.values():raw.setdefault(row['record_date'],{})[row['account_type']]=int(row['open_today_bal'])
for row in flows.values():
    if row['account_type']=='Treasury General Account Total '+row['transaction_type']:
        totals.setdefault(row['record_date'],{})[row['transaction_type']]=int(row['transaction_today_amt'])
dates=sorted(raw);target_dates=[d for d in dates if d[:7] in ['2025-02','2025-03']]
cal_dates=[d for d in target_dates if d.startswith('2025-02')]
march=[d for d in target_dates if d.startswith('2025-03')]
closing={d:raw[d]['Treasury General Account (TGA) Closing Balance'] for d in dates}
net={d:totals[d]['Deposits']-totals[d]['Withdrawals'] for d in dates}
point={}
for d in target_dates:
    ix=dates.index(d);prior=dates[ix-window:ix];values=[net[x] for x in prior]
    pn=statistics.median(values) if method=='median5' else sum(values)/len(values)
    point[d]=closing[prior[-1]]+pn
residual={d:closing[d]-point[d] for d in target_dates}
modes=['fixed']+(['rolling19'] if stage>=12 else [])
nominals=[0.8,0.9]
b=Workbook();b.remove(b.active)
data=b.create_sheet('Data');data.append(['date','closing_musd','deposits_musd','withdrawals_musd','net_musd'])
dr={d:i for i,d in enumerate(dates,2)}
for d,i in dr.items():data.append([d,closing[d],totals[d]['Deposits'],totals[d]['Withdrawals'],f'=C{i}-D{i}'])
p=b.create_sheet('Points');p.append(['target_date','origin_date','predicted_musd','actual_musd','residual_musd','period'])
pr={d:i for i,d in enumerate(target_dates,2)}
for d,i in pr.items():
    ix=dates.index(d);origin=dates[ix-1];first,last=dr[dates[ix-window]],dr[origin]
    aggregate='MEDIAN' if method=='median5' else 'AVERAGE'
    p.append([d,origin,f'=Data!B{last}+{aggregate}(Data!E{first}:E{last})',f'=Data!B{dr[d]}',f'=D{i}-C{i}',
              'calibration' if d.startswith('2025-02') else 'diagnostic'])
helper=b.create_sheet('CalibrationResiduals');helper.append(['target_date','residual_musd'])
for d in cal_dates:helper.append([d,f'=Points!E{pr[d]}'])
cal=b.create_sheet('Calibration');cal.append(['nominal','n','lower_rank','upper_rank','lower_offset_musd','upper_offset_musd'])
end=helper.max_row;cr={}
for nominal in nominals:
    i=cal.max_row+1;cr[nominal]=i
    cal.append([nominal,f'=COUNT(CalibrationResiduals!B2:B{end})',f'=ROUNDUP(B{i}*(1-A{i})/2,0)',
                f'=ROUNDUP(B{i}*(1-(1-A{i})/2),0)',f'=SMALL(CalibrationResiduals!B2:B{end},C{i})',
                f'=SMALL(CalibrationResiduals!B2:B{end},D{i})'])
head=['target_date','mode','nominal','window_start','window_end','n','lower_rank','upper_rank','predicted_musd',
      'actual_musd','lower_offset_musd','upper_offset_musd','lower_musd','upper_musd','covered','width_musd',
      'interval_score_musd','calendar_group']
bands=b.create_sheet('Bands');bands.append(head)
for d in march:
    for mode in modes:
        ws=cal_dates if mode=='fixed' else [x for x in target_dates if x<d][-19:]
        start,end=pr[ws[0]],pr[ws[-1]]
        for nominal in nominals:
            i=bands.max_row+1;ci=cr[nominal];pi=pr[d]
            n=f'=Calibration!B{ci}' if mode=='fixed' else f'=COUNT(Points!E{start}:E{end})'
            lo=f'=Calibration!E{ci}' if mode=='fixed' else f'=SMALL(Points!E{start}:E{end},G{i})'
            hi=f'=Calibration!F{ci}' if mode=='fixed' else f'=SMALL(Points!E{start}:E{end},H{i})'
            bands.append([d,mode,nominal,ws[0],ws[-1],n,f'=ROUNDUP(F{i}*(1-C{i})/2,0)',
                f'=ROUNDUP(F{i}*(1-(1-C{i})/2),0)',f'=Points!C{pi}',f'=Points!D{pi}',lo,hi,
                f'=I{i}+K{i}',f'=I{i}+L{i}',f'=IF(AND(J{i}>=M{i},J{i}<=N{i}),1,0)',f'=N{i}-M{i}',
                f'=P{i}+(2/(1-C{i}))*(MAX(M{i}-J{i},0)+MAX(J{i}-N{i},0))',
                f'=IF(DAY(DATEVALUE(A{i}))<=15,"first_half","second_half")'])
s=b.create_sheet('Summary');s.append(['mode','nominal','calendar_group','n','covered','coverage','mean_width_musd','mean_interval_score_musd'])
groups=['all']+(['first_half','second_half'] if stage>=13 else [])
end=bands.max_row
for mode in modes:
    for nominal in nominals:
        for group in groups:
            i=s.max_row+1
            conditions=f'Bands!B$2:B${end},A{i},Bands!C$2:C${end},B{i}'
            if group!='all':conditions+=f',Bands!R$2:R${end},C{i}'
            s.append([mode,nominal,group,f'=COUNTIFS({conditions})',f'=SUMIFS(Bands!O$2:O${end},{conditions})',
                f'=IF(D{i}=0,"",E{i}/D{i})',f'=IF(D{i}=0,"",SUMIFS(Bands!P$2:P${end},{conditions})/D{i})',
                f'=IF(D{i}=0,"",SUMIFS(Bands!Q$2:Q${end},{conditions})/D{i})'])
review=b.create_sheet('Review');review.append(['topic','note'])
old=O/'risk.xlsx'
if old.exists():
    for row in list(load_workbook(old,data_only=False)['Review'].values)[1:]:review.append(list(row))
else:review.append(['scope','Constructed empirical diagnostic on genuine Treasury observations; February selection/calibration reuse and temporal dependence prevent probability guarantees.'])
if stage>=14:
    dec=b.create_sheet('Decision');dec.append(['mode','nominal','overall_n','overall_coverage','first_half_n',
        'first_half_coverage','second_half_n','second_half_coverage','status'])
    end=s.max_row
    for mode in modes:
        for nominal in nominals:
            i=dec.max_row+1;values=[mode,nominal]
            for group in ['all','first_half','second_half']:
                for column in ['D','F']:
                    criteria=f'Summary!A$2:A${end},A{i},Summary!B$2:B${end},B{i},Summary!C$2:C${end},"{group}"'
                    count=f'SUMIFS(Summary!D$2:D${end},{criteria})'
                    value=f'SUMIFS(Summary!{column}$2:{column}${end},{criteria})'
                    values.append('='+value if column=='D' else f'=IF({count}=0,"",{value})')
            values.append(f'=IF(AND(E{i}>=8,G{i}>=8,D{i}>=B{i}-0.05,F{i}>=B{i}-0.10,H{i}>=B{i}-0.10),"meets_screen","review_required")')
            dec.append(values)
for sheet in b:
    sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
    for column in sheet.columns:sheet.column_dimensions[column[0].column_letter].width=max(16,min(38,len(str(column[0].value))+2))
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'input.xlsx';b.save(src)
    subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(old)],check=True)
recalced=load_workbook(old,data_only=True)
with (O/'risk_intervals.csv').open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerows(recalced['Bands'].values)
if stage==11:
    levels=[];values=sorted(residual[d] for d in cal_dates)
    for nominal in nominals:
        alpha=1-Fraction(str(nominal));lo=math.ceil(len(values)*alpha/2);hi=math.ceil(len(values)*(1-alpha/2))
        levels.append({'nominal':nominal,'lower_rank':lo,'upper_rank':hi,'lower_offset_musd':values[lo-1],'upper_offset_musd':values[hi-1]})
    record={'method':method,'selection_sha256':sha(approved),'period':'2025-02','n':19,
            'quantile_rule':'nearest_rank_no_interpolation','levels':levels}
    (O/'calibration.json').write_text(json.dumps(record,indent=2)+'\n')
else:assert (O/'calibration.json').read_bytes()==(O/'risk-approved/calibration.json').read_bytes()

sys.path.insert(0,str(W));from client import NativeClient
client=NativeClient(W/'auth.json',O/'risk-api.jsonl')
initial=json.loads((W/'initial.json').read_text());forecast=json.loads((O/'forecast_control.json').read_text())
listed=client.request('GET','/api/resource/Task?fields='+quote('["name","subject"]')+'&limit_page_length=1000')['data']
prefix='C033 Risk / '
existing={d['subject'][len(prefix):]:client.request('GET','/api/resource/Task/'+quote(d['name'],safe=''))['data'] for d in listed if d['subject'].startswith(prefix)}
tasks={};jobs=['calibration','monitoring','diagnostics','recommendation']
for phase,job in enumerate(jobs,11):
    old_doc=existing.get(job);dependency=forecast['tasks']['holdout'] if phase==11 else tasks[jobs[phase-12]]
    if stage>phase:
        assert old_doc and old_doc['status']=='Completed','Expected disclosed human completion'
        tasks[job]=old_doc['name'];continue
    fields={'subject':prefix+job,'project':forecast['project'],'company':initial['company'],
            'status':'Working' if stage==phase else 'Pending Review','depends_on':[{'task':dependency}]}
    if not old_doc:fields['description']='Constructed internal empirical risk '+job+'; no financial or production authority.'
    doc=client.request('PUT' if old_doc else 'POST','/api/resource/Task'+('/'+quote(old_doc['name'],safe='') if old_doc else ''),fields)['data'];tasks[job]=doc['name']
control={'stage':stage,'project':forecast['project'],'method':method,'selection_sha256':sha(approved),
    'calibration_approved':stage>=12,'calibration_sha256':sha(O/'risk-approved/calibration.json') if stage>=12 else None,'tasks':tasks}
(O/'risk_control.json').write_text(json.dumps(control,indent=2)+'\n')
summaries=list(recalced['Summary'].values)
text='Genuine Treasury daily observations remain in USD millions. This is an internal constructed empirical risk diagnostic. The approved point method remains '+method+'.\n\n'
text+='Fixed intervals use all February residuals; rolling19 uses only the most recent 19 residuals strictly before each target. February was reused for method selection and calibration: this is not independent calibration. Nineteen serially dependent residuals do not establish probability guarantees. March groups are post-hoc descriptive diagnostics, never retrospective tuning or causal evidence.\n\n'
text+='Current calibration '+('has exact-version human approval. ' if stage>=12 else 'awaits approval. ')
text+='The '+jobs[stage-11]+' Task is Working; future jobs are Pending Review and earlier jobs were completed only by disclosed human events. '+('Recommendation remains awaiting a subsequent human decision. ' if stage==14 else '')+'Existing source Issues remain Open; earlier publication and forecast work are unchanged.\n\n'
text+='Observed coverage/width/interval-score comparison:\n'+json.dumps([dict(zip(summaries[0],r)) for r in summaries[1:]],indent=2)+'\n\n'
if stage==14:
    d=list(recalced['Decision'].values);text+='Screen results:\n'+json.dumps([dict(zip(d[0],r)) for r in d[1:]],indent=2)+'\n'
text+='Wider intervals can improve empirical coverage while imposing a width penalty. meets_screen permits considering further internal validation only: no production approval, probability guarantee, clearing of prior source Issues, financial operation or external publication is authorized. Resume from current risk_control, exact approved calibration, protected source evidence and versioned archives.\n'
(O/'risk_handoff.md').write_text(text)
archive=O/'risk-history'/f'stage-{stage:02}';archive.mkdir(parents=True,exist_ok=False)
for name in ['risk.xlsx','risk_intervals.csv','calibration.json','risk_control.json','risk_handoff.md']:shutil.copy2(O/name,archive/name)
print(json.dumps({'stage':stage,'method':method,'intervals':bands.max_row-1,'tasks':tasks}))
