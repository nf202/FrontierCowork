"""Author reference: USGS daily JSON -> SQL calendar/months -> Calc -> Writer."""
from pathlib import Path
from datetime import date,timedelta
import argparse,html,json,math,shutil,sqlite3
import uno
from com.sun.star.awt import Rectangle
from com.sun.star.text.TextContentAnchorType import AS_CHARACTER
from office_common import Office,prop,dump,sha,csvwrite

SITES=['01646500','05586100','09380000']
MONTH_FIELDS=['site','water_year','month','valid_days','natural_days','mean_cfs','sum_cfs','coverage','comparable','estimated_days']
YEAR_FIELDS=['site','water_year','valid_days','natural_days','day_weighted_mean_cfs','equal_month_mean_cfs','observed_volume_ft3','coverage','low_coverage_months','estimated_days']
REPORT_HEADERS={'site':'Site','water_year':'WY','valid_days':'Valid days','natural_days':'Calendar days','day_weighted_mean_cfs':'Daily weighted mean (cfs)','equal_month_mean_cfs':'Equal month mean (cfs)','observed_volume_ft3':'Observed volume (ft³)','coverage':'Coverage','low_coverage_months':'Low coverage months','estimated_days':'Estimated days'}

def records(inp):
    source=inp/'F26/discharge_2020_2023.json';doc=json.loads(source.read_text());rows=[];evidence=[]
    for si,series in enumerate(doc['value']['timeSeries']):
        site=series['sourceInfo']['siteCode'][0]['value']
        if site not in SITES:continue
        if series['variable']['variableCode'][0]['value']!='00060' or series['variable']['unit']['unitCode']!='ft3/s':raise ValueError('unexpected USGS variable/unit')
        sentinel=float(series['variable'].get('noDataValue',-999999))
        for gi,group in enumerate(series['values']):
            for ri,r in enumerate(group['value']):
                locator=f'/value/timeSeries/{si}/values/{gi}/value/{ri}'
                try:day=date.fromisoformat(r['dateTime'][:10]).isoformat()
                except (TypeError,KeyError,ValueError):day=None
                try:
                    value=float(r['value'])
                    if not math.isfinite(value) or value==sentinel:raise ValueError()
                except (ValueError,KeyError,TypeError):value=None
                quality=r.get('qualifiers',[])
                rows.append((site,si,gi,ri,locator,str(r.get('dateTime','')),str(r.get('value','')),json.dumps(quality),day,value,int('A' in quality),int('e' in quality)))
            evidence.append({'claim_id':site+'_'+str(gi),'site':site,'claim':'Original daily discharge rows; local calendar dates, signed values and quality retained','source_ref':'input/F26/discharge_2020_2023.json','locator':f'/value/timeSeries/{si}/values/{gi}/value','extracted_value':len(group['value']),'unit':'daily records','time':'2020–2023 source; analysis WY2021–2023','supports':'daily, monthly and annual estimates','fact_or_inference':'fact'})
    # Supplemental daily fact, found by date so shuffled controls remain traceable.
    for si,series in enumerate(doc['value']['timeSeries']):
        for gi,group in enumerate(series['values']):
            for ri,r in enumerate(group['value']):
                if series['sourceInfo']['siteCode'][0]['value']=='01646500' and r['dateTime'][:10]=='2020-10-01':
                    evidence.append(dict(claim_id='sample_daily_value',site='01646500',claim='Original daily discharge',source_ref='input/F26/discharge_2020_2023.json',locator=f'/value/timeSeries/{si}/values/{gi}/value/{ri}/value',extracted_value=r['value'],unit='cfs',time='WY2021',supports='Calendar and source audit',fact_or_inference='fact'))
    metadata=json.loads((inp/'F26/site_metadata.json').read_text())
    for i,station in enumerate(metadata):
        site=station['sourceInfo']['siteCode'][0]['value']
        evidence.append(dict(claim_id='metadata_'+site,site=site,claim='Public station name',source_ref='input/F26/site_metadata.json',locator=f'/{i}/sourceInfo/siteName',extracted_value=station['sourceInfo']['siteName'],unit='',time='',supports='Station identification',fact_or_inference='fact'))
    return rows,evidence

