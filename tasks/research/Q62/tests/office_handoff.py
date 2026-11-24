"""Real native handoff checks for v5; no dependence on an author's output layout."""
from pathlib import Path
import json,shutil,tempfile,zipfile,statistics,re,csv,hashlib
from collections import Counter
from cross_check import native_tables,verify_docx_numbers
from native_check import native_artifacts,expected_map,compare_pairs,observed_categories,N
from lxml import etree as ET

def read(p):return json.loads(Path(p).read_text())
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def note_texts(folder):
    with zipfile.ZipFile(Path(folder)/'analysis.ods') as z:
        root=ET.fromstring(z.read('content.xml'))
    return root.xpath('//t:table[@t:name="Notes"]//t:table-cell/text:p//text()',namespaces=N)
def canonical_quarter(value):
    from semantic_keys import canonical_quarter_2023
    return canonical_quarter_2023(value)
def source_truth(q,rows):
    if q=='Q60':
        result=[]
        for r in rows:
            start,end=r.get('start'),r.get('end');valid=isinstance(start,(float,int)) and isinstance(end,(float,int))
            result.append({k:r.get(k) for k in ['geo','metric','start_year','end_year','start','end']}|{'delta_pp':end-start if valid else None,'relative_pct':100*(end-start)/start if valid and start else None,'rank':None})
        for r in result:
            if r['delta_pp'] is not None:r['rank']=1+sum(x['delta_pp'] is not None and x['delta_pp']>r['delta_pp'] for x in result)
        return {'summary':result}
    # grader_fix_20261123: expected events carry only the published schema fields (id,quarter,mag,depth).
    # Extra provenance columns a solver adds to its Source sheet (e.g. time) are allowed extra fields and
    # must not become required keys of result.tables.events.
    events=[{'id':r.get('id'),'quarter':canonical_quarter(r['quarter']),'mag':r.get('mag'),'depth':r.get('depth')} for r in rows];quarters=[]
    for quarter in ['2023Q1','2023Q2','2023Q3','2023Q4']:
        selected=[r for r in events if r['quarter']==quarter]
        quarters.append({'quarter':quarter,'count':len(selected),'mean_mag':statistics.mean(r['mag'] for r in selected) if selected else None,'median_depth':statistics.median(r['depth'] for r in selected) if selected else None})
    return {'events':events,'quarterly':quarters}
def cached_office(folder,initial,expected,q,label,need,compare):
    table,rows,document=native_tables(folder,expected,q)
    compare({table:rows},{table:expected[table]},label+':ods_values')
    problems=verify_docx_numbers(document,expected[table],q)
    need(not problems,label+':report_table',problems)
    for ident,valid,detail in native_artifacts(folder,initial/'project',expected,q):need(valid,label+':'+ident,detail)
    with zipfile.ZipFile(folder/'analysis.ods') as z:
        root=ET.fromstring(z.read('content.xml'))
    binding=read(folder/'bindings.json');sheet=root.xpath('//t:table[@t:name=$name]',namespaces=N,name=binding['workbook_sheet'])
    need(bool(sheet and sheet[0].xpath('.//t:table-cell/@t:formula',namespaces=N)),label+':summary_contains_formulas')
    initial_notes=Counter(note_texts(initial/'project'));actual_notes=Counter(note_texts(folder))
    need(all(actual_notes[k]>=v for k,v in initial_notes.items()),label+':initial_editor_notes_retained')
    from pdf_check import inspect_pdf
    valid,detail=inspect_pdf(folder/'report.pdf');need(valid,label+':pdf_opens_and_renders',detail)

