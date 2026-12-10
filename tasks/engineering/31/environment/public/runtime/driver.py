#!/usr/bin/env python3
"""Host adapter. Native applications execute offline in a bounded pinned image."""
import argparse,csv,hashlib,json,math,shutil,subprocess,tempfile,zipfile,sys,os
sys.dont_write_bytecode=True
import xml.etree.ElementTree as ET
from pathlib import Path
from beam import solve_one

HERE=Path(__file__).resolve().parent
PUBLIC=HERE.parent
IMAGE='task38-bridge-native:20261008'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def dump(p,obj): Path(p).write_text(json.dumps(obj,indent=2)+'\n')
def native(work,args):
    if os.environ.get('SF538_NATIVE_LOCAL')=='1':
        # Participant is already isolated inside the pinned native image.
        translated=[str(HERE)+a[len('/runtime'):] if a.startswith('/runtime/') else str(Path(work).resolve())+a[len('/work'):] if a.startswith('/work/') else a for a in args]
        env=dict(os.environ,SF538_WORK_ROOT=str(Path(work).resolve()),OMP_NUM_THREADS='1')
        return subprocess.run(['/usr/bin/python3']+translated,env=env,check=True,text=True,capture_output=True,timeout=60)
    manifest=PUBLIC/'runtime_manifest.json'
    image=json.loads(manifest.read_text())['image_id'] if manifest.exists() else IMAGE
    cmd=['docker','run','--rm','--cpus=1','--memory=1g','--network=none','--entrypoint','/usr/bin/python3','-e','OMP_NUM_THREADS=1','-v',f'{HERE}:/runtime:ro','-v',f'{Path(work).resolve()}:/work',image]+args
    return subprocess.run(cmd,check=True,text=True,capture_output=True,timeout=60)
def native_cad(model,report,step=None,export=False):
    with tempfile.TemporaryDirectory(prefix='sf538-cad-') as temp:
        t=Path(temp); shutil.copy2(model,t/'input.FCStd')
        args=['/runtime/cad.py','inspect','--model','/work/input.FCStd','--out','/work/native.json']
        if step:
            if not export: shutil.copy2(step,t/'bridge.step')
            args+=['--step','/work/bridge.step']
            if export: args+=['--export']
        run=native(t,args); shutil.copy2(t/'native.json',report)
        if step and export: shutil.copy2(t/'bridge.step',step)
        return json.loads(Path(report).read_text()),run.stdout+run.stderr
def build(design,out):
    out=Path(out); out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sf538-build-') as temp:
        t=Path(temp); shutil.copy2(design,t/'design.json')
        native(t,['/runtime/cad.py','build','--design','/work/design.json','--out','/work/bridge.FCStd'])
        shutil.copy2(t/'bridge.FCStd',out)
def recalc(loads,out):
    with tempfile.TemporaryDirectory(prefix='sf538-lo-') as temp:
        # A calculation workspace needs a writable copy. Preserve exact input
        # bytes, not the protected public fixture's root-owned 0444 mode.
        t=Path(temp); shutil.copyfile(loads,t/'load_sheet.ods')
        run=native(t,['/runtime/lo.py'])
        shutil.copy2(t/'recalc/load_sheet.ods',out)
        return run.stdout+run.stderr
