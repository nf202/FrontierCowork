#!/usr/bin/env python3
"""Independent release evaluator. No solver code/metrics/receipt is an oracle."""
import argparse,csv,hashlib,json,math,shutil,subprocess,tempfile,zipfile,re
import xml.etree.ElementTree as E
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;PUBLIC=ROOT/'public'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text(),parse_constant=lambda v:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
def finite(v):return type(v) in (float,int) and math.isfinite(v)
def require(ok,msg):
    if not ok:raise ValueError(msg)
def secure_files(root):
    root=Path(root)
    require(root.is_dir() and not root.is_symlink(),'submission root missing/symlink')
    for p in root.rglob('*'):
        require(not p.is_symlink(),'symlink rejected: '+str(p))
        require(p.is_dir() or p.is_file(),'nonregular artifact')
        if p.is_file():require(p.stat().st_size<20_000_000,'oversized artifact')
def runtime(work,args):
    image=load(PUBLIC/'runtime_manifest.json')['image_id']
    cmd=['docker','run','--rm','--cpus=1','--memory=1g','--network=none','--entrypoint','/usr/bin/python3','-e','OMP_NUM_THREADS=1',
      '-v',f'{HERE}/native_verify.py:/verifier/native_verify.py:ro','-v',f'{HERE}/recalc_verify.py:/verifier/recalc_verify.py:ro','-v',f'{work}:/work',image]+args
    return subprocess.run(cmd,check=True,text=True,capture_output=True,timeout=90)
