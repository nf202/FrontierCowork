"""Private candidate: bounded tile vectorization of the same triangle rasterizer."""
import numpy as np


def render(meshes,cam,background=(32,43,51),include_object_ids=False):
    eye,basis,width,height,focal=cam
    pixels=np.empty((height,width,3),dtype=np.uint8);pixels[:]=background
    depth=np.full((height,width),np.inf)
    owners=np.full((height,width),-1,dtype=np.int16) if include_object_ids else None
    tile_size=32;chunk_size=128
    for object_index,(vertices,triangles,color) in enumerate(meshes):
        vertices=np.asarray(vertices);triangles=np.asarray(triangles,dtype=int)
        local=(vertices-eye)@basis.T
        projection=np.column_stack([width/2+focal*local[:,0]/local[:,2],height/2-focal*local[:,1]/local[:,2],local[:,2]])
        tri=projection[triangles];a,b,c=tri[:,0],tri[:,1],tri[:,2]
        determinant=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
        lower=tri[:,:,:2].min(axis=1);upper=tri[:,:,:2].max(axis=1)
        valid=(tri[:,:,2].min(axis=1)>1)&(abs(determinant)>=1e-8)
        valid &= (upper[:,0]>=.5)&(lower[:,0]<=width-.5)&(upper[:,1]>=.5)&(lower[:,1]<=height-.5)
        edge1=vertices[triangles[:,1]]-vertices[triangles[:,0]]
        edge2=vertices[triangles[:,2]]-vertices[triangles[:,0]]
        normal=np.cross(edge1,edge2)
        normal/=np.maximum(1e-12,np.linalg.norm(normal,axis=1))[:,None]
        light=.5+.5*abs(normal@np.array([.3,-.4,.866]))
        shades=np.clip(np.asarray(color)*light[:,None],0,255).astype(np.uint8)
        for ymin in range(0,height,tile_size):
            ymax=min(ymin+tile_size,height)
            yvalid=valid&(upper[:,1]>=ymin+.5)&(lower[:,1]<=ymax-.5)
            if not yvalid.any():continue
            for xmin in range(0,width,tile_size):
                xmax=min(xmin+tile_size,width)
                indices=np.flatnonzero(yvalid&(upper[:,0]>=xmin+.5)&(lower[:,0]<=xmax-.5))
                if not len(indices):continue
                xx,yy=np.meshgrid(np.arange(xmin,xmax)+.5,np.arange(ymin,ymax)+.5)
                xx=xx[None,:,:];yy=yy[None,:,:]
                region=depth[ymin:ymax,xmin:xmax]
                rgb=pixels[ymin:ymax,xmin:xmax]
                for offset in range(0,len(indices),chunk_size):
                    selected=indices[offset:offset+chunk_size]
                    aa,bb,cc=tri[selected,0],tri[selected,1],tri[selected,2]
                    ax,ay=aa[:,0,None,None],aa[:,1,None,None]
                    bx,by=bb[:,0,None,None],bb[:,1,None,None]
                    cx,cy=cc[:,0,None,None],cc[:,1,None,None]
                    det=determinant[selected,None,None]
                    u=((by-cy)*(xx-cx)+(cx-bx)*(yy-cy))/det
                    v=((cy-ay)*(xx-cx)+(ax-cx)*(yy-cy))/det
                    inside=(u>=0)&(v>=0)&(u+v<=1)
                    with np.errstate(divide='ignore',invalid='ignore'):
                        distance=1/(u/aa[:,2,None,None]+v/bb[:,2,None,None]+(1-u-v)/cc[:,2,None,None])
                    distance=np.where(inside,distance,np.inf)
                    nearest=np.argmin(distance,axis=0)
                    nearest_depth=np.take_along_axis(distance,nearest[None,:,:],axis=0)[0]
                    visible=nearest_depth<region
                    if not visible.any():continue
                    rgb[visible]=shades[selected[nearest[visible]]]
                    region[visible]=nearest_depth[visible]
                    if owners is not None:owners[ymin:ymax,xmin:xmax][visible]=object_index
    return (pixels,depth,owners) if include_object_ids else (pixels,depth)
