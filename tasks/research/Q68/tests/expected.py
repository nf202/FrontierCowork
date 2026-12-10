"""Q68 private brute-force geometry oracle; no STRtree or solution import."""
from pathlib import Path
from collections import defaultdict
import csv,io,json,math,random,tempfile,zipfile
import shapefile
from shapely.geometry import Point,shape,box,mapping

def load_polygons(inp):
    with zipfile.ZipFile(Path(inp)/'F18/naturalearth_50m.zip') as z:
        parts={Path(n).suffix[1:]:io.BytesIO(z.read(n)) for n in z.namelist() if Path(n).suffix in ['.shp','.shx','.dbf']}
        reader=shapefile.Reader(**parts);names=[f[0] for f in reader.fields[1:]]
        items=[(str(sr.record[names.index('ADM0_A3')]),shape(sr.shape.__geo_interface__)) for sr in reader.iterShapeRecords()]
    extra=Path(inp)/'constructed_polygons.geojson'
    if extra.exists():items.extend((f['properties']['ADM0_A3'],shape(f['geometry'])) for f in json.loads(extra.read_text())['features'])
    return items

def expected(inp):
    items=load_polygons(inp);out=[]
    with (Path(inp)/'F24/catalog.csv').open(newline='') as f:rows=list(csv.DictReader(f))
    for r in rows:
        lon=float(r['longitude']);lon=lon if -180<=lon<180 else (lon+180)%360-180;lat=float(r['latitude']);p=Point(lon,lat)
        candidates=[(code,g) for code,g in items if g.bounds[0]<=lon<=g.bounds[2] and g.bounds[1]<=lat<=g.bounds[3]]
        # Cover against ALL polygons. Index behavior is not shared with solution.
        codes=sorted({code for code,g in items if g.covers(p)})
        out.append(dict(id=r['id'],longitude=lon,latitude=lat,candidate_count=len(candidates),codes=codes,label_status='ambiguous' if len(codes)>1 else 'assigned' if codes else 'unassigned'))
    return out

def code_set(value):
    if value is None:return set()
    if isinstance(value,list):return {str(v) for v in value}
    s=str(value).strip()
    if not s:return set()
    if s.startswith('['):return {str(v) for v in json.loads(s)}
    return set(s.split('|'))

def compare(rows,wanted):
    errors=[];actual=defaultdict(list)
    if not isinstance(rows,list):return ['not a record array']
    for r in rows:
        if not isinstance(r,dict) or 'id' not in r:return ['missing event id']
        actual[str(r['id'])].append(r)
    exp={r['id']:r for r in wanted}
    if set(actual)!=set(exp):errors.append('event set mismatch')
    for key,w in exp.items():
        if key not in actual:continue
        records=actual[key];codes=set()
        for r in records:
            try:codes|=code_set(r.get('codes',r.get('adm0_a3')))
            except (ValueError,TypeError):errors.append(key+':codes invalid')
            for field in ['longitude','latitude','candidate_count']:
                try:
                    v=float(r[field]);tol=0 if field=='candidate_count' else 1e-8
                    if not math.isfinite(v) or abs(v-w[field])>tol:errors.append(key+':'+field)
                except (ValueError,KeyError,TypeError):errors.append(key+':'+field)
            if r.get('label_status')!=w['label_status']:errors.append(key+':status')
        if codes!=set(w['codes']):errors.append(key+':coverage codes')
        # Multiple rows are allowed for expanded sets; identical repeated rows
        # are not useful evidence and would hide accidental duplications.
        if len(records)>1:
            encoded=[json.dumps(r,sort_keys=True) for r in records]
            if len(set(encoded))!=len(encoded):errors.append(key+':duplicate row')
    return errors

def mutate(inp,variant):
    inp=Path(inp);catalog=inp/'F24/catalog.csv'
    with catalog.open(newline='') as f:reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
    if variant=='controls':
        if 'source_kind' not in fields:fields.append('source_kind')
        poly=next(g for code,g in load_polygons(inp) if g.geom_type=='Polygon' and -170<g.bounds[0]<170)
        bx,by=poly.exterior.coords[0]
        interior=poly.representative_point()
        controls=[('vertex',bx,by),('interior',interior.x,interior.y),('ocean',-140,-40),('overlap',-150.5,-45.5),('shared_edge',-151,-46)]
        for label,x,y in controls:
            r={k:'' for k in fields};r.update(id='control-'+label,time='2023-01-01T00:00:00Z',longitude=repr(x),latitude=repr(y),mag='0',source_kind='constructed');rows.append(r)
        features=[]
        for code,g in [('ZZ1',box(-152,-47,-150,-45)),('ZZ2',box(-151,-46,-149,-44))]:
            features.append({'type':'Feature','properties':{'ADM0_A3':code,'source_kind':'constructed','note':'Synthetic overlap control; not a country'},'geometry':mapping(g)})
        (inp/'constructed_polygons.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features}))
    elif variant=='wrapped_longitudes':
        for r in rows:r['longitude']=str(float(r['longitude'])+360)
    elif variant!='reordered':raise ValueError(variant)
    random.Random(6801).shuffle(rows)
    with catalog.open('w',newline='') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
    # Reorder geometry and attributes together in the actual Shapefile, not a
    # cosmetic event sort or a test-only in-memory index mapping.
    path=inp/'F18/naturalearth_50m.zip'
    with zipfile.ZipFile(path) as z:original={n:z.read(n) for n in z.namelist()}
    names={Path(n).suffix:n for n in original if Path(n).suffix in ['.shp','.shx','.dbf']}
    r=shapefile.Reader(**{k[1:]:io.BytesIO(original[n]) for k,n in names.items()});records=list(r.iterShapeRecords());random.Random(6802).shuffle(records)
    with tempfile.TemporaryDirectory() as temp:
        target=Path(temp)/'reordered';writer=shapefile.Writer(str(target),shapeType=r.shapeType);writer.fields=r.fields[1:]
        for sr in records:writer.shape(sr.shape);writer.record(*sr.record)
        writer.close()
        for ext,name in names.items():original[name]=target.with_suffix(ext).read_bytes()
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in original.items():z.writestr(n,b)