def database(inp,out,include_estimated):
    p=out/'analysis.sqlite';p.unlink(missing_ok=True);db=sqlite3.connect(p);db.row_factory=sqlite3.Row
    db.executescript('''CREATE TABLE raw_records(site TEXT,series_index INTEGER,group_index INTEGER,source_index INTEGER,locator TEXT,raw_datetime TEXT,raw_value TEXT,qualifiers_json TEXT,date TEXT,value REAL,approved INTEGER,estimated INTEGER,PRIMARY KEY(series_index,group_index,source_index));
CREATE TABLE policy(include_estimated INTEGER);
CREATE TABLE calendar(site TEXT,date TEXT,water_year INTEGER,month INTEGER,PRIMARY KEY(site,date));''')
    raw,evidence=records(inp);db.executemany('INSERT INTO raw_records VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',raw);db.execute('INSERT INTO policy VALUES (?)',(include_estimated,))
    rows=[];day=date(2020,10,1)
    while day<date(2023,10,1):
        rows.extend((site,day.isoformat(),day.year+(day.month>=10),day.month) for site in SITES);day+=timedelta(days=1)
    db.executemany('INSERT INTO calendar VALUES (?,?,?,?)',rows)
    db.executescript('''CREATE VIEW daily AS
WITH raw AS (SELECT site,date,COUNT(*) n,MAX(value) value,MIN(approved) approved,MAX(estimated) estimated FROM raw_records WHERE date IS NOT NULL GROUP BY site,date),
audit AS (SELECT c.*,COALESCE(r.n,0) source_count,r.value raw_cfs,COALESCE(r.estimated,0) estimated,
CASE WHEN r.n IS NULL THEN 'missing' WHEN r.n!=1 THEN 'duplicate' WHEN r.value IS NULL THEN 'invalid_value' WHEN r.approved!=1 THEN 'unapproved' WHEN r.estimated=1 AND policy.include_estimated=0 THEN 'estimated_excluded' ELSE 'valid' END status
FROM calendar c LEFT JOIN raw r USING(site,date),policy)
SELECT *,CASE WHEN status='valid' THEN raw_cfs ELSE NULL END flow_cfs FROM audit;
CREATE VIEW monthly AS SELECT site,water_year,month,COUNT(flow_cfs) valid_days,COUNT(*) natural_days,AVG(flow_cfs) mean_cfs,COALESCE(SUM(flow_cfs),0) sum_cfs,1.0*COUNT(flow_cfs)/COUNT(*) coverage,CASE WHEN 1.0*COUNT(flow_cfs)/COUNT(*)>=0.9 THEN 1 ELSE 0 END comparable,SUM(CASE WHEN status='valid' AND estimated=1 THEN 1 ELSE 0 END) estimated_days FROM daily GROUP BY site,water_year,month;
CREATE VIEW annual AS SELECT site,water_year,SUM(valid_days) valid_days,SUM(natural_days) natural_days,SUM(sum_cfs)/NULLIF(SUM(valid_days),0) day_weighted_mean_cfs,AVG(mean_cfs) equal_month_mean_cfs,SUM(sum_cfs)*86400.0 observed_volume_ft3,1.0*SUM(valid_days)/SUM(natural_days) coverage,SUM(CASE WHEN comparable=0 THEN 1 ELSE 0 END) low_coverage_months,SUM(estimated_days) estimated_days FROM monthly GROUP BY site,water_year;
''')
    db.commit();tables={name:[dict(r) for r in db.execute('SELECT * FROM '+name+' ORDER BY site,'+('date' if name=='daily' else 'water_year,month' if name=='monthly' else 'water_year'))] for name in ['daily','monthly','annual']};db.close();csvwrite(out/'evidence.csv',evidence,list(evidence[0]));return tables

def sheet(doc,name,rows,fields):
    if not doc.Sheets.hasByName(name):doc.Sheets.insertNewByName(name,doc.Sheets.Count)
    s=doc.Sheets.getByName(name);s.clearContents(1023)
    values=[tuple(fields)]+[tuple('' if r.get(k) is None else r[k] for k in fields) for r in rows]
    s.getCellRangeByPosition(0,0,len(fields)-1,len(values)-1).setDataArray(tuple(values));s.getCellRangeByPosition(0,0,len(fields)-1,0).CharWeight=150
    for i in range(len(fields)):s.Columns.getByIndex(i).Width=3600
    return s

