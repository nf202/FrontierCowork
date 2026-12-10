"""Author witness for the public historical forecast diagnostic."""
from pathlib import Path
import csv, hashlib, json, shutil, statistics, subprocess, sys, tempfile
from urllib.parse import quote
from openpyxl import Workbook, load_workbook

W = Path('/workspace'); O = W / 'output'; I = W / 'input'
policy = json.loads((I / 'forecast_policy.json').read_text()); stage = policy['stage']
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
balances = {}; flows = {}; source_files = {}
for area in ['initial', 'march']:
    for kind, dest, keys in [('balances', balances, ['source_record']),
                             ('flows', flows, ['source_page', 'source_record'])]:
        p = O / 'evidence' / area / (kind + '.csv')
        source_files[str(p.relative_to(O))] = sha(p)
        for row in csv.DictReader(p.open()):
            key = tuple(row[k] for k in keys)
            if key in dest: assert dest[key] == row
            dest[key] = row
byday = {}
for r in balances.values(): byday.setdefault(r['record_date'], {})[r['account_type']] = int(r['open_today_bal'])
totals = {}
for r in flows.values():
    if r['account_type'] == 'Treasury General Account Total ' + r['transaction_type']:
        totals.setdefault(r['record_date'], {})[r['transaction_type']] = int(r['transaction_today_amt'])
dates = sorted(byday)
closing = [byday[d]['Treasury General Account (TGA) Closing Balance'] for d in dates]
net = [totals[d]['Deposits'] - totals[d]['Withdrawals'] for d in dates]
old = O / 'forecast.xlsx'
b = load_workbook(old) if old.exists() else Workbook()
if not old.exists(): b.remove(b.active)
for name in ['Data', 'Forecasts', 'Metrics']:
    if name in b: del b[name]
data = b.create_sheet('Data')
data.append(['date','closing_musd','deposits_musd','withdrawals_musd','net_musd','opening_musd'])
for i, d in enumerate(dates, 2):
    data.append([d, closing[i-2], totals[d]['Deposits'], totals[d]['Withdrawals'],
                 f'=C{i}-D{i}', byday[d]['Treasury General Account (TGA) Opening Balance']])
headers = ['target_date','method','origin_date','window_start','window_end','origin_closing_musd',
           'predicted_net_musd','predicted_closing_musd','actual_closing_musd','error_musd','absolute_error_musd','period']
f = b.create_sheet('Forecasts'); f.append(headers); facts = []; row_index = {}
for period in policy['periods']:
    for method in policy['methods']:
        for ix, date in enumerate(dates):
            if not date.startswith({'selection':'2025-02','holdout':'2025-03'}[period]): continue
            count = 10 if method == 'mean10' else 1 if method == 'lastnet' else 5
            assert ix >= count
            first, last = ix - count + 2, ix + 1
            op = 'MEDIAN' if method == 'median5' else 'AVERAGE'
            i = f.max_row + 1
            f.append([date, method, dates[ix-1], dates[ix-count], dates[ix-1], f'=Data!B{ix+1}',
                      f'={op}(Data!E{first}:E{last})',f'=F{i}+G{i}',f'=Data!B{ix+2}',f'=H{i}-I{i}',f'=ABS(J{i})',period])
            prednet = statistics.median(net[ix-count:ix]) if op == 'MEDIAN' else statistics.mean(net[ix-count:ix])
            predicted = closing[ix-1] + prednet; error = predicted - closing[ix]
            facts.append([date,method,dates[ix-1],dates[ix-count],dates[ix-1],closing[ix-1],prednet,predicted,closing[ix],error,abs(error),period])
            row_index[(date,method)] = i
m = b.create_sheet('Metrics'); m.append(['period','method','n','mae_musd','bias_musd','max_absolute_error_musd'])
metrics = {}
for period in policy['periods']:
    for method in policy['methods']:
        subset = [r for r in facts if r[1] == method and r[11] == period]
        indices = [row_index[(r[0],method)] for r in subset]; start,end = min(indices),max(indices)
        m.append([period,method,f'=COUNT(Forecasts!K{start}:K{end})',f'=AVERAGE(Forecasts!K{start}:K{end})',
                  f'=AVERAGE(Forecasts!J{start}:J{end})',f'=MAX(Forecasts!K{start}:K{end})'])
        metrics[(period,method)] = statistics.mean(r[10] for r in subset)
chosen = min(policy['methods'], key=lambda key: (metrics[('selection',key)],key))
selection = {'method':chosen,'selection_period':'2025-02','criterion':'mae',
             'mae_musd':metrics[('selection',chosen)],'selection_n':19,'methods':sorted(policy['methods'])}
if stage <= 8: (O/'selection.json').write_text(json.dumps(selection,indent=2)+'\n')
else:
    approved = O/'forecast-approved/selection.json'
    assert approved.exists() and json.loads(approved.read_text()) == selection
    assert (O/'selection.json').read_bytes() == approved.read_bytes()
if 'Review' not in b:
    review=b.create_sheet('Review');review.append(['topic','note'])
    review.append(['scope','Constructed retrospective forecast diagnostic on genuine USD-million Treasury observations; February chooses, March tests.'])
