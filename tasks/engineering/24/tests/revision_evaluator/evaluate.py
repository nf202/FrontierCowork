"""Independent artifact verifier. Candidate code and claims are never executed."""
import pathlib,sys,json,hashlib,subprocess,tempfile,csv,re,math,stat,traceback
import numpy as np
from PIL import Image
TASK=pathlib.Path('/task');PRIVATE=pathlib.Path(__file__).parent
sys.path.insert(0,str(TASK/'tools'));from tree_digest import tree_digest
candidate=pathlib.Path(sys.argv[1]);evidence=pathlib.Path(sys.argv[2]);evidence.mkdir(parents=True,exist_ok=True)
checks={};details={};errors=[]
def require(cond,why):
    if not bool(cond):raise ValueError(why)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check(name,fn):
    try:details[name]=fn();checks[name]=True
    except Exception as e:checks[name]=False;errors.append(name+': '+str(e))
def load(p):return json.loads(p.read_text())
def field(p,kind='scalar'):
    t=p.read_text();m=re.search(r'internalField\s+nonuniform\s+List<'+kind+r'>\s+(\d+)\s*\((.*?)\)\s*;',t,re.S)
    if m:
        a=np.array([float(x) for x in re.findall(r'[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?',m[2])]);a=a.reshape((-1,3)) if kind=='vector' else a;require(len(a)==int(m[1]),'field length');return a
    m=re.search(r'internalField\s+uniform\s+([^;]+);',t);require(m,'missing internalField');a=np.array([float(x) for x in re.findall(r'[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?',m[1])]);return np.tile(a,(144,1)) if kind=='vector' else np.full(144,a[0])
def safe_tree():
    require(candidate.is_dir(),'missing submission')
    n=0
    for p in candidate.rglob('*'):
        s=p.lstat();require(stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode),'nonregular artifact '+str(p));require(not p.is_symlink(),'symlink');n+=s.st_size
    require(n<300_000_000,'oversize artifacts');return {'bytes':n}
def normalize(p):return re.sub(r'\s+','',re.sub(r'/\*.*?\*/|//[^\n]*','',p.read_text(),flags=re.S))
def foam_equal(a,b,tolerance=1e-6):
    def tokens(p):
        s=re.sub(r'/\*.*?\*/|//[^\n]*','',p.read_text(),flags=re.S)
        return re.findall(r'[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?|[A-Za-z_][A-Za-z_0-9]*|[^\s]',s)
    def canonical(seq):
        output=[];i=0
        while i<len(seq):
            if seq[i]!='{':output.append(seq[i]);i+=1;continue
            j=i+1;depth=1
            while j<len(seq) and depth:
                if seq[j]=='{':depth+=1
                if seq[j]=='}':depth-=1
                j+=1
            require(depth==0,'malformed Foam dictionary')
            inner=canonical(seq[i+1:j-1]);entries=[];entry=[];paren=0
            for token in inner:
                entry.append(token)
                if token=='(':paren+=1
                if token==')':paren-=1
                if paren==0 and (token==';' or isinstance(token,tuple)):
                    entries.append(tuple(entry));entry=[]
            if entry:entries.append(tuple(entry))
            # Braced dictionaries are key-addressed; list/mesh ordering remains ordered.
            output.append(('dictionary',tuple(sorted(entries,key=lambda e:str(e[0])))));i=j
        return output
    def equivalent(x,y):
        if isinstance(x,(tuple,list)) or isinstance(y,(tuple,list)):
            return isinstance(x,(tuple,list)) and isinstance(y,(tuple,list)) and len(x)==len(y) and all(equivalent(xx,yy) for xx,yy in zip(x,y))
        if x==y:return True
        try:xx,yy=float(x),float(y);return math.isfinite(xx) and math.isfinite(yy) and abs(xx-yy)<=tolerance
        except ValueError:return False
    return equivalent(canonical(['{',*tokens(a),'}']),canonical(['{',*tokens(b),'}']))
