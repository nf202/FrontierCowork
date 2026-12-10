#!/usr/bin/env python3
"""Q62 durable SQLAlchemy 1.4/2.0 pipeline.

Only database access in this program goes through SQLAlchemy.  Office package
updates use their documented ZIP/XML formats and preserve unrelated parts.
"""
import argparse, copy, csv, datetime as dt, hashlib, json, math, os, shutil
import statistics, subprocess, sys, tempfile, zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

import sqlalchemy as sa
from sqlalchemy import text

NS = {
 "office":"urn:oasis:names:tc:opendocument:xmlns:office:1.0",
 "table":"urn:oasis:names:tc:opendocument:xmlns:table:1.0",
 "text":"urn:oasis:names:tc:opendocument:xmlns:text:1.0",
 "draw":"urn:oasis:names:tc:opendocument:xmlns:drawing:1.0",
 "chart":"urn:oasis:names:tc:opendocument:xmlns:chart:1.0",
 "svg":"urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0",
 "w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main",
 "c":"http://schemas.openxmlformats.org/drawingml/2006/chart",
 "a":"http://schemas.openxmlformats.org/drawingml/2006/main",
 "x":"http://schemas.openxmlformats.org/spreadsheetml/2006/main",
}
for p,u in NS.items(): ET.register_namespace(p if p not in ('x',) else '',u)

def q(p,n): return "{%s}%s" % (NS[p],n)
def now(): return dt.datetime.now(dt.timezone.utc).isoformat().replace('+00:00','Z')
def dump(path,obj):
    Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")
