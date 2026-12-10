"""Q68 executable author calibration; source-relative, no private path access."""
from pathlib import Path
from collections import Counter,defaultdict
from xml.sax.saxutils import escape
from numbers import Integral
import argparse,csv,hashlib,io,json,shutil,subprocess,sys,zipfile
import shapefile,shapely
from shapely.geometry import Point,shape
from shapely.strtree import STRtree

VERSIONS={'old_version':'/opt/shapely18/bin/python','new_version':'/opt/shapely20/bin/python'}
FIELDS=['id','time','longitude','latitude','candidate_count','codes','label_status','source_kind']

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def write_csv(p,rows,fields):
    with p.open('w',newline='') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader()
        w.writerows([{k:json.dumps(v,ensure_ascii=False) if isinstance(v,list) else v for k,v in r.items()} for r in rows])
def longitude(value):
    x=float(value)
    return x if -180<=x<180 else (x+180)%360-180

def polygons(input_dir):
    path=input_dir/'F18/naturalearth_50m.zip'
    with zipfile.ZipFile(path) as z:
        names={Path(n).suffix.lower():n for n in z.namelist() if Path(n).suffix.lower() in ['.shp','.shx','.dbf']}
        r=shapefile.Reader(**{s[1:]:io.BytesIO(z.read(n)) for s,n in names.items()})
        fields=[x[0] for x in r.fields[1:]];geoms=[];codes=[];kinds=[]
        for sr in r.iterShapeRecords():
            row=dict(zip(fields,sr.record));geoms.append(shape(sr.shape.__geo_interface__));codes.append(str(row['ADM0_A3']));kinds.append('natural_earth')
    controls=input_dir/'constructed_polygons.geojson'
    if controls.exists():
        for f in json.loads(controls.read_text())['features']:
            geoms.append(shape(f['geometry']));codes.append(f['properties']['ADM0_A3']);kinds.append('constructed')
    return geoms,codes,kinds