def thermal(rev):
    p=load(candidate/rev/'process.json');spec=load(TASK/'spec.json')['thermal'];window=spec[rev]
    require(set(p)=={'revision','velocity_m_s','cooling_s','coolant_K','initial_K'},'process keys');require(p['revision']==rev,'revision')
    require(all(type(p[k]) in (int,float) and math.isfinite(p[k]) for k in p if k!='revision'),'finite process')
    require(window['velocity_m_s'][0]<=p['velocity_m_s']<=window['velocity_m_s'][1],'velocity window');require(p['cooling_s']==window['cooling_s'] and p['coolant_K']==293 and p['initial_K']==353,'immutable process')
    trusted=evidence/(rev+'-thermal');subprocess.run(['python3',str(TASK/'tools/run_thermal.py'),str(candidate/rev/'process.json'),str(trusted)],check=True,capture_output=True,timeout=120)
    submitted=candidate/rev/'thermal'
    for f in ['system/blockMeshDict','system/fvSchemes','system/fvSolution','system/controlDict','constant/transportProperties','0/T','0/U']:
        require(foam_equal(submitted/f,trusted/f,1e-12),'numerical contract '+f)
    for f in ['points','faces','owner','neighbour','boundary']:
        require(foam_equal(submitted/'constant/polyMesh'/f,trusted/'constant/polyMesh'/f,1e-12),'native mesh '+f)
    count=0
    for d in trusted.iterdir():
        if d.is_dir() and re.fullmatch(r'[0-9.]+',d.name) and d.name!='0':
            for state in d.iterdir():
                if state.is_file():require(foam_equal(submitted/d.name/state.name,state),'complete native state '+d.name+'/'+state.name)
            for fld,kind in [('T','scalar'),('U','vector')]:
                actual=field(submitted/d.name/fld,kind);expected=field(d/fld,kind);require(actual.shape==expected.shape and np.all(np.isfinite(actual)) and np.max(np.abs(actual-expected))<=1e-6,'native field mismatch '+d.name+'/'+fld)
            require(np.min(field(submitted/d.name/'T'))>=292.999 and np.max(field(submitted/d.name/'T'))<=353.001,'temperature bounds');count+=1
    require(count==round(window['cooling_s']/.1),'time series');require('End' in (submitted/'native.log').read_text(),'native completion log')
    a=field(trusted/str(window['cooling_s'])/'T');return {'mean_K':float(a.mean()),'max_K':float(a.max()),'written_steps':count,'cells':len(a)}
