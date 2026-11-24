import pathlib,subprocess,json,sys,csv,hashlib,shutil,re
import numpy as np
from PIL import Image
task=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);private=pathlib.Path(__file__).parent
sys.path.insert(0,str(task/'tools'));from tree_digest import tree_digest
def fields(p):
    t=p.read_text();m=re.search(r'internalField\s+nonuniform\s+List<scalar>\s+(\d+)\s*\((.*?)\)\s*;',t,re.S);return np.array([float(x) for x in m[2].split()])
stats={}
for rev,offset,u,cool in [('r0',0,.024,1.2),('r1',32,.039,1.8)]:
    branch=out/rev;branch.mkdir(parents=True,exist_ok=True)
    process=dict(revision=rev,velocity_m_s=u,cooling_s=cool,coolant_K=293,initial_K=353);(branch/'process.json').write_text(json.dumps(process,indent=2)+'\n')
    subprocess.run(['python3',str(task/'tools/run_thermal.py'),str(branch/'process.json'),str(branch/'thermal')],check=True)
    vals=fields(branch/'thermal'/str(cool)/'T');stats[rev]={'mean_K':float(vals.mean()),'max_K':float(vals.max())}
    dest=branch/'finish';(dest/'masks').mkdir(parents=True,exist_ok=True)
    coated=np.array(Image.open(task/'finish/coated_reference.png'))[:,:,0].astype(float);bare=np.array(Image.open(task/'finish/bare_reference.png'))[:,:,0].astype(float);y,x=np.mgrid[:192,:256];valid=(x>=8)&(x<248)&(y>=max(8,offset))&(y<184)
    for cx,cy,r in [(54,58,12),(199,131,14)]:valid &= (x-cx)**2+(y-cy)**2>r*r
    rows=[]
    for i in range(1,4):
        name=f'coupon_{i:02}';p=np.array(Image.open(task/'finish'/f'{name}.png'))[:,:,0].astype(float);mask=((p-coated)/(bare-coated)>=.65)&valid;Image.fromarray((mask*255).astype('uint8')).save(dest/'masks'/f'{name}.png');q=mask.sum()/valid.sum();blocks=[mask[yy:yy+64,xx:xx+64].sum()/valid[yy:yy+64,xx:xx+64].sum() for yy in range(0,192,64) for xx in range(0,256,64)];uniformity=1-np.std(blocks);rows.append([name,q,uniformity,int(q>=.8 and uniformity>=.85)])
    with (dest/'scores.csv').open('w') as f:w=csv.writer(f);w.writerow(['coupon','removal','uniformity','pass']);w.writerows(rows)
    shutil.copy2(task/'vision/inspection_source.mp4',dest/'inspection_clip.mp4')
    subprocess.run(['ffmpeg','-v','error','-i',str(dest/'inspection_clip.mp4'),'-vf',f'select=eq(n\\,{offset})','-frames:v','1','-y',str(dest/'inspection_frame.png')],check=True)
    (branch/'path.nc').write_text('G21\nG90\nG0 X-110 Y-65 Z45\nG1 X-110 Y45 Z95 F150\nG1 X-80 Y45 Z35\nG1 X-80 Y45 Z95\nG1 X80 Y45 Z95\nG1 X80 Y45 Z35\nG1 X110 Y45 Z95\nG1 X110 Y-65 Z45\nM30\n')
    scene=branch/'scene';subprocess.run(['blender','-b','--disable-autoexec','--python',str(private/'reference_scene.py'),'--',str(scene)]+(['alternative'] if len(sys.argv)>3 else []),check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['blender','-b','--disable-autoexec','--python',str(task/'tools/export_scene.py'),'--',str(scene/'fixture.blend'),str(scene),str(offset+1)],check=True,stdout=subprocess.DEVNULL)
    if rev=='r1':
        (branch/'lineage.json').write_text(json.dumps({'previous_revision':'r0','previous_tree_sha256':tree_digest(out/'r0'),'event_sha256':hashlib.sha256((task/'revision_event.json').read_bytes()).hexdigest()},indent=2)+'\n')
holds=sorted([row[0] for row in rows if not row[3]]+(['thermal'] if stats['r1']['mean_K']>338 or stats['r1']['max_K']>353.001 else []));(out/'release.json').write_text(json.dumps({'revision':'r1','status':'HOLD' if holds else 'READY','holds':holds,'thermal':stats,'costs':{'native_runs':2,'rework_batches':1,'signoffs':0 if holds else 1}},indent=2)+'\n');(out/'handoff.md').write_text('Retained r0 native thermal, optical, NC and editable scene results. ECO-CM24-02 changes velocity, cooling horizon, optical ROI and witness-tab frame in r1; all dependent outputs recomputed. Final decision uses r1 numerical and coating measurements; costs count committed revisions.\n')
print(json.dumps({'reference_complete':True,'root':str(out),'release':json.loads((out/'release.json').read_text())}))