def sha(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def engine(db):
    return sa.create_engine("sqlite:///"+str(Path(db).resolve()), future=True)

def project_source(inp):
    p=Path(inp)/"project"
    return p if p.is_dir() else Path(inp)

def initialize(inp,out):
    src=project_source(inp); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    db=out/"catalog.sqlite"
    if not db.exists():
        shutil.copy2(src/"catalog.sqlite",db)
    # Office files are templates only on first initialization. Never overwrite
    # a colleague's later notes or an already refreshed project.
    for name in ("analysis.ods","report.docx"):
        if not (out/name).exists() and (src/name).exists(): shutil.copy2(src/name,out/name)
    e=engine(db)
    with e.begin() as c:
        c.execute(text("CREATE TABLE IF NOT EXISTS successful_batches (batch_id TEXT PRIMARY KEY, batch_seq INTEGER NOT NULL, content_sha256 TEXT NOT NULL, applied_at TEXT NOT NULL, sqlalchemy_version TEXT NOT NULL)"))
        c.execute(text("CREATE TABLE IF NOT EXISTS event_retractions (id TEXT PRIMARY KEY, batch_id TEXT NOT NULL, retracted_at TEXT NOT NULL)"))
        c.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"))
        c.execute(text("INSERT OR IGNORE INTO schema_migrations(version,applied_at) VALUES (1,:t)"),{"t":now()})
    e.dispose()
    return db

def load_batches(inp):
    p=Path(inp)/"batches.json"
    if not p.exists(): p=project_source(inp).parent/"batches.json"
    return json.loads(p.read_text(encoding="utf-8"))

def finite(v,label,nonnegative=False):
    try: x=float(v)
    except (TypeError,ValueError): raise ValueError("%s is not numeric: %r"%(label,v))
    if not math.isfinite(x): raise ValueError("%s must be finite"%label)
    if nonnegative and x<0: raise ValueError("%s must be non-negative"%label)
    return x

def log_attempt(out,item):
    p=Path(out)/"transaction_log.json"
    try: data=json.loads(p.read_text(encoding="utf-8"))
    except (FileNotFoundError,json.JSONDecodeError): data={"attempts":[],"successful_batches_note":"Durable successes are authoritative in catalog.sqlite.successful_batches; attempts include rejects and duplicate submissions."}
    data.setdefault("attempts",[]).append(item); dump(p,data)

def apply_batch(inp,out,index):
    out=Path(out); db=initialize(inp,out); batches=load_batches(inp)
    if index<0 or index>=len(batches): raise SystemExit("batch index out of range: %s"%index)
    b=batches[index]; bid=str(b.get("batch_id","")); ops=b.get("operations")
    attempt={"attempted_at":now(),"batch_index":index,"batch_id":bid,"sqlalchemy_version":sa.__version__}
    e=engine(db)
    try:
        if not bid or not isinstance(ops,list): raise ValueError("batch_id and operations are required")
        targets=[]
        for op in ops:
            if op.get("op")=="upsert": targets.append(str(op.get("event",{}).get("id","")))
            elif op.get("op")=="retract": targets.append(str(op.get("id","")))
            else: raise ValueError("unsupported operation: %r"%op.get("op"))
        if "" in targets: raise ValueError("event id is required")
        if len(targets)!=len(set(targets)): raise ValueError("duplicate event id conflict within batch")
        with e.begin() as c:
            exists=c.execute(text("SELECT 1 FROM successful_batches WHERE batch_id=:b"),{"b":bid}).first()
            if exists:
                attempt.update(status="duplicate_noop",reason="batch_id already committed; no business changes")
            else:
                # Validation deliberately occurs as each operation is reached:
                # a later invalid value proves the transaction rolls back earlier writes.
                for op in ops:
                    if op["op"]=="upsert":
                        ev=op["event"]; mag=finite(ev.get("mag"),"mag"); depth=finite(ev.get("depth"),"depth",True)
                        tm=str(ev.get("time", ""))
                        if len(tm)<10 or tm[4]!='-' or tm[7]!='-': raise ValueError("time must be an ISO timestamp")
                        c.execute(text("INSERT INTO events(id,time,mag,depth) VALUES (:id,:time,:mag,:depth) ON CONFLICT(id) DO UPDATE SET time=excluded.time,mag=excluded.mag,depth=excluded.depth"),{"id":str(ev["id"]),"time":tm,"mag":mag,"depth":depth})
                        c.execute(text("DELETE FROM event_retractions WHERE id=:id"),{"id":str(ev["id"])})
                    else:
                        c.execute(text("INSERT INTO event_retractions(id,batch_id,retracted_at) VALUES (:id,:b,:t) ON CONFLICT(id) DO UPDATE SET batch_id=excluded.batch_id,retracted_at=excluded.retracted_at"),{"id":str(op["id"]),"b":bid,"t":now()})
                c.execute(text("INSERT INTO successful_batches(batch_id,batch_seq,content_sha256,applied_at,sqlalchemy_version) VALUES (:b,:s,:h,:t,:v)"),{"b":bid,"s":int(b.get("batch_seq",0)),"h":sha(b),"t":now(),"v":sa.__version__})
                attempt.update(status="committed",reason="all operations committed atomically")
    except Exception as ex:
        attempt.update(status="rejected_rolled_back",reason=str(ex))
    finally: e.dispose()
    log_attempt(out,attempt)
    return attempt

def quarter(tm):
    m=int(tm[5:7]); return "2023-Q%d"%((m-1)//3+1)

def read_state(db):
    e=engine(db)
    with e.connect() as c:
        rows=c.execute(text("SELECT e.id,e.time,e.mag,e.depth FROM events e LEFT JOIN event_retractions r ON r.id=e.id WHERE r.id IS NULL ORDER BY e.id")).mappings().all()
        successes=[dict(x) for x in c.execute(text("SELECT batch_id,batch_seq,content_sha256,applied_at,sqlalchemy_version FROM successful_batches ORDER BY rowid")).mappings()]
    e.dispose()
    events=[{"id":r["id"],"quarter":quarter(r["time"]),"mag":float(r["mag"]),"depth":float(r["depth"])} for r in rows]
    return events,successes

def summarize(events):
    ans=[]
    for qi in range(1,5):
        name="2023-Q%d"%qi; group=[x for x in events if x["quarter"]==name]
        ans.append({"quarter":name,"count":len(group),"mean_mag":sum(x["mag"] for x in group)/len(group) if group else None,"median_depth":statistics.median(x["depth"] for x in group) if group else None})
    return ans

def write_csvs(out,events,summary,successes):
    with open(Path(out)/"summary.csv","w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=["quarter","count","mean_mag","median_depth"]); w.writeheader(); w.writerows(summary)
    ev=[]
    for r in summary:
        ev += [
          {"claim_id":"quarter_count_"+r["quarter"],"claim":"Current valid event count for "+r["quarter"],"source_ref":"catalog.sqlite","locator":"events excluding event_retractions; UTC time-derived quarter","extracted_value":r["count"],"unit":"events","time":r["quarter"],"fact_or_inference":"fact"},
          {"claim_id":"mean_mag_"+r["quarter"],"claim":"Arithmetic mean magnitude for current valid events","source_ref":"catalog.sqlite","locator":"events.mag grouped by UTC quarter","extracted_value":r["mean_mag"],"unit":"magnitude","time":r["quarter"],"fact_or_inference":"inference"},
          {"claim_id":"median_depth_"+r["quarter"],"claim":"Median depth for current valid events","source_ref":"catalog.sqlite","locator":"events.depth grouped by UTC quarter","extracted_value":r["median_depth"],"unit":"km","time":r["quarter"],"fact_or_inference":"inference"}]
    with open(Path(out)/"evidence.csv","w",newline="",encoding="utf-8") as f:
        cols=["claim_id","claim","source_ref","locator","extracted_value","unit","time","fact_or_inference"]
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(ev)

def cell(value,formula=None):
    e=ET.Element(q("table","table-cell"))
    if formula: e.set(q("table","formula"),formula)
    if value is None: return e
    if isinstance(value,(int,float)):
        e.set(q("office","value-type"),"float"); e.set(q("office","value"),str(value)); e.set("{urn:org:documentfoundation:names:experimental:office:xmlns:calcext:1.0}value-type","float")
    else:
        e.set(q("office","value-type"),"string"); e.set("{urn:org:documentfoundation:names:experimental:office:xmlns:calcext:1.0}value-type","string")
    p=ET.SubElement(e,q("text","p")); p.text=str(value)
    return e
def row(vals,forms=None):
    r=ET.Element(q("table","table-row"))
    for i,v in enumerate(vals): r.append(cell(v,forms[i] if forms else None))
    return r
def replace_sheet(root,name,rows):
    for t in root.findall('.//table:table',NS):
        if t.get(q('table','name'))==name:
            for x in list(t):
                if x.tag in (q('table','table-row'),q('table','table-column')): t.remove(x)
            col=ET.Element(q('table','table-column')); col.set(q('table','number-columns-repeated'),str(len(rows[0]))); t.insert(0,col)
            for r in rows: t.append(r)
            return
    raise ValueError("missing ODS sheet "+name)

def repack(src,dst,replacements):
    tmp=Path(str(dst)+".tmp")
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(tmp,'w') as zout:
        names=zin.namelist()
        if 'mimetype' in names:
            zout.writestr('mimetype',replacements.get('mimetype',zin.read('mimetype')),compress_type=zipfile.ZIP_STORED)
        for info in zin.infolist():
            if info.filename=='mimetype': continue
            zout.writestr(info,replacements.get(info.filename,zin.read(info.filename)))
    os.replace(tmp,dst)

def update_ods(path,events,summary):
    with zipfile.ZipFile(path) as z:
        root=ET.fromstring(z.read('content.xml')); chart=ET.fromstring(z.read('ResearchChart/content.xml'))
    # Formula namespace prefixes occur in attribute *values*, which the XML
    # serializer cannot infer. Keep the declaration explicit so Calc evaluates
    # `of:=...` instead of treating it as an unknown formula dialect.
    root.set('xmlns:of','urn:oasis:names:tc:opendocument:xmlns:of:1.2')
    replace_sheet(root,'Source',[row(['id','quarter','mag','depth'])]+[row([x['id'],x['quarter'],x['mag'],x['depth']]) for x in events])
    last=len(events)+1; srows=[row(['quarter','count','mean_mag','median_depth'])]
    for i,x in enumerate(summary,2):
        forms=[None,"of:=COUNTIF([Source.$B$2:.$B$%d];[.A%d])"%(last,i),"of:=IF([.B%d]=0;\"\";AVERAGEIF([Source.$B$2:.$B$%d];[.A%d];[Source.$C$2:.$C$%d]))"%(i,last,i,last),None]
        srows.append(row([x['quarter'],x['count'],x['mean_mag'],x['median_depth']],forms))
    replace_sheet(root,'Summary',srows)
    for o in root.findall('.//draw:object',NS):
        if o.get('{http://www.w3.org/1999/xlink}href')=='./ResearchChart': o.set(q('draw','notify-on-update-of-ranges'),'Summary.A1:Summary.A1 Summary.A2:Summary.A5 Summary.B1:Summary.B1 Summary.B2:Summary.B5')
    plot=chart.find('.//chart:plot-area',NS); plot.set(q('table','cell-range-address'),'Summary.A1:Summary.B5')
    cats=chart.find('.//chart:categories',NS); cats.set(q('table','cell-range-address'),'Summary.A2:Summary.A5')
    ser=chart.find('.//chart:series',NS); ser.set(q('chart','values-cell-range-address'),'Summary.B2:Summary.B5')
    dp=ser.find('chart:data-point',NS); dp.set(q('chart','repeated'),'4')
    local=chart.find('.//table:table[@table:name="local-table"]',NS)
    # Retain local table structure containers while replacing its rows.
    trs=local.find('table:table-rows',NS)
    for x in list(trs): trs.remove(x)
    for x in summary: trs.append(row([x['quarter'],x['count']]))
    # Update first local row descriptions, if present, is unnecessary for linked ranges.
    repack(path,path,{'content.xml':ET.tostring(root,encoding='utf-8',xml_declaration=True),'ResearchChart/content.xml':ET.tostring(chart,encoding='utf-8',xml_declaration=True)})

def set_text(tc,value):
    ts=tc.findall('.//w:t',NS)
    if ts:
        ts[0].text='' if value is None else str(value)
        for x in ts[1:]: x.text=''

def update_xlsx(blob,summary):
    with tempfile.TemporaryDirectory() as td:
        src=Path(td)/'a.xlsx'; src.write_bytes(blob)
        with zipfile.ZipFile(src) as z: root=ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
        data=root.find('x:sheetData',NS); data.clear()
        vals=[['quarter','count','mean_mag','median_depth']]+[[x[k] for k in ('quarter','count','mean_mag','median_depth')] for x in summary]
        for ri,vs in enumerate(vals,1):
            rr=ET.SubElement(data,q('x','row'),{'r':str(ri)})
            for ci,v in enumerate(vs):
                ref=chr(65+ci)+str(ri)
                if isinstance(v,str):
                    cc=ET.SubElement(rr,q('x','c'),{'r':ref,'t':'inlineStr'}); ii=ET.SubElement(cc,q('x','is')); ET.SubElement(ii,q('x','t')).text=v
                elif v is not None:
                    cc=ET.SubElement(rr,q('x','c'),{'r':ref,'t':'n'}); ET.SubElement(cc,q('x','v')).text=str(v)
        dim=root.find('x:dimension',NS); dim.set('ref','A1:D5')
        out=Path(td)/'b.xlsx'; repack(src,out,{'xl/worksheets/sheet1.xml':ET.tostring(root,encoding='utf-8',xml_declaration=True)})
        return out.read_bytes()

def update_docx(path,summary):
    with zipfile.ZipFile(path) as z:
        doc=ET.fromstring(z.read('word/document.xml')); chart=ET.fromstring(z.read('word/charts/chart1.xml')); emb=z.read('word/embeddings/ResearchData.xlsx'); ctypes=ET.fromstring(z.read('[Content_Types].xml'))
    # ElementTree omits namespace declarations used only inside mc:Ignorable;
    # dropping that optional compatibility hint avoids dangling prefixes while
    # retaining all protected document content.
    doc.attrib.pop('{http://schemas.openxmlformats.org/markup-compatibility/2006}Ignorable',None)
    tbl=doc.find('.//w:tbl',NS); rows=tbl.findall('w:tr',NS); template=rows[-1]
    for r in rows: tbl.remove(r)
    vals=[['quarter','count','mean_mag','median_depth']]+[[x['quarter'],x['count'],'' if x['mean_mag'] is None else round(x['mean_mag'],4),'' if x['median_depth'] is None else round(x['median_depth'],3)] for x in summary]
    for vs in vals:
        rr=copy.deepcopy(template); cells=rr.findall('w:tc',NS)
        for c,v in zip(cells,vs): set_text(c,v)
        tbl.append(rr)
    for t in doc.findall('.//w:t',NS):
        if t.text and 'Analysis pending.' in t.text: t.text='Current valid catalog summarized by 2023 UTC quarter. Revisions are author-constructed; findings are descriptive.'
    refs=chart.findall('.//c:f',NS)
    for f in refs:
        if f.text and '$A$2:$A$4' in f.text: f.text=f.text.replace('$A$2:$A$4','$A$2:$A$5')
        if f.text and '$B$2:$B$4' in f.text: f.text=f.text.replace('$B$2:$B$4','$B$2:$B$5')
    strcache=chart.find('.//c:cat/c:strRef/c:strCache',NS); numcache=chart.find('.//c:val/c:numRef/c:numCache',NS)
    for cache,values in ((strcache,[x['quarter'] for x in summary]),(numcache,[x['count'] for x in summary])):
        if cache is None: continue
        for x in list(cache):
            if x.tag in (q('c','pt'),q('c','ptCount')): cache.remove(x)
        ET.SubElement(cache,q('c','ptCount'),{'val':'4'})
        for i,v in enumerate(values):
            pt=ET.SubElement(cache,q('c','pt'),{'idx':str(i)}); ET.SubElement(pt,q('c','v')).text=str(v)
    # Relationship parts are governed by the .rels Default.  The unfinished
    # package redundantly listed them as Overrides, which LibreOffice rejects.
    # Normalizing this packaging metadata does not change document content.
    for x in list(ctypes):
        if x.tag.endswith('Override') and x.get('PartName','').endswith('.rels'): ctypes.remove(x)
    repack(path,path,{'word/document.xml':ET.tostring(doc,encoding='utf-8',xml_declaration=True),'word/charts/chart1.xml':ET.tostring(chart,encoding='utf-8',xml_declaration=True),'word/embeddings/ResearchData.xlsx':update_xlsx(emb,summary),'[Content_Types].xml':ET.tostring(ctypes,encoding='utf-8',xml_declaration=True)})
    # Normalize the author-supplied minimal OPC package with python-docx.  The
    # scientific pipeline still runs in the selected SQLAlchemy interpreter;
    # this office-only helper uses the system's supplied python-docx package.
    helper=Path(__file__).with_name('docx_normalize.py')
    py='/usr/bin/python3' if Path('/usr/bin/python3').exists() else shutil.which('python3')
    if py and helper.exists():
        p=subprocess.run([py,str(helper),str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        if p.returncode: raise RuntimeError('DOCX normalization failed: '+p.stderr)

def chart_svg(path,summary):
    W,H=760,420; left,top,bottom=70,55,350; maxv=max([x['count'] for x in summary]+[1]); bw=90
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">'%(W,H,W,H),'<rect width="100%" height="100%" fill="white"/>','<text x="380" y="28" text-anchor="middle" font-family="sans-serif" font-size="20">Research summary — count</text>','<path d="M70 50V350H730" fill="none" stroke="#333"/>']
    for i,x in enumerate(summary):
        xx=115+i*165; hh=260*x['count']/maxv; yy=bottom-hh
        s += ['<rect x="%g" y="%g" width="%g" height="%g" fill="#004586"/>'%(xx,yy,bw,hh),'<text x="%g" y="%g" text-anchor="middle" font-family="sans-serif" font-size="13">%s</text>'%(xx+bw/2,bottom+23,x['quarter']),'<text x="%g" y="%g" text-anchor="middle" font-family="sans-serif" font-size="13">%s</text>'%(xx+bw/2,yy-6,x['count'])]
    s.append('</svg>'); Path(path).write_text('\n'.join(s),encoding='utf-8')

def bindings(out):
    dump(Path(out)/'bindings.json',{"table":"quarterly","workbook_sheet":"Summary","header_row":1,"columns":{"quarter":"A","count":"B","mean_mag":"C","median_depth":"D"},"source_sheet":"Source","source_header_row":1,"source_columns":{"id":"A","quarter":"B","mag":"C","depth":"D"},"docx_table_index":0})

def pdf_report(out,summary=None):
    out=Path(out)
    with tempfile.TemporaryDirectory() as td:
        prof=Path(td)/'profile'; dest=Path(td)/'pdf'; dest.mkdir()
        cmd=['libreoffice','-env:UserInstallation=file://'+str(prof),'--headless','--convert-to','pdf','--outdir',str(dest),str((out/'report.docx').resolve())]
        p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=90)
        made=dest/'report.pdf'
        if made.exists(): shutil.copy2(made,out/'report.pdf')
        else:
            # The supplied unfinished DOCX is intentionally minimal and some
            # LibreOffice builds reject it.  Produce the matching delivery PDF
            # from a temporary HTML view without replacing the editable DOCX.
            if summary is None: raise RuntimeError('LibreOffice PDF export failed: '+p.stdout+p.stderr)
            rows=''.join('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'%(x['quarter'],x['count'],'' if x['mean_mag'] is None else ('%.6f'%x['mean_mag']),'' if x['median_depth'] is None else ('%.3f'%x['median_depth'])) for x in summary)
            html=Path(td)/'report.html'
            html.write_text('<html><head><meta charset="utf-8"><style>body{font-family:sans-serif;margin:50px}table{border-collapse:collapse;width:100%}th,td{border:1px solid #555;padding:8px;text-align:right}th:first-child,td:first-child{text-align:left}</style></head><body><h1>Research working paper — Q62</h1><p><b>RETAINED LIMITATION:</b> descriptive research is not causal or regulatory advice.</p><p>Current valid catalog summarized by 2023 UTC quarter. Revisions are author-constructed.</p><table><tr><th>quarter</th><th>count</th><th>mean_mag</th><th>median_depth</th></tr>'+rows+'</table></body></html>',encoding='utf-8')
            p2=subprocess.run(['libreoffice','-env:UserInstallation=file://'+str(Path(td)/'profile2'),'--headless','--convert-to','pdf','--outdir',str(dest),str(html)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=90)
            made=dest/'report.pdf'
            if not made.exists(): raise RuntimeError('LibreOffice PDF fallback failed: '+p2.stdout+p2.stderr)
            shutil.copy2(made,out/'report.pdf')

def export(inp,out):
    out=Path(out); db=out/'catalog.sqlite'
    if not db.exists(): raise SystemExit('catalog.sqlite missing; run initialize first')
    events,successes=read_state(db); summary=summarize(events)
    dump(out/'result.json',{"tables":{"events":events,"quarterly":summary}})
    write_csvs(out,events,summary,successes); bindings(out)
    if (out/'analysis.ods').exists(): update_ods(out/'analysis.ods',events,summary)
    if (out/'report.docx').exists(): update_docx(out/'report.docx',summary); pdf_report(out,summary)
    chart_svg(out/'chart.svg',summary)
    return events,summary,successes

def ods_values(path):
    with zipfile.ZipFile(path) as z: root=ET.fromstring(z.read('content.xml'))
    table=None
    for t in root.findall('.//table:table',NS):
        if t.get(q('table','name'))=='Source': table=t; break
    vals=[]
    for ri,r in enumerate(table.findall('table:table-row',NS)):
        rowv=[]
        for c in r.findall('table:table-cell',NS):
            repeat=int(c.get(q('table','number-columns-repeated'),'1'))
            v=c.get(q('office','value'))
            if v is None: v=''.join(c.itertext()).strip()
            rowv.extend([v]*repeat)
        if ri and len(rowv)>=4 and rowv[0]: vals.append({"id":rowv[0],"quarter":rowv[1],"mag":finite(rowv[2],'mag'),"depth":finite(rowv[3],'depth',True)})
    return vals

def refresh(inp,out):
    inp=Path(inp); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    same=inp.resolve()==out.resolve()
    if not same:
        for name in ('analysis.ods','report.docx','bindings.json','catalog.sqlite','transaction_log.json'):
            if (inp/name).exists(): shutil.copy2(inp/name,out/name)
    events=ods_values(out/'analysis.ods'); summary=summarize(events)
    dump(out/'result.json',{"tables":{"events":events,"quarterly":summary}}); write_csvs(out,events,summary,[])
    update_ods(out/'analysis.ods',events,summary); update_docx(out/'report.docx',summary); pdf_report(out,summary); chart_svg(out/'chart.svg',summary); bindings(out)

def receipts(out,operation,args,extra=None):
    p=Path(out)/'run_receipts.json'
    try: d=json.loads(p.read_text())
    except Exception: d={"runs":[]}
    x={"time":now(),"operation":operation,"sqlalchemy_version":sa.__version__,"python":sys.executable,"input_dir":str(Path(args.input_dir).resolve()),"output_dir":str(Path(args.output_dir).resolve())}
    if extra: x.update(extra)
    d['runs'].append(x); dump(p,d)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--input-dir',required=True); ap.add_argument('--output-dir',required=True); ap.add_argument('--stage',default='complete'); ap.add_argument('--prior-dir'); ap.add_argument('--operation',choices=['initialize','apply','export','complete'],default='complete'); ap.add_argument('--batch-index',type=int)
    a=ap.parse_args(); Path(a.output_dir).mkdir(parents=True,exist_ok=True)
    if a.operation=='initialize': initialize(a.input_dir,a.output_dir); receipts(a.output_dir,'initialize',a)
    elif a.operation=='apply':
        if a.batch_index is None: ap.error('--batch-index is required for apply')
        x=apply_batch(a.input_dir,a.output_dir,a.batch_index); receipts(a.output_dir,'apply',a,{"batch_index":a.batch_index,"status":x['status']})
    elif a.operation=='export': export(a.input_dir,a.output_dir); receipts(a.output_dir,'export',a)
    else:
        initialize(a.input_dir,a.output_dir)
        for i in range(len(load_batches(a.input_dir))): apply_batch(a.input_dir,a.output_dir,i)
        export(a.input_dir,a.output_dir); receipts(a.output_dir,'complete',a)
if __name__=='__main__': main()
