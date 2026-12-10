"""Original synthetic reflectometry data, authored 2026-10-12.

No external image, geometry, algorithm, or benchmark input is read.
"""
import pathlib,sys,json,hashlib,subprocess,tempfile
import numpy as np
from PIL import Image,ImageDraw
root=pathlib.Path(sys.argv[1]);finish=root/'finish';vision=root/'vision';finish.mkdir(parents=True,exist_ok=True);vision.mkdir(parents=True,exist_ok=True)
y,x=np.mgrid[:192,:256];illum=8*np.sin(x/39)+6*np.cos(y/31)+3*np.sin((x+y)/17)
bare=np.rint(211+illum).astype(np.uint8);coated=np.rint(47+illum*.6).astype(np.uint8)
def rgb(r):return np.stack([r,np.clip(r.astype(int)+3,0,255).astype('uint8'),np.clip(r.astype(int)+7,0,255).astype('uint8')],axis=-1)
Image.fromarray(rgb(bare)).save(finish/'bare_reference.png');Image.fromarray(rgb(coated)).save(finish/'coated_reference.png')
samples=[]
for n in range(1,4):
    # Different machining marks and spatially structured residual coating.
    texture=.91+.06*np.sin((x+2*y+n*11)/7)*np.cos(y/13)
    if n==1:defect=((x-136)**2/21**2+(y-101)**2/17**2<1)|((y<29)&(x>90)&(x<205))
    elif n==2:defect=((x+3*y)%117<8)|((y<32)&(x<150))
    else:defect=((x>148)&(y>74))|((x<88)&(y<42))|((x+y)%97<5)
    q=np.where(defect,.18+.05*np.cos(x/9),texture)
    data=rgb(np.rint(coated+(bare.astype(float)-coated)*q).astype('uint8'))
    Image.fromarray(data).save(finish/f'coupon_{n:02}.png');samples.append(data)
with tempfile.TemporaryDirectory() as tmp:
    for n in range(48):
        data=np.concatenate(samples,axis=1).copy();data[:n]=0
        Image.fromarray(data).save(pathlib.Path(tmp)/f'{n:03}.png')
    subprocess.run(['ffmpeg','-v','error','-framerate','12','-i',tmp+'/%03d.png','-c:v','libx264rgb','-crf','0','-preset','fast','-pix_fmt','rgb24','-y',str(vision/'inspection_source.mp4')],check=True)
im=Image.new('RGB',(960,640),'#f2f5f7');d=ImageDraw.Draw(im)
d.text((32,20),'CM24 COOLING MANIFOLD FIXTURE | PLAN | units mm',fill='#172a38')
ox,oy,s=480,337,2.7
def rect(cx,cy,w,h,color):d.rectangle((ox+(cx-w/2)*s,oy-(cy+h/2)*s,ox+(cx+w/2)*s,oy-(cy-h/2)*s),fill=color,outline='#192a36',width=3)
rect(0,0,240,160,'#657a89');d.ellipse((ox-45*s,oy-45*s,ox+45*s,oy+45*s),fill='#367bac',outline='#192a36',width=3);d.ellipse((ox-24*s,oy-24*s,ox+24*s,oy+24*s),fill='#657a89',outline='#192a36',width=3)
rect(-79,25,34,30,'#dba333');rect(79,25,34,30,'#dba333');rect(-80,-60,18,12,'#b94e2e')
d.text((36,588),'Base 240 x 160 x 20 | Manifold OD90 / ID48 / H60 | Clamp centres +/-79,25 | Bore axis Z',fill='#172a38');d.text((36,610),'Witness tab X: -80 at frame1 -> -48 at frame33; Y=-60, Z=25. See export_spec.json.',fill='#172a38')
im.save(vision/'floor_plan.png')
print('Original measurement PNGs, 48-frame lossless stream and technical drawing authored.')