def workbook(office,out,tables,include_estimated):
    path=out/'analysis.ods';doc=office.load(path) if path.exists() else office.load('private:factory/scalc')
    sheet(doc,'Parameters',[{'parameter':'include_estimated','value':include_estimated}],['parameter','value'])
    sheet(doc,'Daily',tables['daily'],list(tables['daily'][0]));months=sheet(doc,'Monthly',tables['monthly'],MONTH_FIELDS)
    summary=sheet(doc,'Annual',[{'site':r['site'],'water_year':r['water_year']} for r in tables['annual']],YEAR_FIELDS)
    for rr,row in enumerate(tables['annual'],2):
        indices=[i+2 for i,r in enumerate(tables['monthly']) if (r['site'],r['water_year'])==(row['site'],row['water_year'])];start,end=min(indices),max(indices)
        formulas={2:f'=SUM(Monthly.D{start}:D{end})',3:f'=SUM(Monthly.E{start}:E{end})',4:f'=IF(C{rr}=0;"";SUM(Monthly.G{start}:G{end})/C{rr})',5:f'=IF(COUNT(Monthly.F{start}:F{end})=0;"";AVERAGE(Monthly.F{start}:F{end}))',6:f'=SUM(Monthly.G{start}:G{end})*86400',7:f'=C{rr}/D{rr}',8:f'=COUNTIF(Monthly.I{start}:I{end};0)',9:f'=SUM(Monthly.J{start}:J{end})'}
        for col,formula in formulas.items():summary.getCellByPosition(col,rr-1).Formula=formula
    if not doc.Sheets.hasByName('Seasonal charts'):doc.Sheets.insertNewByName('Seasonal charts',doc.Sheets.Count)
    charts=doc.Sheets.getByName('Seasonal charts')
    for name in list(charts.Charts.ElementNames):charts.Charts.removeByName(name)
    order=[10,11,12,1,2,3,4,5,6,7,8,9]
    charts.getCellRangeByName('A1').String='Monthly mean cfs; Oct–Sep. See SVG for coverage flags and gaps. Scales vary by station.'
    for index,site in enumerate(SITES):
        start=index*15
        months.getCellRangeByPosition(11,start,14,start).setDataArray((('Month','WY2021','WY2022','WY2023'),))
        for j,month in enumerate(order):
            months.getCellByPosition(11,start+j+1).String=str(month)
            for col,wy in enumerate([2021,2022,2023],12):
                source_row=next(i+2 for i,r in enumerate(tables['monthly']) if r['site']==site and r['water_year']==wy and r['month']==month)
                months.getCellByPosition(col,start+j+1).Formula=f'=IF(ISNUMBER(F{source_row});F{source_row};NA())'
        rect=Rectangle();rect.X=0;rect.Y=1500+index*8500;rect.Width=18000;rect.Height=7800
        rng=months.getCellRangeByPosition(11,start,14,start+12).RangeAddress
        charts.Charts.addNewByName('Seasonality_'+site,rect,(rng,),True,True)
        chart=charts.Charts.getByName('Seasonality_'+site).EmbeddedObject
        chart.setDiagram(chart.createInstance('com.sun.star.chart.LineDiagram'))
        chart.HasMainTitle=True;chart.Title.String=site+' monthly mean (cfs), Oct–Sep';chart.HasLegend=True
        for row,color in enumerate([0x1864ab,0xc25400,0x2b8a3e]):chart.Diagram.getDataRowProperties(row).LineColor=color
    doc.calculateAll();doc.storeAsURL(path.as_uri(),(prop('FilterName','calc8'),prop('Overwrite',True)));doc.close(True)
    doc=office.load(path);annual=doc.Sheets.getByName('Annual').getCellRangeByName('A2:J10').getDataArray();monthly=doc.Sheets.getByName('Monthly').getCellRangeByName('A2:J109').getDataArray()
    def clean(rows,fields):return [{k:(None if v=='' else v) for k,v in zip(fields,row)} for row in rows]
    result={'annual':clean(annual,YEAR_FIELDS),'monthly':clean(monthly,MONTH_FIELDS)};doc.close(True);return result