def ods_rows(path):
    ns={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','x':'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
    with zipfile.ZipFile(path) as f: root=ET.fromstring(f.read('content.xml'))
    table=root.find(".//t:table[@t:name='Loads']",ns)
    if table is None: raise ValueError('Loads sheet absent')
    rows=[]
    for row in table.findall('t:table-row',ns):
        cells=[]
        for c in row.findall('t:table-cell',ns):
            val=c.get('{'+ns['o']+'}value')
            val=float(val) if val is not None else ''.join(c.itertext()).strip()
            rep=int(c.get('{'+ns['t']+'}number-columns-repeated','1'))
            cells.extend([(val,c.get('{'+ns['t']+'}formula'))]*min(rep,7-len(cells)))
            if len(cells)>=7: break
        rows.append(cells)
        if len(rows)==3: break
    return rows
def geometry(report):
    by={o['name']:o for o in report['objects']}
    z=[100+(by[f'Support{i}']['base'][2]+300)/1000 for i in range(5)]
    spans=[]
    for s in range(1,5):
        bottom=by[f'S{s}G1Bottom']; web=by[f'S{s}G1Web']; top=by[f'S{s}G1Top']; plate=by.get(f'S{s}G1Plate')
        spans.append({'b':bottom['width']/1000,'tf':bottom['height']/1000,'tw':web['width']/1000,
          'h':(bottom['height']+web['height']+top['height'])/1000,'t':plate['height']/1000 if plate else 0})
    return z,spans
def solve(model,loads,out,event=None,parent=None):
    out=Path(out).resolve()
    if out.exists() and any(out.iterdir()): raise ValueError('output revision must be empty; retained revisions are immutable')
    out.mkdir(parents=True,exist_ok=True)
    event_data=json.loads(Path(event).read_text()) if event else None
    if event:
        if not parent: raise ValueError('event requires retained parent')
        pr=Path(parent)/'receipt.json'; pd=json.loads(pr.read_text())
        if pd['stage']!='initial': raise ValueError('parent is not initial')
        for name,value in pd['files'].items():
            if sha(Path(parent)/name)!=value: raise ValueError('parent changed')
        if event_data.get('baseline_receipt_sha256')!=sha(pr): raise ValueError('event not bound to this baseline')
    shutil.copy2(model,out/'bridge.FCStd')
    report,cadlog=native_cad(out/'bridge.FCStd',out/'native_readback.json',out/'bridge.step',True)
    lolog=recalc(loads,out/'load_sheet.ods'); rows=ods_rows(out/'load_sheet.ods')
    z,sections=geometry(report); results=[]
    for row in rows[1:]:
        case,dead,crowd,wind,scope,enabled,combined=[v for v,f in row]
        if case not in ('service','strength'): raise ValueError('unknown case')
        if not all(type(v) in (int,float) and math.isfinite(v) for v in (dead,crowd,wind,scope,enabled,combined)):raise ValueError('finite numeric load cells required')
        if scope not in (0,1,2,3,4) or enabled not in (0,1):raise ValueError('invalid load applicability')
        if abs(combined-(dead+crowd+wind*enabled))>1e-9:raise ValueError('native combined load formula is stale or inconsistent')
        for s,section in enumerate(sections,1):
            q=(combined-(crowd if scope not in (0,s) else 0))/2
            r=solve_one(q,**section,factor=1 if case=='service' else 1.35)
            r.update(case=case,span_id=s); results.append(r)
    with (out/'beam_results.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['case','span_id','load_kN_m','moment_kNm','deflection_mm','stress_MPa','plate_mass_kg']);w.writeheader();w.writerows(results)
    with (out/'station_table.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['station_m','elevation_m','source_supports'])
        for x in range(0,81,10):
            i=min(x//20,3);u=(x-20*i)/20;w.writerow([x,z[i]*(1-u)+z[i+1]*u,f'{20*i}-{20*(i+1)}'])
    (out/'native.log').write_text(cadlog+lolog)
    receipt={'task':'SF5-38','version':'2.0.0','stage':'clarified' if event else 'initial','files':{},
       'runtime_manifest_sha256':sha(PUBLIC/'runtime_manifest.json'),
       'source_sha256':{p.name:sha(p) for p in PUBLIC.iterdir() if p.is_file() and p.name not in ('bridge.FCStd','load_sheet.ods','design.json')},
       'input_model_sha256':sha(model),'input_load_sha256':sha(loads),'parent_receipt_sha256':sha(Path(parent)/'receipt.json') if parent else None,
       'event_sha256':sha(event) if event else None,
       'support_elevations_m':z,'plate_thickness_mm':[s['t']*1000 for s in sections]}
    receipt['files']={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}
    dump(out/'receipt.json',receipt)
    print(json.dumps({'stage':receipt['stage'],'receipt_sha256':sha(out/'receipt.json'),'max_service_deflection_mm':max(r['deflection_mm'] for r in results if r['case']=='service'),'event_eligible':not bool(event)}))
if __name__=='__main__':
    p=argparse.ArgumentParser(); sub=p.add_subparsers(dest='cmd',required=True)
    b=sub.add_parser('build');b.add_argument('--design',required=True);b.add_argument('--out',required=True)
    s=sub.add_parser('solve');s.add_argument('--model',required=True);s.add_argument('--loads',required=True);s.add_argument('--out',required=True);s.add_argument('--event');s.add_argument('--parent')
    a=p.parse_args();build(a.design,a.out) if a.cmd=='build' else solve(a.model,a.loads,a.out,a.event,a.parent)
