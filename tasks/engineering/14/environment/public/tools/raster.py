"""Small NumPy z-buffer for rendering actual submitted 3D triangles."""
import struct
import zlib
from pathlib import Path
import numpy as np


def camera(eye, target, width=640, height=360, focal=480):
    eye=np.asarray(eye,float); target=np.asarray(target,float)
    forward=target-eye;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0.,0.,1.])
    if np.linalg.norm(right)<1e-8: right=np.array([1.,0.,0.])
    right/=np.linalg.norm(right); up=np.cross(right,forward)
    return eye,np.array([right,up,forward]),width,height,focal


def project(points, cam):
    eye,basis,width,height,focal=cam
    local=(np.asarray(points)-eye)@basis.T
    return np.column_stack([width/2+focal*local[:,0]/local[:,2],height/2-focal*local[:,1]/local[:,2],local[:,2]])


def render(meshes, cam, background=(32,43,51), include_object_ids=False):
    _,_,width,height,_=cam
    pixels=np.empty((height,width,3),dtype=np.uint8);pixels[:]=background
    depth=np.full((height,width),np.inf)
    owners=np.full((height,width),-1,dtype=np.int16) if include_object_ids else None
    for object_index,(vertices,triangles,color) in enumerate(meshes):
        projection=project(vertices,cam)
        for ids in triangles:
            ids=np.asarray(ids); tri=projection[ids]
            if np.any(tri[:,2]<=1):continue
            a,b,c=tri
            determinant=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
            if abs(determinant)<1e-8:continue
            xmin=max(0,int(np.floor(tri[:,0].min())));xmax=min(width-1,int(np.ceil(tri[:,0].max())))
            ymin=max(0,int(np.floor(tri[:,1].min())));ymax=min(height-1,int(np.ceil(tri[:,1].max())))
            if xmin>xmax or ymin>ymax:continue
            xx,yy=np.meshgrid(np.arange(xmin,xmax+1)+.5,np.arange(ymin,ymax+1)+.5)
            u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/determinant
            v=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/determinant
            inside=(u>=0)&(v>=0)&(u+v<=1)
            distance=1/(u/a[2]+v/b[2]+(1-u-v)/c[2])
            region=depth[ymin:ymax+1,xmin:xmax+1]
            visible=inside & (distance<region)
            if not visible.any():continue
            edge1=np.asarray(vertices)[ids[1]]-np.asarray(vertices)[ids[0]]
            edge2=np.asarray(vertices)[ids[2]]-np.asarray(vertices)[ids[0]]
            normal=np.cross(edge1,edge2);normal/=max(1e-12,np.linalg.norm(normal))
            light=.5+.5*abs(np.dot(normal,np.array([.3,-.4,.866])))
            shade=np.clip(np.asarray(color)*light,0,255).astype(np.uint8)
            pixels[ymin:ymax+1,xmin:xmax+1][visible]=shade
            region[visible]=distance[visible]
            if owners is not None:owners[ymin:ymax+1,xmin:xmax+1][visible]=object_index
    return (pixels,depth,owners) if include_object_ids else (pixels,depth)


def bead(pixels,depth,points,cam,color=(248,201,98),radius_px=3):
    height,width=pixels.shape[:2]; projected=project(points,cam); mask=np.zeros((height,width),bool)
    for a,b in zip(projected[:-1],projected[1:]):
        if min(a[2],b[2])<=1:continue
        count=max(2,int(np.linalg.norm(b[:2]-a[:2])*2))
        for amount in np.linspace(0,1,count):
            point=a+(b-a)*amount;x,y,z=point
            xmin=max(0,int(x-radius_px-1));xmax=min(width-1,int(x+radius_px+1))
            ymin=max(0,int(y-radius_px-1));ymax=min(height-1,int(y+radius_px+1))
            if xmin>xmax or ymin>ymax:continue
            xx,yy=np.meshgrid(np.arange(xmin,xmax+1)+.5,np.arange(ymin,ymax+1)+.5)
            covered=((xx-x)**2+(yy-y)**2<=radius_px**2) & (z<=depth[ymin:ymax+1,xmin:xmax+1]+2.5)
            pixels[ymin:ymax+1,xmin:xmax+1][covered]=color
            mask[ymin:ymax+1,xmin:xmax+1]|=covered
    return mask


def write_png(path, pixels):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    height,width=pixels.shape[:2]
    raw=b''.join(b'\x00'+row.tobytes() for row in pixels)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b''))
