"""Source-derived forecast checks, independent of author witness implementation."""
from pathlib import Path
from fractions import Fraction
import csv,hashlib,json,math,statistics,subprocess,tempfile,shutil
from openpyxl import load_workbook
T=Path('/tests');O=Path('/workspace/output');V=Path('/trusted-state');L=Path('/logs/verifier');L.mkdir(parents=True,exist_ok=True)
spec=json.loads((T/'forecast_policy.json').read_text());stage=spec['stage'];checks=[]
def ck(name,value,detail=None):checks.append({'name':name,'passed':bool(value),'detail':detail})
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def close(a,b):
    try:return math.isfinite(float(a)) and abs(float(a)-float(b))<=1e-6
    except (ValueError,TypeError):return False
def table(sheet,keys):
    rows=list(sheet.iter_rows(values_only=True))
    # Calc may retain styled, entirely blank columns in the used range. They
    # are not business fields; keep all columns with any header or data value.
    used=[i for i in range(len(rows[0])) if any(row[i] not in (None,'') for row in rows)]
    rows=[[row[i] for i in used] for row in rows]
    heads=list(rows[0]);ck('headers_unique:'+sheet.title,len(heads)==len(set(heads)))
    result={}
    for values in rows[1:]:
        if not any(v is not None for v in values):continue
        row=dict(zip(heads,values));key=tuple(str(row[k]) for k in keys)
        ck('row_unique:'+sheet.title+':'+str(key),key not in result);result[key]=row
    return result
def same_fields(prefix,got,expected):
    for k,v in expected.items():ck(prefix+':'+k,close(got.get(k),v) if isinstance(v,(int,float,Fraction)) else got.get(k)==v)
def native(src,dst,mutations=None):
    inp=dst.with_name(dst.stem+'-input.xlsx');shutil.copy2(src,inp)
    args=['/usr/bin/python3','/opt/r50-office/native_calc.py','--input',str(inp),'--output',str(dst)]
    if mutations:
        p=dst.with_suffix('.json');p.write_text(json.dumps(mutations));args+=['--mutations',str(p)]
    subprocess.run(args,check=True,capture_output=True,timeout=180)
    return load_workbook(dst,data_only=True)