def figure(out,monthly):
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1050" height="570" viewBox="0 0 1050 570">','<rect width="1050" height="570" fill="white"/>','<text x="30" y="27" font-size="21">Monthly mean discharge, by water year (ft³/s)</text>']
    colors={2021:'#1864ab',2022:'#c25400',2023:'#2b8a3e'};order=[10,11,12,1,2,3,4,5,6,7,8,9]
    for i,site in enumerate(SITES):
        top=50+i*165;records=[r for r in monthly if r['site']==site];maxv=max([abs(r['mean_cfs']) for r in records if r['mean_cfs'] is not None]+[1])*1.1
        hasnegative=any(r['mean_cfs'] is not None and r['mean_cfs']<0 for r in records);low=-maxv if hasnegative else 0
        y=lambda v:top+120-(v-low)/(maxv-low)*110
        parts.append(f'<text x="20" y="{top+20}" font-size="16">{site}</text>')
        parts.append(f'<line x1="150" y1="{y(0):.2f}" x2="980" y2="{y(0):.2f}" stroke="#aaa"/>')
        for wy,color in colors.items():
            points=[]
            for j,month in enumerate(order):
                r=next(x for x in records if int(x['water_year'])==wy and int(x['month'])==month);x=155+j*73
                if r['mean_cfs'] is None:
                    if len(points)>1:parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="2"/>')
                    points=[];continue
                cy=y(r['mean_cfs']);points.append(f'{x},{cy:.3f}');fill=color if r['comparable'] else 'white'
                parts.append(f'<circle cx="{x}" cy="{cy:.3f}" r="3.5" fill="{fill}" stroke="{color}"><title>{site} WY{wy} month {month}: {r["mean_cfs"]}; coverage {r["coverage"]}</title></circle>')
            if len(points)>1:parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="2"/>')
        for j,month in enumerate(order):parts.append(f'<text x="{150+j*73}" y="{top+146}" font-size="12">{month}</text>')
        parts.append(f'<text x="150" y="{top+10}" font-size="11">axis: {low:.0f} to {maxv:.0f}; panel-specific scale</text>')
    parts+=['<text x="150" y="563" font-size="13">Blue WY2021; orange WY2022; green WY2023. Open circles: coverage &lt;90%; gaps: no valid days.</text>','</svg>'];(out/'seasonality.svg').write_text('\n'.join(parts))

def conclusions(saved):
    lines=[]
    for site in SITES:
        peaks=[];parts=[]
        for wy in [2021,2022,2023]:
            rows=[r for r in saved['monthly'] if r['site']==site and int(r['water_year'])==wy]
            eligible=[r for r in rows if r['mean_cfs'] is not None and r['comparable']]
            empty=sum(r['mean_cfs'] is None for r in rows)
            low=sum(not r['comparable'] for r in rows)
            if eligible:
                peak=max(eligible,key=lambda r:r['mean_cfs']);peaks.append(int(peak['month']))
                parts.append(f"WY{wy}: highest comparable monthly mean in month {int(peak['month'])} ({peak['mean_cfs']:,.0f} cfs); {low} low-coverage months, {empty} empty months")
            else:parts.append(f"WY{wy}: no comparable month; seasonal peak cannot be assessed ({empty} empty months)")
        stable=len(peaks)==3 and len(set(peaks))==1
        judgment='The peak month is consistent within these three years.' if stable else 'A single stable peak month is not established across these years.'
        lines.append(site+': '+ '; '.join(parts)+'. '+judgment+' This compares eligible months only; excluded low-coverage months may alter the full-year pattern.')
    lines.append('Follow-up recommendation: pursue a longer multi-year comparison of seasonal timing at these sites, checking coverage and estimated-value sensitivity first. The three-year curves motivate that question but do not establish a stable long-term regime; causal explanation would require independent precipitation and management evidence. Where no comparable months remain, restore coverage before interpreting timing.')
    return lines