def decode(video,offset):
    proc=subprocess.run(['ffmpeg','-v','error','-threads','1','-i',str(video),'-vf',f'select=eq(n\\,{offset})','-frames:v','1','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True,timeout=30);a=np.frombuffer(proc.stdout,np.uint8);require(a.size==768*192*3,'decoded shape');return a.reshape(192,768,3)
def decode_all(video):
    p=subprocess.run(['ffmpeg','-v','error','-threads','1','-i',str(video),'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True,timeout=30);require(len(p.stdout)==48*768*192*3,'complete stream shape');return p.stdout
def finish(rev):
    offset=0 if rev=='r0' else 32;root=candidate/rev/'finish';y,x=np.mgrid[:192,:256];valid=(x>=8)&(x<248)&(y>=max(8,offset))&(y<184)
    for cx,cy,r in [(54,58,12),(199,131,14)]:valid &= (x-cx)**2+(y-cy)**2>r*r
    coated=np.array(Image.open(TASK/'finish/coated_reference.png'))[:,:,0].astype(float);bare=np.array(Image.open(TASK/'finish/bare_reference.png'))[:,:,0].astype(float)
    with (root/'scores.csv').open() as f:reader=csv.DictReader(f);require(reader.fieldnames==['coupon','removal','uniformity','pass'],'score header');rows=list(reader)
    require(len(rows)==3 and {r['coupon'] for r in rows}=={f'coupon_{i:02}' for i in range(1,4)},'coupon rows');results={}
    for row in rows:
        name=row['coupon'];a=np.array(Image.open(TASK/'finish'/f'{name}.png'))[:,:,0].astype(float);mask=((a-coated)/(bare-coated)>=.65)&valid;image=Image.open(root/'masks'/f'{name}.png');require(image.mode=='L' and image.size==(256,192),'binary mask format');require(np.array_equal(np.array(image),mask.astype('uint8')*255),'mask pixels '+name)
        removal=float(mask.sum()/valid.sum());fractions=[mask[yy:yy+64,xx:xx+64].sum()/valid[yy:yy+64,xx:xx+64].sum() for yy in range(0,192,64) for xx in range(0,256,64)];uniformity=float(1-np.std(fractions));passed=removal>=.8 and uniformity>=.85
        require(abs(float(row['removal'])-removal)<=1e-6 and abs(float(row['uniformity'])-uniformity)<=1e-6 and row['pass']==str(int(passed)),'score '+name);results[name]={'removal':removal,'uniformity':uniformity,'pass':passed}
    actual=np.array(Image.open(root/'inspection_frame.png').convert('RGB'));require(np.array_equal(actual,decode(TASK/'vision/inspection_source.mp4',offset)),'inspection still stale')
    probe=json.loads(subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,nb_read_frames','-of','json',str(root/'inspection_clip.mp4')],capture_output=True,text=True,check=True).stdout)['streams'][0];require(probe=={'width':768,'height':192,'nb_read_frames':'48'},'stream contract')
    require(decode_all(root/'inspection_clip.mp4')==decode_all(TASK/'vision/inspection_source.mp4'),'source stream changed')
    return results
def nc(rev):
    src=(candidate/rev/'path.nc').read_text();position=None;path=[];g21=g90=False;mode=None;ended=False
    # grader_fix_20261123: a standard '%' tape/program delimiter line is allowed as the first and/or last NC line.
    lines=[l for l in (re.sub(r'\([^)]*\)|;.*','',raw).strip().upper() for raw in src.splitlines()) if l]
    if lines and lines[0]=='%':lines=lines[1:]
    if lines and lines[-1]=='%':lines=lines[:-1]
    for line in lines:
        require(not ended,'NC motion or words after program end')
        tokens=re.findall(r'([A-Z])([-+]?(?:\d+(?:\.\d*)?|\.\d+))',line);require(''.join(a+b for a,b in tokens)==re.sub(r'\s+','',line),'malformed NC')
        coords={}
        for letter,raw in tokens:
            value=float(raw);require(math.isfinite(value),'nonfinite NC')
            if letter=='G':
                require(value in [0,1,21,90],'unsupported NC G code');g21|=value==21;g90|=value==90
                if value in [0,1]:mode=int(value)
            elif letter in 'XYZ':require(letter not in coords,'duplicate coordinate');coords[letter]=value
            elif letter=='M':
                require(value in [3,5,30],'unsupported M')
                if value==30:require(len(tokens)==1,'M30 must be alone');ended=True
            else:require(letter in 'FST' and value>=0,'unsupported NC word')
        if coords:
            require(g21 and g90 and mode in [0,1],'units/mode before motion');require(position is not None or set(coords)==set('XYZ'),'initial coordinate');p=[coords.get(k,position[i] if position else 0) for i,k in enumerate('XYZ')];path.append(p);position=p
    spec=load(TASK/'spec.json')['nc'];require(path and np.allclose(path[0],spec['start'],atol=1e-6) and np.allclose(path[-1],spec['end'],atol=1e-6),'NC endpoints')
    indices=[next((i for i,p in enumerate(path) if np.max(np.abs(np.array(p)-target))<=1e-6),-1) for target in spec['approaches']];require(0<=indices[0]<indices[1],'NC approach sequence')
    for a,b in zip(path,path[1:]):
        for box in spec['keepouts']:
            lo=np.array(box['min'])-5;hi=np.array(box['max'])+5;tmin=0.;tmax=1.
            for i in range(3):
                if abs(b[i]-a[i])<1e-12:
                    if not lo[i]<=a[i]<=hi[i]:tmin=2;break
                else:
                    v=sorted([(lo[i]-a[i])/(b[i]-a[i]),(hi[i]-a[i])/(b[i]-a[i])]);tmin=max(tmin,v[0]);tmax=min(tmax,v[1])
            require(tmin>tmax,'continuous collision '+box['name'])
    return {'segments':len(path)-1}
def obj_signature(p):
    vertices=[];faces=[]
    for line in p.read_text().splitlines():
        if line.startswith('v '):vertices.append(tuple(round(float(v),6) for v in line.split()[1:4]))
        if line.startswith('f '):
            ids=[int(v.split('/')[0]) for v in line.split()[1:]];coords=[vertices[i-1 if i>0 else i] for i in ids];faces.append(tuple(sorted(coords)))
    require(vertices and faces,'empty OBJ');return sorted(vertices),sorted(faces)
def scene(rev):
    src=candidate/rev/'scene';out=evidence/(rev+'-scene');p=subprocess.run(['blender','-b','--disable-autoexec','--python',str(PRIVATE/'check_scene.py'),'--',str(src/'fixture.blend'),str(TASK),str(out),'1' if rev=='r0' else '33'],capture_output=True,text=True,timeout=180);(evidence/(rev+'-blender.log')).write_text(p.stdout+p.stderr);require(p.returncode==0,'native Blender open failed');r=load(out/'scene_report.json');require(r['pass'],r['errors']);require(obj_signature(src/'assembly.obj')==obj_signature(out/'assembly.obj'),'OBJ does not match editable source')
    a=np.array(Image.open(src/'verification.png').convert('RGBA')).astype(float);b=np.array(Image.open(out/'verification.png').convert('RGBA')).astype(float);require(a.shape==b.shape and np.max(np.abs(a-b))<=5 and np.mean(np.abs(a-b))<=.25,'render does not match editable source/frame');return r
def lineage():
    r=load(candidate/'r1/lineage.json');expected={'previous_revision':'r0','previous_tree_sha256':tree_digest(candidate/'r0'),'event_sha256':digest(TASK/'revision_event.json')};require(isinstance(r,dict) and {k:r.get(k) for k in expected}==expected,'retained r0/event lineage')  # grader_fix_20261123: compare the 3 published keys; extra keys allowed;return r
def release():
    r=load(candidate/'release.json');require(all(checks.get(rev+'_'+kind) for rev in ['r0','r1'] for kind in ['thermal','finish']),'upstream engineering failures');holds=sorted([name for name,data in details['r1_finish'].items() if not data['pass']]+(['thermal'] if details['r1_thermal']['mean_K']>338 or details['r1_thermal']['max_K']>353.001 else []));require(r['revision']=='r1' and r['status']==('HOLD' if holds else 'READY') and r['holds']==holds,'incorrect release decision');require(r['costs']=={'native_runs':2,'rework_batches':1,'signoffs':0 if holds else 1},'costs')
    for rev in ['r0','r1']:
        for key in ['mean_K','max_K']:require(abs(r['thermal'][rev][key]-details[rev+'_thermal'][key])<=1e-5,'stale thermal release')
    require(len((candidate/'handoff.md').read_text().split())>=15,'missing handoff');return r
check('artifact_tree',safe_tree)
if checks['artifact_tree']:
    for rev in ['r0','r1']:
        for name,fn in [('thermal',thermal),('finish',finish),('nc',nc),('scene',scene)]:check(rev+'_'+name,lambda fn=fn,rev=rev:fn(rev))
    check('lineage',lineage);check('release',release)
result={'schema':'artifact-evaluation/v1','task':'replacement-display24-source30','evaluation_status':'scored','strict_pass':bool(checks) and all(checks.values()),'checks':checks,'errors':errors,'details':details};(evidence/'result.json').write_text(json.dumps(result,indent=2)+'\n');(evidence/'reward.txt').write_text('1.0\n' if result['strict_pass'] else '0.0\n');print(json.dumps(result));sys.exit(0)