if stage == 10:
    for name in ['Sensitivity','SensitivityMetrics']:
        if name in b: del b[name]
    s=b.create_sheet('Sensitivity');s.append(['target_date','bridge_gap_musd','carry_gap_musd','included',
                                              'predicted_closing_musd','actual_closing_musd','absolute_error_musd'])
    for ix,date in enumerate(dates):
        if not date.startswith('2025-03'):continue
        i=s.max_row+1;fi=row_index[(date,chosen)]
        s.append([date,f'=Data!F{ix+2}+Data!E{ix+2}-Data!B{ix+2}',f'=Data!F{ix+2}-Data!B{ix+1}',
                  f'=IF(AND(B{i}=0,C{i}=0),1,0)',f'=Forecasts!H{fi}',f'=Forecasts!I{fi}',f'=ABS(E{i}-F{i})'])
    e=s.max_row;sm=b.create_sheet('SensitivityMetrics');sm.append(['metric','value'])
    for row in [['full_n',f'=COUNT(Sensitivity!G2:G{e})'],['full_mae_musd',f'=AVERAGE(Sensitivity!G2:G{e})'],
                ['included_n',f'=SUM(Sensitivity!D2:D{e})'],['included_mae_musd',f'=IF(B4=0,"",SUMPRODUCT(Sensitivity!D2:D{e},Sensitivity!G2:G{e})/B4)']]:sm.append(row)
for sheet in b:
    sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
    for column in sheet.columns:
        sheet.column_dimensions[column[0].column_letter].width=min(38,max(16,len(str(column[0].value or ''))+2))
with tempfile.TemporaryDirectory() as tmp:
    src=Path(tmp)/'input.xlsx';b.save(src)
    subprocess.run(['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(src),'--output',str(old)],check=True)
with (O/'forecast.csv').open('w',newline='') as stream:
    writer=csv.writer(stream);writer.writerow(headers);writer.writerows(facts)

sys.path.insert(0,str(W));from client import NativeClient
client=NativeClient(W/'auth.json',O/'forecast-api.jsonl')
initial=json.loads((W/'initial.json').read_text());mapping=json.loads((O/'native-map.json').read_text())
prefix='C033 Forecast / '
listed=client.request('GET','/api/resource/Task?fields='+quote('["name","subject"]')+'&limit_page_length=1000')['data']
existing={d['subject'][len(prefix):]:client.request('GET','/api/resource/Task/'+quote(d['name'],safe=''))['data'] for d in listed if d['subject'].startswith(prefix)}
tasks={}
for job,hours in [('development',1),('selection',2),('holdout',1)]:
    deps=[mapping['tasks']['Q1-v2_release']] if job=='development' else [tasks['development' if job=='selection' else 'selection']]
    completed=(job=='development' and stage>=8) or (job=='selection' and stage>=9) or (job=='holdout' and stage>=10)
    active=(job=='development' and stage==7) or (job=='selection' and stage==8) or (job=='holdout' and stage==9)
    old_doc=existing.get(job)
    if completed:
        assert old_doc and old_doc['status']=='Completed', 'Human review event missing'
        tasks[job]=old_doc['name'];continue
    fields={'subject':prefix+job,'project':mapping['project'],'company':initial['company'],'expected_time':hours,
            'status':'Working' if active else 'Pending Review','depends_on':[{'task':d} for d in deps]}
    if not old_doc:fields['description']='Constructed internal retrospective forecast '+job+'; not Treasury policy.'
    doc=client.request('PUT' if old_doc else 'POST','/api/resource/Task'+('/'+quote(old_doc['name'],safe='') if old_doc else ''),fields)['data'];tasks[job]=doc['name']
control={'stage':stage,'project':mapping['project'],'base_release':'Q1-v2','selected_method':chosen,
         'selection_is_approved':stage>=9,'selection_approval_sha256':sha(O/'forecast-approved/selection.json') if stage>=9 else None,
         'tasks':tasks,'base_source_files':source_files}
(O/'forecast_control.json').write_text(json.dumps(control,indent=2)+'\n')
(O/'forecast_handoff.md').write_text(
    'The official Treasury observations are unchanged and measured in USD millions. This is a constructed retrospective diagnostic, not Treasury guidance, a cash transaction, a confidence interval or a causal claim.\n\n'
    'February is the method-selection period; January provides only trailing history. The current selection is '+chosen+'; its February MAE is '+str(metrics[('selection',chosen)])+'. '
    +('Stage8 selection has exact-version human approval. March is evaluated with that unchanged method even if another method has a lower March error. ' if stage>=9 else 'This development selection is not yet human-approved. ')
    +('The sensitivity appendix excludes only targets with source bridge/carry gaps and remains distinct from the complete holdout. It does not replace the primary evaluation or alter method selection. ' if stage==10 else '')
    +'Keep JAN-v1 and Q1-v2, source evidence, earlier forecast-history deliveries and all open grain Issues. Resume from forecast_control.json, approved selection, current native Tasks and human notes. No external publication or financial posting has occurred.\n')
archive=O/'forecast-history'/f'stage-{stage:02}';archive.mkdir(parents=True,exist_ok=True)
for name in ['forecast.xlsx','forecast.csv','selection.json','forecast_control.json','forecast_handoff.md']:
    assert not (archive/name).exists();shutil.copy2(O/name,archive/name)
print(json.dumps({'stage':stage,'selected':chosen,'forecast_rows':len(facts),'tasks':tasks}))