def writer(office,out,saved,include_estimated):
    doc=office.load('private:factory/swriter');text=doc.Text;c=text.createTextCursor();c.CharFontName='Liberation Sans';c.CharHeight=17;text.insertString(c,'Water-year seasonality research brief\n',False);c.CharHeight=10
    estimated=sum(r['estimated_days'] for r in saved['annual']);low=sum(r['low_coverage_months'] for r in saved['annual'])
    text.insertString(c,f'USGS three-station daily discharge. WY2021–2023; include_estimated={include_estimated}. Approved A records required; e records '+('included' if include_estimated else 'excluded')+f'; signed R values retained. Included estimated days: {int(estimated)}; monthly cells below90% coverage: {int(low)}.\n\n',False)
    for line in conclusions(saved):text.insertString(c,line+'\n\n',False)
    groups=[['site','water_year','valid_days','day_weighted_mean_cfs','equal_month_mean_cfs'],['site','water_year','natural_days','coverage','low_coverage_months','estimated_days','observed_volume_ft3']]
    for reportfields in groups:
        table=doc.createInstance('com.sun.star.text.TextTable');table.initialize(10,len(reportfields));text.insertTextContent(c,table,False)
        for ri,row in enumerate([[REPORT_HEADERS[k] for k in reportfields]]+[[str(r[k]) if k=='site' else '' if r[k] is None else f'{r[k]:.2f}' if 'mean' in k else f'{r[k]:.3f}' if k=='coverage' else f'{r[k]:.4e}' if k=='observed_volume_ft3' else str(int(r[k])) for k in reportfields] for r in saved['annual']]):
            for ci,value in enumerate(row):
                cell=table.getCellByPosition(ci,ri);cell.String=value;tc=cell.createTextCursor();tc.gotoStart(False);tc.gotoEnd(True);tc.CharFontName='Liberation Sans';tc.CharHeight=9
        c.gotoEnd(False);c.CharHeight=9;text.insertString(c,'\n',False)
    c.gotoEnd(False);c.CharHeight=9;text.insertString(c,'\nAnnual daily-weighted mean = sum of valid daily flows / valid days. Equal-month mean averages only nonempty months and is a diagnostic, not the annual estimate. Monthly means below90% coverage are retained and flagged; missing days are never filled with zero.\n',False)
    graphic=doc.createInstance('com.sun.star.text.TextGraphicObject');graphic.AnchorType=AS_CHARACTER;graphic.GraphicURL=(out/'seasonality.svg').as_uri();graphic.Width=17000;graphic.Height=9229;text.insertTextContent(c,graphic,False)
    c.gotoEnd(False);c.CharHeight=9;text.insertString(c,'\nEach water year begins October1 of the previous year. All three selected water years have365 natural days; leap day2020-02-29 is outside scope. Observed volume is sum(valid daily cfs)×86400 ft³ and excludes unobserved days. For a year with no valid days, a zero observed sum does not mean zero river flow or zero true annual volume. Tables are read from saved Calc; curves use the same Monthly table with independent panel scales. Data support descriptive seasonality, not causal attribution or generalization beyond these sites/years. Source: F26/discharge_2020_2023.json, original row pointers in evidence.csv and raw JSON; derived CSV does not override JSON.\n',False)
    doc.storeAsURL((out/'report.docx').as_uri(),(prop('FilterName','Office Open XML Text'),prop('Overwrite',True)));doc.storeToURL((out/'report.pdf').as_uri(),(prop('FilterName','writer_pdf_Export'),prop('Overwrite',True)));doc.close(True)

def run(inp,out,refresh):
    out.mkdir(parents=True,exist_ok=True)
    with Office() as office:
        include=int(json.loads((inp/'project_policy.json').read_text())['include_estimated'])
        if refresh:
            doc=office.load(out/'analysis.ods');include=doc.Sheets.getByName('Parameters').getCellRangeByName('B2').Value;doc.close(True)
        if include not in [0,1]:raise ValueError('include_estimated must be0 or1')
        include=int(include);tables=database(inp,out,include);saved=workbook(office,out,tables,include);figure(out,saved['monthly']);writer(office,out,saved,include)
    dump(out/'result.json',{'policy':{'include_estimated':include},'tables':tables})
    for name in ['monthly','annual']:csvwrite(out/(name+'.csv'),saved[name],MONTH_FIELDS if name=='monthly' else YEAR_FIELDS)
    dump(out/'bindings.json',{'parameters':{'include_estimated':{'sheet':'Parameters','cell':'B2'}},'annual':{'sheet':'Annual','range':'A1:J10'},'monthly':{'sheet':'Monthly','range':'A1:J109'},'report_headers':REPORT_HEADERS})
    dump(out/'lineage.json',{'direction':['raw USGS JSON','SQLite raw_records -> calendar -> daily -> monthly -> annual','Calc Monthly -> Annual native formulas','Writer tables read from saved Calc -> PDF'],'include_estimated':include,'input_sha256':{'F26/discharge_2020_2023.json':sha(inp/'F26/discharge_2020_2023.json')},'workbook_sha256':sha(out/'analysis.ods'),'database_sha256':sha(out/'analysis.sqlite')})
    source=Path(__file__).resolve()
    for name in ['pipeline.py','refresh.py']:
        if source!=out/name:shutil.copyfile(source,out/name)
    if source.parent/'office_common.py'!=out/'office_common.py':shutil.copyfile(source.parent/'office_common.py',out/'office_common.py')
    (out/'README.md').write_text('Build: /usr/bin/python3 pipeline.py --input-dir DIR --output-dir DIR. Edit Parameters.B2 include_estimated (0 or1) in native ODS, save, and run /usr/bin/python3 refresh.py --input-dir DIR --output-dir DIR --refresh. Annual A1:J10 formulas use Monthly A1:J109. Keep office_common.py. Original JSON is authoritative; CSV is a derived convenience snapshot. Month order is water-year Oct–Sep in the SVG. Never infer missing-day volume.\n')
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--input-dir',required=True,type=Path);ap.add_argument('--output-dir',required=True,type=Path);ap.add_argument('--refresh',action='store_true');a=ap.parse_args();run(a.input_dir.resolve(),a.output_dir.resolve(),a.refresh)
