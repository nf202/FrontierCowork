"""Exercise user edits through real Calc and the submitted refresh interface."""
import hashlib,json,shutil,sqlite3,tempfile
from pathlib import Path
from expected import estimates,scenario_summary
from cross_check import native_tables,verify_docx_numbers
from native_check import native_artifacts

def read(path):return json.loads(Path(path).read_text())
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def probe_rows(rows):
    values=[dict(r['values']) for r in rows]
    for row in values:
        for field in ['sites','members']:
            if isinstance(row.get(field),str):row[field]=json.loads(row[field])
    return values

def verify_office(folder,initial,truth,q,label,need,compare,sqlite=False):
    table,rows,doc=native_tables(folder,truth,q)
    compare({table:rows},{table:truth[table]},label+':ods')
    problems=verify_docx_numbers(doc,truth[table],q)
    need(not problems,label+':report_table',problems)
    for ident,valid,detail in native_artifacts(folder,initial/'project',truth,q):need(valid,label+':'+ident,detail)
    need((folder/'report.pdf').is_file() and (folder/'report.pdf').read_bytes().startswith(b'%PDF'),label+':pdf')
    from pdf_check import inspect_pdf
    valid,detail=inspect_pdf(folder/'report.pdf');need(valid,label+':pdf_opens_and_renders',detail)
    if sqlite:
        con=sqlite3_module_connect(folder/'analysis.sqlite')
        rs=[dict(row) for row in con.execute('SELECT * FROM summary')];con.close()
        for row in rs:
            if isinstance(row.get('sites'),str):row['sites']=json.loads(row['sites'])
        compare({table:rs},{table:truth[table]},label+':sqlite')

def sqlite3_module_connect(path):
    con=sqlite3.connect('file:'+str(path)+'?mode=ro',uri=True);con.row_factory=sqlite3.Row;return con

def source_formula_check(folder,q,exp,label,safe_run,need,compare):
    """Recalculate declared Source-to-Summary dependencies in real Calc."""
    try:
        with tempfile.TemporaryDirectory(prefix='f20_source_formula_',ignore_cleanup_errors=True) as td:
            root=Path(td);source=root/'input';source.mkdir();dest=root/'out';shutil.copytree(folder,dest)
            helper=root/'_independent_workbook_probe.py';shutil.copy2('/tests/workbook_probe.py',helper);helper.chmod(0o444)
            result=dest/'_independent_source_formula.json'
            mode='move-event' if q=='Q57' else 'edit-flow'
            command=['/usr/bin/python3',str(helper),'--folder',str(dest),'--mode',mode,'--result',str(result)]
            okay=safe_run(source,dest,dest/'pipeline.py',raw_cmd=command)
            need(okay,label+':actual_source_formula_probe')
            if not okay:return
            observed=read(result);before=probe_rows(observed['before']['source']);after=probe_rows(observed['after']['source'])
            if q=='Q57':
                def totals(rows):
                    result=[]
                    for er in exp['station_summary']:
                        selected=[r for r in rows if str(r['station'])==str(er['station'])]
                        result.append({'station':er['station'],'event_count':len(selected),'event_hours':len(set().union(*(set(r['members']) for r in selected)))})
                    return result
                truth=[{k:r[k] for k in ['station','event_count','event_hours']} for r in exp['station_summary']]
                compare({'station_summary':totals(before)},{'station_summary':truth},label+':source_event_aggregates')
                changed={'station_summary':totals(after)}
            else:
                subset=lambda rows:[{k:r[k] for k in ['site','label','flow']} for r in rows]
                compare({'digitized':subset(before)},{'digitized':subset(exp['digitized'])},label+':source_digitized_flows')
                # The original raster tolerance remains in source validation.
                # The declared deterministic conversion must respond precisely.
                expected_rows=[{'site':r['site'],'label':r['label'],'flow':r['flow'],'flow_m3s':r['flow']*.028316846592} for r in after]
                changed={'converted':expected_rows}
            actual={next(iter(changed)):probe_rows(observed['after']['summary'])}
            compare(actual,changed,label+':source_edit_formula_updates')
            if q=='Q59':
                by_key={(str(r['site']),float(r['label'])):r for r in actual['converted']}
                errors=[]
                for row in changed['converted']:
                    result_row=by_key.get((str(row['site']),float(row['label'])),{})
                    try:valid=abs(float(result_row['flow_m3s'])-row['flow_m3s'])<=1e-6
                    except (ValueError,TypeError,KeyError):valid=False
                    if not valid:errors.append([row['site'],row['label']])
                need(not errors,label+':source_edit_exact_SI_conversion',errors)
    except Exception as ex:need(False,label+':source_formula_probe',type(ex).__name__+': '+str(ex))