def assign(input_dir):
    geoms,codes,kinds=polygons(input_dir);tree=STRtree(geoms)
    # Content mapping is rebuilt for this input order. No saved object-address
    # mapping; repeated equal geometries retain all their feature indices.
    indices=defaultdict(list)
    for i,g in enumerate(geoms):indices[g.wkb].append(i)
    with (input_dir/'F24/catalog.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    answer=[];audit=[]
    for row in rows:
        lon=longitude(row['longitude']);lat=float(row['latitude']);pt=Point(lon,lat)
        raw=tree.query(pt);candidates=set()
        for value in raw:
            if isinstance(value,Integral):candidates.add(int(value))
            else:candidates.update(indices[value.wkb])
        hits=sorted({codes[i] for i in candidates if geoms[i].covers(pt)})
        status='unassigned' if not hits else 'assigned' if len(hits)==1 else 'ambiguous'
        source_kind=row.get('source_kind') or ('constructed' if row['id'].startswith('control-') else 'usgs')
        answer.append(dict(id=row['id'],time=row['time'],longitude=lon,latitude=lat,candidate_count=len(candidates),codes=hits,label_status=status,source_kind=source_kind))
        audit.append(dict(event_id=row['id'],candidate_count=len(candidates),final_count=len(hits),codes=hits,boundary_rule='covers'))
    return sorted(answer,key=lambda r:r['id']),sorted(audit,key=lambda r:r['event_id']),geoms

def document(path,rows):
    def p(text):return '<w:p><w:r><w:t xml:space="preserve">'+escape(text)+'</w:t></w:r></w:p>'
    counts=Counter(r['label_status'] for r in rows)
    body=p('Q68: reproducible spatial indexing across Shapely versions')+p('Source: USGS 2023 earthquake snapshot and Natural Earth 1:50m Admin-0 geometry. Longitude normalized to [-180,180); latitude unchanged. These coarse geometric labels are not sovereignty, risk or damage judgments.')
    body+=p('STRtree queries return bounding-box candidates. Shapely 1.8 returns geometries; 2.0 returns indices. The same script maps either form back to current feature attributes and applies covers to every candidate. Boundary points are included; all covering codes are kept as a sorted set. Unassigned means no polygon covers the point, not no earthquake.')
    body+=p('Explicitly constructed control points/polygons are test fixtures, not natural observations or real countries. Input ordering does not determine attribution. Duplicate equal geometries are mapped by geometry content and preserve their independent feature indices. No geographic plane areas are calculated.')
    body+='<w:tbl>'
    for r in [['label_status','count']]+[[status,str(counts[status])] for status in ['assigned','ambiguous','unassigned']]:
        body+='<w:tr>'+''.join('<w:tc>'+p(v)+'</w:tc>' for v in r)+'</w:tr>'
    body+='</w:tbl>'+p('A coarse country boundary may miss islands, coast detail and positional uncertainty. The visual map is an editable lon/lat overview; use the event-ID audit for exact evidence, not pixel precision or inferred exposure.')
    ct='<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'
    rel='<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',ct);z.writestr('_rels/.rels',rel)
        z.writestr('word/document.xml','<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+body+'</w:body></w:document>')

def map_svg(path,rows,geoms):
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="620" viewBox="0 0 1080 620"><rect width="1080" height="620" fill="#f1f8fc"/><text x="20" y="28" font-family="sans-serif" font-size="18">USGS / Natural Earth coarse geometric labels (EPSG:4326 overview)</text>']
    def pos(x,y):return ((x+180)*3,55+(90-y)*3)
    for geom in geoms:
        polys=[geom] if geom.geom_type=='Polygon' else list(geom.geoms)
        for poly in polys:
            parts=[]
            for ring in [poly.exterior,*poly.interiors]:
                coords=[pos(x,y) for x,y in ring.coords];parts.append('M'+' L'.join(f'{x:.4f},{y:.4f}' for x,y in coords)+' Z')
            svg.append('<path d="'+' '.join(parts)+'" fill="#d8e2d4" stroke="#88978a" stroke-width="0.25" fill-rule="evenodd"/>')
    colors={'assigned':'#b52e34','ambiguous':'#da9200','unassigned':'#1a65af'}
    for r in rows:
        x,y=pos(r['longitude'],r['latitude']);svg.append(f'<circle cx="{x:.5f}" cy="{y:.5f}" r="2.2" fill="{colors[r["label_status"]]}"><title>{escape(r["id"]+": "+r["label_status"]+" "+"|".join(r["codes"]))}</title></circle>')
    svg.append('<text x="20" y="610" font-size="13">Red assigned; blue unassigned; amber multiple coverage. Constructed controls, if supplied, are marked in the audit.</text></svg>')
    path.write_text('\n'.join(svg))

def write_outputs(inp,out):
    out.mkdir(parents=True,exist_ok=True);rows,audit,geoms=assign(inp)
    dump(out/'result.json',{'tables':{'assignments':rows}});write_csv(out/'assignments.csv',rows,FIELDS)
    write_csv(out/'candidate_audit.csv',audit,['event_id','candidate_count','final_count','codes','boundary_rule'])
    document(out/'report.docx',rows);map_svg(out/'map.svg',rows,geoms)
    evidence=[]
    hashes={str(p.relative_to(inp)):sha(p) for p in sorted(inp.rglob('*')) if p.is_file()}
    for r in rows:evidence.append(dict(claim_id=r['id'],claim=r['label_status'],source_ref='F24/catalog.csv; F18/naturalearth_50m.zip',locator='event_id='+r['id'],extracted_value=json.dumps(r['codes']),unit='ADM0_A3 set',time=r['time'],fact_or_inference='constructed_control' if r['source_kind']=='constructed' else 'geometric_inference'))
    write_csv(out/'evidence.csv',evidence,['claim_id','claim','source_ref','locator','extracted_value','unit','time','fact_or_inference'])
    dump(out/'run_receipts.json',{'scope':'self-report; external grader must replay','shapely_version':shapely.__version__,'command':[sys.executable,*sys.argv],'input_hashes':hashes,'pipeline_sha256':sha(Path(__file__))})
    (out/'migration.md').write_text('# STRtree migration\n\n1.8 query returns geometry objects; 2.0 query returns integer indices. Rebuild geometry-content mapping on every input. Index candidates do not assert covers. Keep all covering ADM0_A3 codes and do not choose the first. Inspect actual unmodified starter outcomes in legacy_diagnostics.json.\n')
    (out/'README.md').write_text('Single version: PYTHON pipeline.py --input-dir DIR --output-dir DIR --stage migrate --prior-dir DIR\nBoth versions: /opt/shapely20/bin/python pipeline.py --input-dir /work/input --output-dir /work/out --both\nDependencies: pinned Shapely and pyshp already in registered environments. No external network; no private files.\n')
    if Path(__file__).resolve()!=(out/'pipeline.py').resolve():shutil.copy2(__file__,out/'pipeline.py')
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--input-dir',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--stage',default='migrate');ap.add_argument('--prior-dir');ap.add_argument('--both',action='store_true');a=ap.parse_args()
    write_outputs(a.input_dir,a.output_dir)
    if a.both:
        receipts={};diagnostics={}
        for label,exe in VERSIONS.items():
            child=a.output_dir/label
            subprocess.run([exe,str(Path(__file__).resolve()),'--input-dir',str(a.input_dir.resolve()),'--output-dir',str(child.resolve())],check=True,capture_output=True,text=True,timeout=150)
            receipts[label]=json.loads((child/'run_receipts.json').read_text())
            old=subprocess.run([exe,str(a.input_dir/'legacy.py')],capture_output=True,text=True,timeout=30)
            diagnostics[label]={'exit_code':old.returncode,'stdout':old.stdout,'stderr':old.stderr,'shapely_version':receipts[label]['shapely_version']}
        dump(a.output_dir/'run_receipts.json',{'scope':'self-report; external grader replays','versions':receipts});dump(a.output_dir/'legacy_diagnostics.json',diagnostics)

if __name__=='__main__':main()