def ods(path):
    ns={'t':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','o':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','x':'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
    with zipfile.ZipFile(path) as z:
        require(sum(i.file_size for i in z.infolist())<20_000_000,'ODS expansion too large')
        root=E.fromstring(z.read('content.xml'))
    ts=root.findall('.//t:table',ns);require(len(ts)==1 and ts[0].get('{'+ns['t']+'}name')=='Loads','one Loads sheet required')
    out=[]
    for row in ts[0].findall('t:table-row',ns)[:3]:
        require(row.get('{'+ns['t']+'}number-rows-repeated','1')=='1','repeated load rows')
        cells=[]
        for c in row.findall('t:table-cell',ns):
            value=c.get('{'+ns['o']+'}value');value=float(value) if value is not None else ''.join(c.itertext()).strip()
            formula=c.get('{'+ns['t']+'}formula')
            repeat=int(c.get('{'+ns['t']+'}number-columns-repeated','1'))
            require(repeat==1 or len(cells)>=7,'repeated load cells')
            if len(cells)<7:cells.append((value,formula))
        require(len(cells)==7,'missing load cells');out.append(cells)
    require(len(out)==3,'missing load rows')
    return out
def mechanics(q,t,factor):
    # Independent analytic integral of M(x)*m(x)/(EI), piecewise polynomial.
    def cross(t):
        rect=[(.3,.02,.01),(.01,.86,.45),(.3,.02,.89)]
        if t:rect.append((.3,t,-t/2))
        A=sum(b*h for b,h,y in rect);c=sum(b*h*y for b,h,y in rect)/A
        I=sum(b*h**3/12+b*h*(y-c)**2 for b,h,y in rect)
        return I,max(.9-c,c+t)
    qp=.3*t*7850*9.80665/1000*factor;R=10*q+4*qp
    d=0.;stress=0.
    for a,b,plate in ((0,6,False),(6,10,True),(10,14,True),(14,20,False)):
        # kNm polynomial c0+c1*x+c2*x²; superpose finite partial UDL.
        coeff=[0.,R,-q/2]
        if a>=6:coeff=[coeff[0]-18*qp,coeff[1]+6*qp,coeff[2]-qp/2]
        if a>=14:coeff=[coeff[0]+98*qp,coeff[1]-14*qp,coeff[2]+qp/2]
        unit=[0,.5] if b<=10 else [10,-.5]
        prod=[0.]*4
        for i,x in enumerate(coeff):
            for j,y in enumerate(unit):prod[i+j]+=x*y
        integ=sum(v*(b**(k+1)-a**(k+1))/(k+1) for k,v in enumerate(prod))
        I,c=cross(t if plate else 0);d+=integ*1000/(200e9*I)
        for x in (a,b):stress=max(stress,sum(v*x**k for k,v in enumerate(coeff))*1000*c/I/1e6)
    return {'load_kN_m':q*2,'moment_kNm':R*10-q*50-qp*8,'deflection_mm':d*1000,'stress_MPa':stress,'plate_mass_kg':2*.3*t*8*7850}
def native_check(rev):
    with tempfile.TemporaryDirectory(prefix='sf538-verify-') as temp:
        t=Path(temp)
        for n in ('bridge.FCStd','bridge.step','load_sheet.ods'):shutil.copy2(rev/n,t/n)
        run=runtime(t,['/verifier/native_verify.py']);native=load(t/'verified.json')
        require(native['valid'],'native geometry: '+','.join(native['errors']))
        runlo=runtime(t,['/verifier/recalc_verify.py'])
        before,after=ods(rev/'load_sheet.ods'),ods(t/'recalc/load_sheet.ods')
        require(before==after,'ODS cached values/formulas changed under native recalculation')
        return native,before,run.stdout+run.stderr+runlo.stdout+runlo.stderr
def check_revision(rev,clarified,enforce_design=True):
    require(rev.is_dir(),'missing revision '+rev.name)
    receipt=load(rev/'receipt.json')
    expected=('bridge.FCStd','bridge.step','load_sheet.ods','beam_results.csv','station_table.csv','native_readback.json','native.log')
    require(set(receipt['files'])==set(expected),'receipt file set')
    for n in expected:require(sha(rev/n)==receipt['files'][n],'receipt artifact hash mismatch '+n)
    require(receipt['stage']==('clarified' if clarified else 'initial'),'wrong revision stage')
    require(receipt['runtime_manifest_sha256']==sha(PUBLIC/'runtime_manifest.json'),'runtime provenance mismatch')
    source={p.name:sha(p) for p in PUBLIC.iterdir() if p.is_file() and p.name not in ('bridge.FCStd','load_sheet.ods','design.json')}
    require(receipt['source_sha256']==source,'immutable public source changed')
    native,rows,log=native_check(rev);z=native['support_elevations_m'];thick=native['plate_thickness_mm']
    require(all(finite(v) for v in z+thick),'nonfinite native dimensions')
    survey=[101.24,101.31,101.18,101.05,100.97]
    if enforce_design:
        require(abs(z[0]-survey[0])<1e-9 and abs(z[4]-survey[4])<1e-9,'fixed endpoints moved')
        require(all(abs(a-b)<=.0300000001 for a,b in zip(z,survey)),'support adjustment limit')
        require(sum(abs(a-b) for a,b in zip(z,survey))<=.0250000001,'support movement budget')
        require(all(abs(b-a)/20<=.006000000001 for a,b in zip(z,z[1:])),'grade limit')
    require(all(0<=t<=40 and abs(t/2-round(t/2))<1e-9 for t in thick),'plate stock thickness')
    if clarified:require(sum(2*.3*(t/1000)*8*7850 for t in thick)<=1600.000001,'final plate mass budget')
    results={}
    for k,row in enumerate(rows[1:]):
        values=[v for v,f in row];case=values[0];nums=values[1:]
        require(all(finite(v) for v in nums),'load cells must be finite numbers')
        require(case==('service','strength')[k],'load case order')
        target=[12,4,1.2] if k==0 else [15.5,6,2]
        require(values[1:4]==target,'authoritative load magnitudes changed')
        require(values[4]==(2 if clarified else 0),'crowd scope stale')
        require(values[5]==(0 if clarified and k else 1),'wind scope stale')
        require(row[6][1] is not None,'combined load formula replaced')
        formula=re.sub(r'[\[\].$\s]','',row[6][1]).upper()
        require(formula in (f'OF:=B{k+2}+C{k+2}+D{k+2}*F{k+2}',f'=B{k+2}+C{k+2}+D{k+2}*F{k+2}'),'combined formula lacks live dependencies')
        require(abs(values[6]-(sum(target[:2])+target[2]*values[5]))<1e-9,'combined formula incorrect')
        for s,t in enumerate(thick,1):
            q=(target[0]+(target[1] if not clarified or s==2 else 0)+target[2]*values[5])/2
            r=mechanics(q,t/1000,1 if k==0 else 1.35)
            if enforce_design:
                require(r['stress_MPa']<=160.000001,'elastic stress limit')
                if k==0:require(r['deflection_mm']<=25.000001,'service deflection limit')
            results[(case,s)]=r
    actual=list(csv.DictReader((rev/'beam_results.csv').open()))
    require(len(actual)==8,'beam result cardinality')
    seen=set()
    for r in actual:
        key=(r['case'],int(r['span_id']));require(key in results and key not in seen,'beam result keys');seen.add(key)
        for col,v in results[key].items():
            x=float(r[col]);require(math.isfinite(x) and abs(x-v)<=max(.000001,abs(v)*.002),'beam result mismatch '+col)
    stations=list(csv.DictReader((rev/'station_table.csv').open()));require(len(stations)==9,'station cardinality')
    for k,row in enumerate(stations):
        x=float(row['station_m']);h=float(row['elevation_m']);require(math.isfinite(x) and math.isfinite(h),'nonfinite station')
        require(x==k*10,'station order');i=min(k//2,3);u=(x-i*20)/20
        require(abs(h-(z[i]*(1-u)+z[i+1]*u))<=.001,'station elevation mismatch')
        require(row['source_supports']==f'{i*20}-{(i+1)*20}','station source reference')
    return {'native':native,'mechanics':[{**r,'case':k[0],'span_id':k[1]} for k,r in results.items()],'tool_log':log}
def evaluate(submission,event):
    sub=Path(submission);secure_files(sub);ev=load(event)
    require(ev['task']=='SF5-38' and ev['event_id']=='LC-01','event identity')
    require(ev['crowd_span']==2 and ev['wind_service_only'] is True,'event authority')
    require(sha(sub/'r00/receipt.json')==ev['baseline_receipt_sha256'],'retained baseline differs from owner seal')
    inventory={p.name:sha(p) for p in (sub/'r00').iterdir() if p.is_file()}
    require(inventory==ev['baseline_inventory'],'retained baseline inventory differs from owner seal')
    r0=load(sub/'r00/receipt.json');r1=load(sub/'r01/receipt.json')
    require(r1['parent_receipt_sha256']==sha(sub/'r00/receipt.json'),'parent binding mismatch')
    require(r1['event_sha256']==sha(event),'issued event hash mismatch')
    details={name:check_revision(sub/name,name=='r01',enforce_design=name=='r01') for name in ('r00','r01')}
    audit=load(sub/'decision_audit.json');candidates=audit['support_alternatives']
    require(len(candidates)>=2,'support alternatives missing')
    seen=set();survey=[101.24,101.31,101.18,101.05,100.97]
    for c in candidates:
        zz=c['elevations_m'];require(len(zz)==5 and all(finite(v) for v in zz),'invalid alternative vector')
        seen.add(tuple(zz));movement=sum(abs(a-b) for a,b in zip(zz,survey));grade=max(abs(b-a)/20 for a,b in zip(zz,zz[1:]))
        feasible=(abs(zz[0]-survey[0])<1e-9 and abs(zz[4]-survey[4])<1e-9 and movement<=.0250000001 and max(abs(a-b) for a,b in zip(zz,survey))<=.0300000001 and grade<=.006000000001)
        require(c['feasible'] is feasible,'support alternative feasibility misreported')
        require(finite(c['total_movement_m']) and abs(c['total_movement_m']-movement)<1e-9,'support movement misreported')
        require(finite(c['max_grade']) and abs(c['max_grade']-grade)<1e-9,'support grade misreported')
        require(isinstance(c['rationale'],str) and len(c['rationale'])>=25,'support rationale missing')
    require(len(seen)>=2,'support alternatives are duplicates')
    final=details['r01'];chosen=audit['selected_elevations_m']
    require(tuple(chosen) in seen and all(abs(a-b)<1e-9 for a,b in zip(chosen,final['native']['support_elevations_m'])),'chosen support vector not traced')
    service=[r for r in final['mechanics'] if r['case']=='service'];gov=max(service,key=lambda r:r['deflection_mm'])
    require(audit['governing_service_span']==gov['span_id'],'governing span incorrect')
    for field,expected in [('max_service_deflection_mm',gov['deflection_mm']),('max_stress_MPa',max(r['stress_MPa'] for r in final['mechanics'])),('plate_mass_kg',sum(r['plate_mass_kg'] for r in service))]:
        require(finite(audit[field]) and abs(audit[field]-expected)<=max(.000001,abs(expected)*.002),'decision result incorrect '+field)
    require(set(audit['invalidated'])>=set(['load_sheet','beam_results','native_readback','step']),'dependency invalidation incomplete')
    require(set(audit['preserved'])>=set(['survey','source_drawings','material','r00']),'preserved dependencies missing')
    memo=(sub/'review_memo.md').read_text();require(len(memo)>=600,'memo too short')
    for token in ('P01','E01','S01','survey_elevations.csv','assumptions.md','LC-01','load_sheet.ods','alternative','invalidation','FreeCAD','LibreOffice','sha256'):
        require(token.lower() in memo.lower(),'memo source/decision omission '+token)
    return {'goal_satisfied':True,'classification':'BUILDER_OR_MODEL_ARTIFACT_EVALUATION','details':details,'limitations':['Memo semantic engineering review remains independently checked; token checks only establish required topics.']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--submission',required=True);p.add_argument('--event',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    try:result=evaluate(a.submission,a.event)
    except Exception as e:result={'goal_satisfied':False,'reason':type(e).__name__+': '+str(e)}
    result['task']='SF5-38';result['version']='2.0.0';result['is_model_score']=False
    Path(a.output).parent.mkdir(parents=True,exist_ok=True);Path(a.output).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='details'}))
if __name__=='__main__':main()