def check(folder,current_input,initial_input,exp,q,label,safe_run,need,compare):
    if q not in ['Q58','Q63']:return
    folder=Path(folder);current_input=Path(current_input);initial_input=Path(initial_input)
    try:
        if q=='Q58':
            policy=read(current_input/'scenario_policy.json')
            baseline=scenario_summary(exp['site_month'],float(policy['coverage_threshold']),policy['excluded_site'])
            compare(read(folder/'scenario/result.json')['tables'],baseline,label+':scenario_initial')
            verify_office(folder/'scenario',initial_input,baseline,q,label+':scenario_initial',need,compare)
        with tempfile.TemporaryDirectory(prefix='f20_continuation_',ignore_cleanup_errors=True) as td:
            root=Path(td);source=root/'input';shutil.copytree(current_input,source)
            if q=='Q63':(source/'F27/ny_pm25_2023_summer.csv').unlink(missing_ok=True)
            dest=root/'out';shutil.copytree(folder,dest)
            helper=root/'_independent_workbook_probe.py';shutil.copy2('/tests/workbook_probe.py',helper);helper.chmod(0o444)
            target=dest/'scenario' if q=='Q58' else dest
            mode='edit-policy' if q=='Q58' else 'edit-source'
            result=dest/'_independent_edit_observation.json'
            baseline_files={str(p.relative_to(dest)):digest(p) for p in dest.rglob('*') if p.is_file() and p.relative_to(dest).parts[0]!='scenario'} if q=='Q58' else {}
            command=['/usr/bin/python3',str(helper),'--folder',str(target),'--mode',mode,'--result',str(result)]
            okay=safe_run(source,dest,dest/'refresh.py',raw_cmd=command)
            need(okay,label+':actual_calc_'+mode)
            if not okay:return
            observed=read(result)
            if q=='Q58':
                changed=scenario_summary(exp['site_month'],.75,'')
                compare({'scenario_summary':probe_rows(observed['before']['summary'])},baseline,label+':scenario_before_formula')
                compare({'scenario_summary':probe_rows(observed['after']['summary'])},changed,label+':scenario_policy_formula_updates')
                refresh_mode='scenario'
            else:
                source_before=probe_rows(observed['before']['source']);source_after=probe_rows(observed['after']['source'])
                fields=['site','month','coverage','mean']
                subset=lambda rows:[{k:r[k] for k in fields} for r in rows]
                compare({'site_month':subset(source_before)},{'site_month':subset(exp['site_month'])},label+':actual_upstream_source_values')
                changed=estimates(source_after,[.75,.90]);refresh_mode='workbook'
                compare({'estimates':probe_rows(observed['after']['summary'])},{'estimates':changed['estimates']},label+':source_edit_formula_updates')
                need(changed!= {k:exp[k] for k in ['estimates','contrasts']},label+':source_edit_has_real_analytical_effect')
            refresh_source=documented_refresh_input(source,dest,refresh_mode) if q=='Q63' else source
            command=['/usr/bin/python3',str(dest/'refresh.py'),'--input-dir',str(refresh_source),'--output-dir',str(dest),'--mode',refresh_mode]
            okay=safe_run(source,dest,dest/'refresh.py',raw_cmd=command)
            need(okay,label+':refresh_edited_workbook')
            if not okay:return
            compare(read(target/'result.json')['tables'],changed,label+':refreshed_edited_result')
            verify_office(target,initial_input,changed,q,label+':refreshed_edited_native',need,compare,sqlite=(q=='Q63'))
            if q=='Q58':need(all((dest/name).is_file() and digest(dest/name)==value for name,value in baseline_files.items()),label+':scenario_keeps_baseline_bytes')
            first=read(target/'result.json')['tables']
            okay=safe_run(source,dest,dest/'refresh.py',raw_cmd=command)
            need(okay,label+':repeat_workbook_refresh')
            if okay:compare(read(target/'result.json')['tables'],changed,label+':repeat_workbook_result')
    except Exception as ex:need(False,label+':workbook_continuation',type(ex).__name__+': '+str(ex))

def documented_refresh_input(source,dest,mode):
    """Honor a documented choice of current workbook vs original input folder.

    Only two already-exposed directories are selectable; README shell commands
    are never executed. Undocumented invocations retain the original default.
    """
    import shlex
    source=Path(source);dest=Path(dest);readme=dest/'README.md'
    if not readme.exists():return source
    body=readme.read_text().replace('\\\n',' ')
    def option(tokens,name):
        for i,t in enumerate(tokens):
            if t==name and i+1<len(tokens):return tokens[i+1]
            if t.startswith(name+'='):return t[len(name)+1:]
        return None
    for line in body.splitlines():
        try:tokens=shlex.split(line.strip())
        except ValueError:continue
        if len(tokens)<2 or tokens[0] not in ['python','python3','/usr/bin/python3'] or Path(tokens[1]).name!='refresh.py':continue
        if option(tokens,'--mode')!=mode:continue
        value=option(tokens,'--input-dir')
        if not value:return source
        if value.startswith('/work/'):
            candidate=dest.parent/value[len('/work/'):]
        else:
            anchor=dest if Path(tokens[1])==Path('refresh.py') else dest.parent
            candidate=anchor/value
        if candidate.resolve()==dest.resolve():return dest
        if candidate.resolve()==source.resolve():return source
    return source