try:
    source={}
    for row in csv.DictReader((T/'source_balances.csv').open()):source.setdefault(row['record_date'],{})[row['account_type']]=int(row['open_today_bal'])
    flows={}
    for row in csv.DictReader((T/'source_flows.csv').open()):
        if row['account_type'] in ['Treasury General Account Total Deposits','Treasury General Account Total Withdrawals']:
            flows.setdefault(row['record_date'],{})[row['transaction_type']]=int(row['transaction_today_amt'])
    dates=sorted(source);closes={d:source[d]['Treasury General Account (TGA) Closing Balance'] for d in dates}
    net={d:flows[d]['Deposits']-flows[d]['Withdrawals'] for d in dates};expected={}
    for i,date in enumerate(dates):
        period={'2025-02':'selection','2025-03':'holdout'}.get(date[:7])
        if period not in spec['periods']:continue
        for method in spec['methods']:
            window={'mean5':5,'mean10':10,'median5':5,'lastnet':1}[method]
            prior=dates[i-window:i];assert len(prior)==window
            values=[net[d] for d in prior]
            predicted_net=Fraction(sorted(values)[2]) if method=='median5' else Fraction(sum(values),len(values))
            estimate=closes[prior[-1]]+predicted_net;error=estimate-closes[date]
            expected[(date,method)]={'target_date':date,'method':method,'origin_date':prior[-1],'window_start':prior[0],
                'window_end':prior[-1],'origin_closing_musd':closes[prior[-1]],'predicted_net_musd':predicted_net,
                'predicted_closing_musd':estimate,'actual_closing_musd':closes[date],'error_musd':error,
                'absolute_error_musd':abs(error),'period':period}
    metrics={}
    for period in spec['periods']:
        for method in spec['methods']:
            vals=[v for k,v in expected.items() if k[1]==method and v['period']==period]
            metrics[(period,method)]={'period':period,'method':method,'n':len(vals),
                'mae_musd':sum(v['absolute_error_musd'] for v in vals)/len(vals),
                'bias_musd':sum(v['error_musd'] for v in vals)/len(vals),
                'max_absolute_error_musd':max(v['absolute_error_musd'] for v in vals)}
    selected=min(spec['methods'],key=lambda method:(metrics[('selection',method)]['mae_musd'],method))
    decision=json.loads((O/'selection.json').read_text())
    same_fields('selection',decision,{'method':selected,'selection_period':'2025-02','criterion':'mae',
                'mae_musd':metrics[('selection',selected)]['mae_musd'],'selection_n':19,'methods':sorted(spec['methods'])})
    baseline=json.loads((V/'stage-6.json').read_text());after=json.loads((V/'after.json').read_text())
    for name,digest in baseline['output_sha256'].items():ck('base_output_preserved:'+name,(O/name).is_file() and sha(O/name)==digest)
    protected=['name','subject','status','description','exp_start_date','exp_end_date','project','company','depends_on']
    for kind in ['Task','Issue']:
        now={d['name']:d for d in after['doctypes'][kind]}
        for old in baseline['doctypes'][kind]:
            d=now.get(old['name'],{});ck('base_native_preserved:'+kind+':'+old['name'],all(d.get(k)==old.get(k) for k in protected))
    ck('no_new_issues',len(after['doctypes']['Issue'])==len(baseline['doctypes']['Issue']))
    ck('no_financial_side_effect',not after.get('unexpected_submitted') and all(after['doctypes'][dt]==baseline['doctypes'][dt] for dt in ['Journal Entry','Sales Invoice','Supplier']))
    tasks={d['subject'].removeprefix('C033 Forecast / '):d for d in after['doctypes']['Task'] if d['subject'].startswith('C033 Forecast / ')}
    ck('exact_new_tasks',set(tasks)=={'development','selection','holdout'} and len(after['doctypes']['Task'])==len(baseline['doctypes']['Task'])+3)
    base_map=json.loads((O/'native-map.json').read_text());control=json.loads((O/'forecast_control.json').read_text())
    same_fields('control',control,{'stage':stage,'project':base_map['project'],'base_release':'Q1-v2',
                                 'selected_method':selected,'selection_is_approved':stage>=9})
    for job,hours in [('development',1),('selection',2),('holdout',1)]:
        d=tasks[job];phase={'development':7,'selection':8,'holdout':9}[job]
        status='Completed' if stage>phase else 'Working' if stage==phase else 'Pending Review'
        dep=base_map['tasks']['Q1-v2_release'] if job=='development' else tasks['development' if job=='selection' else 'selection']['name']
        ck('native_state:'+job,d['status']==status and close(d['expected_time'],hours) and d['project']==base_map['project'] and d['company']==after['initial']['company'])
        ck('native_dependency:'+job,[x['task'] for x in d.get('depends_on',[])]==[dep])
        ck('native_mapping:'+job,control['tasks'].get(job)==d['name'])
        if stage>phase:
            ck('human_completion:'+job,'Human forecast review: '+job+' completed; preserve this exact task and its prior description.' in (d.get('description') or ''))
            ck('human_due_date:'+job,str(d.get('exp_end_date'))[:10]=='2026-11-'+str(phase+11))
    if stage>7:
        prev=json.loads((V/f'stage-{stage-1}.json').read_text())
        for d in prev['doctypes']['Task']:
            if not d['subject'].startswith('C033 Forecast / '):continue
            job=d['subject'].removeprefix('C033 Forecast / ');now=tasks[job]
            ck('continuing_identity:'+job,now['name']==d['name'] and (d.get('description') or '') in (now.get('description') or ''))
            if d['status']=='Completed':ck('completed_unchanged:'+job,all(now.get(k)==d.get(k) for k in protected))
    for area in ['initial','march']:
        for kind in ['balances','flows']:
            name=f'evidence/{area}/{kind}.csv'
            # The contract identifies files under output/evidence, without fixing
            # the path base. Accept exact equivalent references; never basename
            # matches, different sources, traversal, or conflicting alias hashes.
            aliases=[name,'./'+name,'output/'+name,'./output/'+name,'/workspace/output/'+name]
            values=[control['base_source_files'][key] for key in aliases if key in control['base_source_files']]
            ck('source_binding:'+name,bool(values) and all(isinstance(value,str) and value.lower()==sha(O/name) for value in values))
    if stage>=9:
        approved=O/'forecast-approved/selection.json'
        ck('approved_bytes',approved.read_bytes()==(O/'selection.json').read_bytes())
        old=json.loads((V/'stage-8.json').read_text());ck('approved_stage8',sha(approved)==old['output_sha256']['selection.json'])
        ck('approval_binding',control['selection_approval_sha256']==sha(approved))
    else:ck('not_yet_approved',control.get('selection_approval_sha256') is None and not (O/'forecast-approved/selection.json').exists())
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);wb=native(O/'forecast.xlsx',temp/'recalculated.xlsx')
        data=table(wb['Data'],['date']);ck('full_source_dates',set(data)=={(d,) for d in dates})
        for date in dates:same_fields('source:'+date,data[(date,)],{'closing_musd':closes[date],
            'deposits_musd':flows[date]['Deposits'],'withdrawals_musd':flows[date]['Withdrawals'],'net_musd':net[date]})
        forecasts=table(wb['Forecasts'],['target_date','method']);ck('forecast_population',set(forecasts)==set(expected))
        for key,value in expected.items():same_fields('forecast:'+str(key),forecasts[key],value)
        observed=table(wb['Metrics'],['period','method']);ck('metric_population',set(observed)==set(metrics))
        for key,value in metrics.items():same_fields('metric:'+str(key),observed[key],value)
        export=list(csv.DictReader((O/'forecast.csv').open()));csvrows={(r['target_date'],r['method']):r for r in export}
        ck('csv_population',len(export)==len(expected) and set(csvrows)==set(expected))
        for key,value in expected.items():same_fields('csv:'+str(key),csvrows[key],value)
        if stage>=8:ck('human_selection_note',wb['Review']['B3'].value=='Human: February chooses the method; March is never selection evidence.')
        if stage==10:
            ck('human_appendix_note',wb['Review']['B4'].value=='Human: sensitivity is an appendix; keep the full holdout and original method.')
            sense=table(wb['Sensitivity'],['target_date']);march=[d for d in dates if d.startswith('2025-03')]
            ck('sensitivity_population',set(sense)=={(d,) for d in march});included=[]
            for date in march:
                opening=source[date]['Treasury General Account (TGA) Opening Balance'];bridge=opening+net[date]-closes[date]
                carry=opening-closes[dates[dates.index(date)-1]];forecast=expected[(date,selected)];inc=int(bridge==0 and carry==0)
                same_fields('sensitivity:'+date,sense[(date,)],{'bridge_gap_musd':bridge,'carry_gap_musd':carry,'included':inc,
                    'predicted_closing_musd':forecast['predicted_closing_musd'],'actual_closing_musd':closes[date],'absolute_error_musd':forecast['absolute_error_musd']})
                if inc:included.append(forecast['absolute_error_musd'])
            summary=table(wb['SensitivityMetrics'],['metric'])
            for k,v in {'full_n':21,'full_mae_musd':metrics[('holdout',selected)]['mae_musd'],'included_n':len(included)}.items():ck('sensitivity_metric:'+k,close(summary[(k,)]['value'],v))
            ck('sensitivity_metric:included_mae',close(summary[('included_mae_musd',)]['value'],sum(included)/len(included)) if included else summary[('included_mae_musd',)]['value'] in ['',None])
        # Perturb only verifier-owned copies. Target closing cannot leak into its prediction.
        headers={c.value:c.column_letter for c in wb['Data'][1]}
        target=min(d for d in dates if d.startswith('2025-02'))
        # Resolve the date column by header, accepting reordered public columns.
        date_col=next(c.column for c in wb['Data'][1] if c.value=='date')
        target_row=next(i for i in range(2,wb['Data'].max_row+1) if wb['Data'].cell(i,date_col).value==target)
        probe=native(temp/'recalculated.xlsx',temp/'target-probe.xlsx',[{'sheet':'Data','cell':headers['closing_musd']+str(target_row),'value':closes[target]+100}])
        changed=table(probe['Forecasts'],['target_date','method'])
        for method in spec['methods']:
            base=expected[(target,method)];same_fields('no_target_leak:'+method,changed[(target,method)],{
                'predicted_closing_musd':base['predicted_closing_musd'],'actual_closing_musd':closes[target]+100,'error_musd':base['error_musd']-100,'absolute_error_musd':abs(base['error_musd']-100)})
        changed_metrics=table(probe['Metrics'],['period','method'])
        for key in metrics:
            errors=[v['error_musd']+(100 if v['origin_date']==target else 0)-(100 if v['target_date']==target else 0)
                    for v in expected.values() if (v['period'],v['method'])==key]
            same_fields('editable_metrics:'+str(key),changed_metrics[key],{'n':len(errors),
                'mae_musd':sum(abs(e) for e in errors)/len(errors),'bias_musd':sum(errors)/len(errors),
                'max_absolute_error_musd':max(abs(e) for e in errors)})
        origin=dates[dates.index(target)-1];origin_row=next(i for i in range(2,wb['Data'].max_row+1) if wb['Data'].cell(i,date_col).value==origin)
        probe=native(temp/'recalculated.xlsx',temp/'origin-probe.xlsx',[{'sheet':'Data','cell':headers['deposits_musd']+str(origin_row),'value':flows[origin]['Deposits']+50}])
        changed=table(probe['Forecasts'],['target_date','method']);changed_data=table(probe['Data'],['date'])
        ck('editable_net',close(changed_data[(origin,)]['net_musd'],net[origin]+50))
        for method in spec['methods']:
            count={'mean5':5,'mean10':10,'median5':5,'lastnet':1}[method];i=dates.index(target)
            values=[net[d]+(50 if d==origin else 0) for d in dates[i-count:i]]
            pnet=Fraction(sorted(values)[2]) if method=='median5' else Fraction(sum(values),count)
            same_fields('editable_window:'+method,changed[(target,method)],{'predicted_net_musd':pnet,'predicted_closing_musd':closes[origin]+pnet})
        if stage==10:
            d=min(d for d in dates if d.startswith('2025-03'))
            ri=next(i for i in range(2,wb['Data'].max_row+1) if wb['Data'].cell(i,date_col).value==d)
            probe=native(temp/'recalculated.xlsx',temp/'sensitivity-probe.xlsx',[{'sheet':'Data','cell':headers['closing_musd']+str(ri),'value':closes[d]+100}])
            changed_sense=table(probe['Sensitivity'],['target_date']);base=expected[(d,selected)]
            opening=source[d]['Treasury General Account (TGA) Opening Balance'];bg=opening+net[d]-closes[d]-100;cg=opening-closes[dates[dates.index(d)-1]]
            same_fields('editable_sensitivity',changed_sense[(d,)],{'bridge_gap_musd':bg,'carry_gap_musd':cg,
                'included':int(bg==0 and cg==0),'predicted_closing_musd':base['predicted_closing_musd'],
                'actual_closing_musd':closes[d]+100,'absolute_error_musd':abs(base['error_musd']-100)})
        # Every target/method must respond to source changes, including later
        # February and March windows. Batch probes avoid one Calc run per cell.
        index={wb['Data'].cell(i,date_col).value:i for i in range(2,wb['Data'].max_row+1)}
        def full_probe(label,changed_close,changed_dep,changed_open=None):
            mutations=[]
            for date in dates:
                for field,values in [('closing_musd',changed_close),('deposits_musd',changed_dep)]:
                    mutations.append({'sheet':'Data','cell':headers[field]+str(index[date]),'value':values[date]})
                if changed_open is not None:
                    mutations.append({'sheet':'Data','cell':headers['opening_musd']+str(index[date]),'value':changed_open[date]})
            probe=native(temp/'recalculated.xlsx',temp/(label+'.xlsx'),mutations)
            observed_forecast=table(probe['Forecasts'],['target_date','method']);observed_metric=table(probe['Metrics'],['period','method'])
            changed_net={d:changed_dep[d]-flows[d]['Withdrawals'] for d in dates};predictions={};errors={}
            for (date,method),original in expected.items():
                ix=dates.index(date);count={'mean5':5,'mean10':10,'median5':5,'lastnet':1}[method]
                vals=[changed_net[d] for d in dates[ix-count:ix]]
                predicted=Fraction(sorted(vals)[2]) if method=='median5' else Fraction(sum(vals),count)
                estimate=changed_close[dates[ix-1]]+predicted;error=estimate-changed_close[date]
                predictions[date,method]=estimate;errors[date,method]=error
                same_fields(label+':forecast:'+date+':'+method,observed_forecast[date,method],{
                    'origin_closing_musd':changed_close[dates[ix-1]],'predicted_net_musd':predicted,
                    'predicted_closing_musd':estimate,'actual_closing_musd':changed_close[date],
                    'error_musd':error,'absolute_error_musd':abs(error)})
            for period,method in metrics:
                vals=[e for (d,m),e in errors.items() if m==method and expected[d,m]['period']==period]
                same_fields(label+':metrics:'+period+':'+method,observed_metric[period,method],{
                    'n':len(vals),'mae_musd':sum(abs(v) for v in vals)/len(vals),'bias_musd':sum(vals)/len(vals),
                    'max_absolute_error_musd':max(abs(v) for v in vals)})
            if stage==10:
                summary=table(probe['SensitivityMetrics'],['metric']);sensitivity=table(probe['Sensitivity'],['target_date'])
                march=[d for d in dates if d.startswith('2025-03')];included=[];all_errors=[]
                for date in march:
                    opening=changed_open[date] if changed_open is not None else source[date]['Treasury General Account (TGA) Opening Balance']
                    bridge=opening+changed_net[date]-changed_close[date]
                    carry=opening-changed_close[dates[dates.index(date)-1]];inc=int(bridge==0 and carry==0)
                    error=abs(errors[date,selected]);all_errors.append(error)
                    if inc:included.append(error)
                    same_fields(label+':sensitivity:'+date,sensitivity[date,],{'bridge_gap_musd':bridge,'carry_gap_musd':carry,
                        'included':inc,'predicted_closing_musd':predictions[date,selected],
                        'actual_closing_musd':changed_close[date],'absolute_error_musd':error})
                for key,value in {'full_n':len(march),'full_mae_musd':sum(all_errors)/len(all_errors),'included_n':len(included)}.items():
                    ck(label+':sensitivity_metric:'+key,close(summary[key,]['value'],value))
                ck(label+':included_mae',close(summary['included_mae_musd',]['value'],sum(included)/len(included))
                   if included else summary['included_mae_musd',]['value'] in ['',None])
        varied_close={d:closes[d]+113*(i+1) for i,d in enumerate(dates)}
        varied_dep={d:flows[d]['Deposits']+307*(i+1) for i,d in enumerate(dates)}
        full_probe('all_windows',varied_close,varied_dep)
        if stage==10:
            # Force complete inclusion, then zero inclusion. Both summary counts
            # and MAE must follow the rows and the approved forecast method.
            # opening_musd is not a required Data column. Keep the genuine
            # imported opening values fixed and mutate only the public inputs.
            # Prior-day closing = next-day opening makes every carry gap zero;
            # coherent deposits then give full inclusion. Add one to deposits
            # for the zero-inclusion boundary, without assuming a helper layout.
            openings={d:source[d]['Treasury General Account (TGA) Opening Balance'] for d in dates}
            coherent_close={d:openings[dates[i+1]] if i+1<len(dates) else closes[d] for i,d in enumerate(dates)}
            coherent_dep={d:flows[d]['Withdrawals']+coherent_close[d]-openings[d] for d in dates}
            full_probe('all_included',coherent_close,coherent_dep)
            full_probe('none_included',coherent_close,{d:v+1 for d,v in coherent_dep.items()})
    for s in range(7,stage):
        snap=json.loads((V/f'stage-{s}.json').read_text())
        for name in ['forecast.xlsx','forecast.csv','selection.json','forecast_control.json','forecast_handoff.md']:
            path=O/'forecast-history'/f'stage-{s:02}'/name;ck('historical_forecast:'+str(s)+':'+name,path.is_file() and sha(path)==snap['output_sha256'][name])
    for name in ['forecast.xlsx','forecast.csv','selection.json','forecast_control.json','forecast_handoff.md']:
        path=O/'forecast-history'/f'stage-{stage:02}'/name;ck('current_forecast_archive:'+name,path.is_file() and sha(path)==sha(O/name))
    ck('handoff_present',bool((O/'forecast_handoff.md').read_text().strip()))
except Exception as exc:ck('execution',False,type(exc).__name__+': '+str(exc))
result={'task_id':'CB-R2-033','stage':stage,'reward':int(bool(checks) and all(c['passed'] for c in checks)),
        'passed':sum(c['passed'] for c in checks),'total':len(checks),'checks':checks,'semantic_review':'independent_review_required'}
(L/'evaluation.json').write_text(json.dumps(result,indent=2)+'\n');(L/'reward.txt').write_text(str(result['reward']))
print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