def check_office(folder,initial,expected,q,label,safe_run,need,compare,program_dir=None,continuation=True):
    folder=Path(folder);initial=Path(initial);program_dir=Path(program_dir or folder)
    try:
        cached_office(folder,initial,expected,q,label,need,compare)
        with tempfile.TemporaryDirectory(prefix='v5_office_',ignore_cleanup_errors=True) as temporary:
            base=Path(temporary);source=base/'input';source.mkdir();dest=base/'out';shutil.copytree(folder,dest)
            helper=base/'office_probe.py';shutil.copy2('/tests/office_probe.py',helper);helper.chmod(0o444)
            mode=('edit-renew' if q=='Q60' else 'edit-mag') if continuation else 'capture'
            command=['/usr/bin/python3',str(helper),'--folder',str(dest),'--mode',mode,'--result',str(dest/'_office_probe.json')]
            okay=safe_run(source,dest,dest/'pipeline.py',raw_cmd=command)
            need(okay,label+':actual_calc_source_probe')
            if not okay:return
            probe=read(dest/'_office_probe.json');table='summary' if q=='Q60' else 'quarterly'
            before=[r['values'] for r in probe['before']['source']];after=[r['values'] for r in probe['after']['source']]
            compare({table:[r['values'] for r in probe['before']['summary']]},{table:expected[table]},label+':real_calc_recalculated_summary')
            keys=['geo','metric','start_year','end_year','start','end'] if q=='Q60' else ['id','quarter','mag','depth']
            source_table='summary' if q=='Q60' else 'events'
            compare({source_table:[{k:r.get(k) for k in keys} for r in before]},
                    {source_table:[{k:r.get(k) for k in keys} for r in expected[source_table]]},label+':real_source_matches_current_version')
            changed=source_truth(q,after)
            formula_fields=['geo','delta_pp','relative_pct','rank'] if q=='Q60' else ['quarter','count','mean_mag']
            subset=lambda rows:[{k:r.get(k) for k in formula_fields} for r in rows]
            compare({table:subset([r['values'] for r in probe['after']['summary']])},{table:subset(changed[table])},label+':source_edit_recalculates_formulas')
            # Observe live chart ranges through the application, then edit a
            # chart input in this throwaway copy to verify the actual binding.
            chart_helper=base/'native_probe.py';shutil.copy2('/tests/native_probe.py',chart_helper);chart_helper.chmod(0o444)
            okay=safe_run(source,dest,dest/'pipeline.py',raw_cmd=['/usr/bin/python3',str(chart_helper),'--folder',str(dest),'--result',str(dest/'_chart_probe.json')])
            need(okay,label+':real_chart_probe')
            if okay:
                chart=read(dest/'_chart_probe.json');cats=observed_categories(chart['baseline']);vals=next(s['values'] for s in chart['baseline']['sequences'] if s['role']=='values-y');newvals=next(s['values'] for s in chart['edited']['sequences'] if s['role']=='values-y')
                errors=compare_pairs(list(zip(cats,vals)),expected_map(changed,q),q);need(not errors,label+':real_chart_values',errors)
                deltas=[float(b)-float(a) for a,b in zip(vals,newvals) if a!=b and a is not None and b is not None]
                need(len(deltas)==1 and abs(deltas[0]-chart['edit_delta'])<1e-8,label+':real_chart_live_edit',deltas)
            if not continuation:return
            # native_probe never stores its diagnostic Summary edit, so the
            # saved project still contains only the declared Source change.
            code=base/'code';shutil.copytree(program_dir,code)
            for p in [code,*code.rglob('*')]:
                if p.is_symlink():raise ValueError('symbolic program dependency')
                p.chmod(0o755 if p.is_dir() else 0o444)
            need((code/'refresh.py').is_file(),label+':refresh_entrypoint')
            if not (code/'refresh.py').is_file():return
            snapshot={str(p.relative_to(dest)):digest(p) for p in dest.rglob('*') if p.is_file()}
            updated=base/'updated';updated.mkdir()
            interpreter='/usr/bin/python3'
            if q=='Q62':
                readme=(code/'README.md').read_text() if (code/'README.md').exists() else ''
                match=re.search(r'(/opt/sqlalchemy(?:14|20)/bin/python)\s+(?:out/)?refresh\.py\b',readme)
                interpreter=match.group(1) if match else '/opt/sqlalchemy20/bin/python'
            command=[interpreter,str(code/'refresh.py'),'--input-dir',str(dest),'--output-dir',str(updated),'--mode','workbook']
            okay=safe_run(dest,updated,code/'refresh.py',raw_cmd=command)
            need(okay,label+':documented_refresh_runs')
            need(snapshot=={str(p.relative_to(dest)):digest(p) for p in dest.rglob('*') if p.is_file()},label+':refresh_preserves_source_project')
            if not okay:return
            cached_office(updated,initial,changed,q,label+':refreshed',need,compare)
            observed=read(updated/'result.json')['tables'];compare({k:observed[k] for k in changed},changed,label+':refreshed_machine_result')
            if (updated/'summary.csv').exists():
                with (updated/'summary.csv').open(newline='',encoding='utf-8-sig') as f:csvrows=list(csv.DictReader(f))
                for row in csvrows:
                    for k,v in row.items():
                        if str(v).strip().lower() in ['','na','n/a','null','none','—','不可估计']:row[k]=None
                compare({table:csvrows},{table:changed[table]},label+':refreshed_csv')
            else:need(False,label+':refreshed_csv','summary.csv missing')
            found=Counter(note_texts(updated));wanted=Counter(probe['after']['notes'])
            need(all(found[k]>=v for k,v in wanted.items()),label+':editor_note_survives_refresh')
    except Exception as error:need(False,label+':office_handoff_structure',type(error).__name__+': '+str(error))

def quarantine_check(folder,source,label,need):
    try:
        codes=lambda value:tuple(sorted({part.strip() for part in str(value).split('|') if part.strip()}))
        with (Path(source)/'F26/discharge.csv').open(newline='',encoding='utf-8-sig') as f:
            expected={(r['site'],r['date'],codes(r['qualifiers'])) for r in csv.DictReader(f) if set(codes(r['qualifiers']))-{'A','e','R'}}
        with (Path(folder)/'quarantine.csv').open(newline='',encoding='utf-8-sig') as f:
            reader=csv.DictReader(f);rows=list(reader);headers=set(reader.fieldnames or [])
        need({'site','date','qualifiers','reason'}<=headers,label+':quarantine_schema')
        actual={(r.get('site'),r.get('date'),codes(r.get('qualifiers'))) for r in rows}
        need(len(rows)==len(actual) and actual==expected and all(str(r.get('reason','')).strip() for r in rows),label+':unknown_rows_quarantined',{'expected_count':len(expected),'actual_count':len(rows)})
    except Exception as error:need(False,label+':quarantine_structure',str(error))
